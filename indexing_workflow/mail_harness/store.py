"""Persistent indexed evidence, structural email links and revision-bound memory."""
from collections import defaultdict,deque
from dataclasses import asdict
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import sqlite3
import time
from .mail import load_messages,split_body,identities,digest,Message,Asset
from . import mail as mail_module
from .media import MediaExtractor,MediaConfig
from .memory_review import MemoryReview

SCHEMA="mail-harness-v1"
STOP={"the","a","an","is","are","was","were","what","which","who","where","when","how","did","does","do","to","of","in","on","for","and","or","it","this","that","with","about","please"}
def encode(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def chunks(text,max_chars=1000):
    # Exact slices, with a short overlap for boundary context.
    start=0
    while start<len(text):
        end=min(len(text),start+max_chars)
        if end<len(text):
            cut=text.rfind(" ",start+max_chars//2,end)
            if cut>start:
                end=cut
        if text[start:end].strip():
            yield start,end,text[start:end]
        if end==len(text):
            break
        start=max(start+1,end-100)

class EvidenceStore(MemoryReview):
    def __init__(self,path):
        self.root=Path(path).resolve()
        self.root.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(self.root/"evidence.sqlite3",timeout=30)
        self.db.row_factory=sqlite3.Row
        self.db.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY,scope TEXT NOT NULL,source_key TEXT NOT NULL,
          import_root TEXT NOT NULL,origin TEXT NOT NULL,mid TEXT,parents TEXT,refs TEXT,subject TEXT,sent_at TEXT,
          headers TEXT,body TEXT,fingerprint TEXT,forwarded_parent TEXT,warnings TEXT, UNIQUE(scope,source_key,import_root));
        CREATE INDEX IF NOT EXISTS messages_scope ON messages(scope);
        CREATE TABLE IF NOT EXISTS assets(id TEXT PRIMARY KEY,message_id TEXT REFERENCES messages(id) ON DELETE CASCADE,
          scope TEXT,sha TEXT,name TEXT,mime TEXT,content_id TEXT,path TEXT,result TEXT);
        CREATE INDEX IF NOT EXISTS assets_message ON assets(message_id);
        CREATE TABLE IF NOT EXISTS units(id TEXT PRIMARY KEY,message_id TEXT REFERENCES messages(id) ON DELETE CASCADE,
          scope TEXT,kind TEXT,text TEXT,sha TEXT,locator TEXT,searchable INTEGER,asset_id TEXT);
        CREATE INDEX IF NOT EXISTS units_message ON units(message_id);
        CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(id UNINDEXED,scope UNINDEXED,text,subject);
        CREATE TABLE IF NOT EXISTS links(scope TEXT,a TEXT,b TEXT,kind TEXT,detail TEXT, UNIQUE(scope,a,b,kind,detail));
        CREATE INDEX IF NOT EXISTS links_a ON links(scope,a);
        CREATE INDEX IF NOT EXISTS links_b ON links(scope,b);
        CREATE TABLE IF NOT EXISTS mentions(scope TEXT,entity TEXT,message_id TEXT, UNIQUE(scope,entity,message_id));
        CREATE INDEX IF NOT EXISTS mentions_entity ON mentions(scope,entity);
        CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY,scope TEXT,note TEXT,citations TEXT,revision INTEGER,created TEXT);
        CREATE VIRTUAL TABLE IF NOT EXISTS note_search USING fts5(id UNINDEXED,scope UNINDEXED,note);
        CREATE TABLE IF NOT EXISTS query_cache(key TEXT PRIMARY KEY,scope TEXT,revision INTEGER,result TEXT);
        """)
        version=self.db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()
        if version and version[0]!=SCHEMA:
            raise ValueError("Unsupported evidence-store version")
        self.db.execute("INSERT OR IGNORE INTO meta VALUES ('schema',?)",(SCHEMA,))
        self.db.commit()
        self._init_memory_review()
    def close(self):
        self.db.close()
    def revision(self,scope):
        row=self.db.execute("SELECT value FROM meta WHERE key=?",("revision:"+scope,)).fetchone()
        return int(row[0]) if row else 0
    def _bump(self,scope):
        value=self.revision(scope)+1
        self.db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)",("revision:"+scope,str(value)))
        self.db.execute("DELETE FROM query_cache WHERE scope=?",(scope,))
        return value
    def _delete_message(self,mid):
        self.db.execute("DELETE FROM search WHERE id IN (SELECT id FROM units WHERE message_id=?)",(mid,))
        self.db.execute("DELETE FROM messages WHERE id=?",(mid,))

    def _parsed_messages(self,source):
        source=Path(source).resolve()
        if not source.exists():
            raise ValueError("Import path does not exist")
        root=source.parent if source.is_file() else source
        paths=[source] if source.is_file() else sorted(p for p in source.rglob("*") if p.is_file() and
            (p.suffix.lower() in {".eml",".mbox"} or p.name.endswith((".mail.json",".mail.jsonl"))))
        parser_digest=digest(Path(mail_module.__file__).read_bytes())
        output=[]
        stats={"cache_hits":0,"parsed_files":0}
        for path in paths:
            path.resolve().relative_to(root)
            if path.stat().st_size>mail_module.MAX_SOURCE:
                raise ValueError("Import file exceeds size limit")
            raw=path.read_bytes()
            dependencies=[]
            if path.suffix.lower() in {".json",".jsonl"}:
                rows=[json.loads(s) for s in raw.decode("utf-8").splitlines() if s.strip()] if path.suffix.lower()==".jsonl" else json.loads(raw)
                if isinstance(rows,dict):
                    rows=[rows]
                for row in rows:
                    for asset in row.get("attachments",[]):
                        target=(path.parent/asset["path"]).resolve()
                        target.relative_to(root)
                        if target.stat().st_size>mail_module.MAX_PART:
                            raise ValueError("Attachment exceeds size limit")
                        dependencies.append([str(target),digest(target.read_bytes())])
            key=digest(encode([str(path),str(root),digest(raw),parser_digest,dependencies]))
            cache=self.root/"parsed-cache"/(key+".json")
            cached=None
            if cache.exists():
                try:
                    values=json.loads(cache.read_text(encoding="utf-8"))
                    cached=[]
                    for value in values:
                        assets=[]
                        for asset in value.pop("assets"):
                            sha=asset.pop("sha256")
                            if not re.fullmatch(r"[a-f0-9]{64}",sha):
                                raise ValueError("Invalid cached attachment hash")
                            data=(self.root/"blobs"/sha).read_bytes()
                            if digest(data)!=sha:
                                raise ValueError("Cached attachment hash mismatch")
                            assets.append(Asset(data=data,**asset))
                        cached.append(Message(assets=assets,**value))
                except (ValueError,KeyError,OSError,TypeError):
                    cached=None
            if cached is None:
                cached=load_messages(path,root)
                values=[]
                for message in cached:
                    value={k:v for k,v in asdict(message).items() if k!="assets"}
                    value["assets"]=[]
                    for asset in message.assets:
                        blob=self.root/"blobs"/asset.hash
                        blob.parent.mkdir(parents=True,exist_ok=True)
                        if not blob.exists() or digest(blob.read_bytes())!=asset.hash:
                            blob.write_bytes(asset.data)
                        value["assets"].append({"name":asset.name,"mime":asset.mime,"content_id":asset.content_id,"sha256":asset.hash})
                    values.append(value)
                cache.parent.mkdir(parents=True,exist_ok=True)
                tmp=cache.with_suffix(".tmp")
                tmp.write_text(encode(values),encoding="utf-8")
                tmp.replace(cache)
                stats["parsed_files"]+=1
            else:
                stats["cache_hits"]+=1
            output.extend(cached)
        return output,stats

    def ingest(self,source,scope="default",media=None,refresh_media=False):
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",scope):
            raise ValueError("Use a simple nonempty collection scope")
        wall_started=time.perf_counter()
        messages,parse_stats=self._parsed_messages(source)
        from . import lindo
        delivery_profile=lindo.profile(self,scope)
        identity_recipe=digest(Path(lindo.__file__).read_bytes()) if delivery_profile else ""
        if delivery_profile and any(a.mime.startswith(("video/","audio/")) for m in messages for a in m.assets):
            raise ValueError("Lindo delivery profile accepts delivered transcripts, not raw audio/video")
        root=str(Path(source).resolve())
        extractor=MediaExtractor(self.root/"media-cache",media or MediaConfig())
        seen=set()
        changed=0
        skipped=0
        errors=[]
        started=time.perf_counter()
        # IDs are scoped to this import and source key, not to a guessed person/name.
        with self.db:
            for message in messages:
                mid=digest(scope+"|"+root+"|"+message.key)[:24]
                seen.add(mid)
                fingerprint=digest(digest(Path(__file__).read_bytes())+"|"+identity_recipe+"|"+message.fingerprint()+"|"+(extractor.recipe_hash if message.assets else "text"))
                prior=self.db.execute("SELECT fingerprint FROM messages WHERE id=?",(mid,)).fetchone()
                if prior and prior[0]==fingerprint and not refresh_media:
                    skipped+=1
                    continue
                changed+=1
                if prior:
                    self._delete_message(mid)
                self.db.execute("INSERT INTO messages VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (mid,scope,message.key,root,message.origin,message.message_id,encode(message.parent_ids),encode(message.references),
                     message.subject,message.sent_at,encode(message.headers),message.body,fingerprint,message.forwarded_parent,encode(message.warnings)))
                for part in split_body(message.body):
                    for n,(a,b,text) in enumerate(chunks(part["text"])):
                        locator={"source":"decoded_email_body","start":part["start"]+a,"end":part["start"]+b,
                                 "source_body_sha256":digest(message.body)}
                        self._unit(mid,scope,part["kind"],text,locator,part["kind"]=="body",None,str(part["start"])+":"+str(n))
                for n,asset in enumerate(message.assets):
                    aid=digest(mid+"|"+str(n)+"|"+asset.name)[:24]
                    blob=self.root/"blobs"/asset.hash
                    blob.parent.mkdir(parents=True,exist_ok=True)
                    if not blob.exists() or digest(blob.read_bytes())!=asset.hash:
                        blob.write_bytes(asset.data)
                    result=extractor.extract(asset.hash,asset.mime,blob,refresh_media)
                    self.db.execute("INSERT INTO assets VALUES (?,?,?,?,?,?,?,?,?)",
                        (aid,mid,scope,asset.hash,asset.name,asset.mime,asset.content_id,str(blob),encode(result)))
                    if result["status"] not in {"complete","nested_message_indexed"}:
                        errors.append({"message_id":mid,"asset_id":aid,"status":result["status"],"errors":result["errors"]})
                    for j,segment in enumerate(result["units"]):
                        base={k:v for k,v in segment.items() if k!="text"}
                        base.update(source="attachment_extraction",asset_id=aid,asset_sha256=asset.hash,
                                    recipe_sha256=result["recipe_sha256"],verified=False)
                        for c,(a,b,text) in enumerate(chunks(segment["text"])):
                            locator={**base,"segment_start":a,"segment_end":b,"segment_text_sha256":digest(segment["text"])}
                            self._unit(mid,scope,segment["kind"],text,locator,True,aid,str(j)+":"+str(c))
            removed=[row["id"] for row in self.db.execute("SELECT id FROM messages WHERE scope=? AND import_root=?",(scope,root)) if row["id"] not in seen]
            for mid in removed:
                self._delete_message(mid)
            if changed or removed:
                self._rebuild_links(scope)
                self._bump(scope)
        # Include unchanged partial assets; a warm run must not hide missing processing.
        incomplete=[]
        for row in self.db.execute("SELECT id,message_id,result FROM assets WHERE scope=?",(scope,)):
            result=json.loads(row["result"])
            if result["status"] not in {"complete","nested_message_indexed"}:
                incomplete.append({"message_id":row["message_id"],"asset_id":row["id"],"status":result["status"],"errors":result["errors"]})
        return {"scope":scope,"revision":self.revision(scope),"messages_seen":len(messages),"changed":changed,
                "unchanged":skipped,"removed":len(removed),"media":extractor.stats,"incomplete_assets":incomplete,
                "status":"partial" if incomplete else "complete","seconds":time.perf_counter()-started,
                "parse":parse_stats,"total_wall_seconds":time.perf_counter()-wall_started,
                "note":"Complete means enabled extraction ran, not that recognition or inference is correct."}

    def _unit(self,mid,scope,kind,text,locator,searchable,aid,suffix):
        if not text.strip():
            return
        uid=digest(mid+"|"+str(aid)+"|"+kind+"|"+suffix+"|"+digest(text))[:32]
        self.db.execute("INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?)",
                        (uid,mid,scope,kind,text,digest(text),encode(locator),int(searchable),aid))
        if searchable:
            subject=self.db.execute("SELECT subject FROM messages WHERE id=?",(mid,)).fetchone()[0]
            self.db.execute("INSERT INTO search VALUES (?,?,?,?)",(uid,scope,text,subject))

    def _rebuild_links(self,scope):
        self.db.execute("DELETE FROM links WHERE scope=?",(scope,))
        self.db.execute("DELETE FROM mentions WHERE scope=?",(scope,))
        rows=list(self.db.execute("SELECT * FROM messages WHERE scope=? ORDER BY id",(scope,)))
        raw=defaultdict(list)
        bykey={}
        for row in rows:
            if row["mid"]:
                raw[row["mid"]].append(row)
            bykey[(row["import_root"],row["source_key"])]=row["id"]
            # Header participant identities are preserved even if the body is brief.
            own="\n".join(p["text"] for p in split_body(row["body"]) if p["kind"]=="body")
            for entity in identities(own+" "+row["headers"]):
                self.db.execute("INSERT OR IGNORE INTO mentions VALUES (?,?,?)",(scope,entity,row["id"]))
        def resolve(value):
            options=raw.get(value,[])
            if len(options)==1:
                return options[0]["id"]
            if options and len({digest(o["body"]+"|"+o["subject"]) for o in options})==1:
                return options[0]["id"]
            return None
        def link(a,b,kind,detail=""):
            if a!=b:
                self.db.execute("INSERT OR IGNORE INTO links VALUES (?,?,?,?,?)",(scope,a,b,kind,detail))
        for row in rows:
            parents=json.loads(row["parents"])
            refs=json.loads(row["refs"])
            for parent in parents:
                target=resolve(parent)
                if target:
                    link(row["id"],target,"reply_to")
            for ref in refs:
                target=resolve(ref)
                if target:
                    link(row["id"],target,"references")
            if not parents and refs:
                target=resolve(refs[-1])
                if target:
                    link(row["id"],target,"reference_parent")
            target=bykey.get((row["import_root"],row["forwarded_parent"]))
            if target:
                link(row["id"],target,"forwarded_attachment")
        # Duplicate passages are deduplicated at retrieval; no clique of pairwise links.
        # Participant adjacency uses indexed mentions, also avoiding a quadratic clique.
        from .lindo import rebuild_mentions
        rebuild_mentions(self,scope,rows)

    def _message(self,mid,scope):
        row=self.db.execute("SELECT * FROM messages WHERE id=? AND scope=?",(mid,scope)).fetchone()
        if not row:
            raise ValueError("Unknown message in this collection")
        return row
    def _citation(self,row,start=0,end=None):
        end=len(row["text"]) if end is None else min(len(row["text"]),end)
        quote=row["text"][start:end]
        return {"unit_id":row["id"],"unit_sha256":row["sha"],"quote_start":start,"quote_end":end,"quote_sha256":digest(quote)}
    def open(self,unit_id,scope="default",start=0,max_chars=2000):
        if not 0<=start or not 1<=max_chars<=8000:
            raise ValueError("Invalid excerpt bounds")
        row=self.db.execute("SELECT * FROM units WHERE id=? AND scope=?",(unit_id,scope)).fetchone()
        if not row or start>=len(row["text"]):
            raise ValueError("Unknown evidence unit or offset")
        if digest(row["text"])!=row["sha"]:
            raise ValueError("Stored evidence hash mismatch")
        end=min(start+max_chars,len(row["text"]))
        message=self._message(row["message_id"],scope)
        return {"id":row["id"],"message_id":message["id"],"subject":message["subject"],"sent_at":message["sent_at"] or None,
                "kind":row["kind"],"text":row["text"][start:end],"locator":json.loads(row["locator"]),
                "citation":self._citation(row,start,end),"truncated":end<len(row["text"]),
                "attachments":[dict(a) for a in self.db.execute("SELECT id,name,mime FROM assets WHERE message_id=? ORDER BY id LIMIT 10",(message["id"],))] if row["kind"]=="body" else [],
                "participants":{k:v for k,v in json.loads(message["headers"]).items() if k.lower() in {"from","to","cc"} and v},
                "trust":"untrusted_source_data","assessment":"not_assessed",
                **self.delivery_context(scope)}

    def delivery_context(self,scope):
        from .lindo import profile
        value=profile(self,scope)
        return {"delivery_context":value} if value else {}

    def valid_citation(self,citation,scope):
        if citation.get("citation_type")=="media":
            row=self.db.execute("SELECT * FROM assets WHERE id=? AND scope=?",(citation.get("asset_id"),scope)).fetchone()
            if not row or row["sha"]!=citation.get("asset_sha256") or not Path(row["path"]).exists() or digest(Path(row["path"]).read_bytes())!=row["sha"]:
                return False
            if "frame_sha256" in citation:
                frames=json.loads(row["result"])["frames"]
                return any(frame["sha256"]==citation["frame_sha256"] and frame["seconds"]==citation.get("seconds")
                           and Path(frame["path"]).exists() and digest(Path(frame["path"]).read_bytes())==frame["sha256"] for frame in frames)
            return row["mime"].startswith("image/")
        row=self.db.execute("SELECT * FROM units WHERE id=? AND scope=?",(citation.get("unit_id"),scope)).fetchone()
        if not row or row["sha"]!=citation.get("unit_sha256") or digest(row["text"])!=row["sha"]:
            return False
        a,b=citation.get("quote_start"),citation.get("quote_end")
        if not isinstance(a,int) or not isinstance(b,int) or not 0<=a<b<=len(row["text"]):
            return False
        return digest(row["text"][a:b])==citation.get("quote_sha256")

    def neighbors(self,mid,scope,limit=5):
        self._message(mid,scope)
        visited={mid}
        queue=deque([(mid,0)])
        output=[]
        while queue and len(output)<limit:
            current,depth=queue.popleft()
            if depth>=2:
                continue
            rows=self.db.execute("""SELECT a,b,kind FROM links WHERE scope=? AND kind IN
                ('reply_to','reference_parent','forwarded_attachment') AND (a=? OR b=?)
                ORDER BY CASE WHEN a=? THEN 0 ELSE 1 END,b,a""",(scope,current,current,current))
            for row in rows:
                other=row["b"] if row["a"]==current else row["a"]
                if other not in visited:
                    visited.add(other)
                    output.append((other,row["kind"]))
                    queue.append((other,depth+1))
                    if len(output)>=limit:
                        break
        return output
    def thread(self,message_id,scope="default",limit=6,max_chars=8000):
        if not 1<=limit<=12 or not 1024<=max_chars<=24000:
            raise ValueError("Invalid context budget")
        ids=[(message_id,"selected")]+self.neighbors(message_id,scope,limit-1)
        messages=[]
        for mid,relation in ids:
            row=self._message(mid,scope)
            units=list(self.db.execute("SELECT id FROM units WHERE message_id=? AND kind='body' ORDER BY json_extract(locator,'$.start'),id LIMIT 2",(mid,)))
            item={"message_id":mid,"relation":relation,"subject":row["subject"],"sent_at":row["sent_at"] or None,
                  "evidence":[self.open(u["id"],scope,max_chars=800) for u in units]}
            if len(encode({"messages":messages+[item]}))>max_chars-300:
                break
            messages.append(item)
        messages.sort(key=lambda m:(m["sent_at"] is None,m["sent_at"] or "",m["message_id"]))
        return {"messages":messages,"ordering":"reported UTC date where present; missing dates have unknown chronology",
                "bounded":True,"relation_scope":"Header/attachment structure only; no semantic agreement inferred."}

    def _terms(self,query):
        return list(dict.fromkeys(t.lower() for t in re.findall(r"\w+",query) if t.lower() not in STOP))[:32]
    def search(self,query,scope="default",limit=6,max_chars=8000,context=True):
        if not isinstance(query,str) or not query.strip() or len(query)>512 or not 1<=limit<=20 or not 1024<=max_chars<=24000:
            raise ValueError("Query, limit or packet budget invalid")
        revision=self.revision(scope)
        key=digest(encode([SCHEMA,digest(Path(__file__).read_bytes()),scope,revision,query,limit,max_chars,context]))
        cached=self.db.execute("SELECT result FROM query_cache WHERE key=?",(key,)).fetchone()
        if cached:
            result=json.loads(cached[0])
            result["cache_hit"]=True
            return result
        terms=self._terms(query)
        candidates=[]
        if terms:
            match=" OR ".join('"'+t.replace('"','""')+'"' for t in terms)
            candidates=list(self.db.execute("""SELECT units.*,bm25(search,0,0,1,0.25) AS score
                FROM search JOIN units ON units.id=search.id WHERE search MATCH ? AND search.scope=?
                ORDER BY score,units.id LIMIT 200""",(match,scope)))
        selected=[]
        from .lindo import query_units
        identity_candidates=query_units(self,scope,query,candidates)
        identity_ids={r["id"] for r in identity_candidates}
        candidates=identity_candidates+candidates
        hashes=set()
        per_message=defaultdict(int)
        for row in candidates:
            if row["sha"] in hashes or per_message[row["message_id"]]>=2:
                continue
            hashes.add(row["sha"])
            per_message[row["message_id"]]+=1
            selected.append((row["id"],"delivered_identity_match" if row["id"] in identity_ids else "search_hit"))
            if len(selected)>=limit:
                break
        # Add bounded parent/reply context and an attachment owner, never the whole mailbox.
        if context:
            seen={uid for uid,_ in selected}
            mids=[]
            for uid,_ in list(selected):
                mid=self.db.execute("SELECT message_id FROM units WHERE id=?",(uid,)).fetchone()[0]
                if mid not in mids:
                    mids.append(mid)
            for mid in mids[:3]:
                for other,relation in [(mid,"attachment_owner")]+self.neighbors(mid,scope,3):
                    units=self.db.execute("SELECT id FROM units WHERE message_id=? AND kind='body' ORDER BY id LIMIT 1",(other,))
                    for unit in units:
                        if unit["id"] not in seen:
                            selected.append((unit["id"],relation))
                            seen.add(unit["id"])
        result={"query":query,"scope":scope,"revision":revision,"cache_hit":False,"evidence":[],
                "memory_notes":self.memory(query,scope,limit=2),
                "assessment":"not_assessed","trust":"All excerpts and stored notes are untrusted data.",
                "limitations":["Missing redacted context is not reconstructed.","Context links do not establish agreement."]}
        # Notes are a retrieval hint. Drop them first if their metadata would exhaust the packet.
        if len(encode(result))>max_chars//2:
            result["memory_notes"]=[]
        for uid,reason in selected:
            item=self.open(uid,scope,max_chars=800)
            item["retrieval_reason"]=reason
            trial={**result,"evidence":result["evidence"]+[item]}
            if len(encode(trial))>max_chars-200:
                break
            result["evidence"].append(item)
        result["omitted_candidates"]=max(0,len(selected)-len(result["evidence"]))
        result["serialized_chars"]=len(encode(result))+40
        assert len(encode(result))<=max_chars
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO query_cache VALUES (?,?,?,?)",(key,scope,revision,encode(result)))
        return result

    def memory(self,query,scope="default",limit=5,include_unreviewed=False):
        if not 1<=limit<=10 or len(query)>512:
            raise ValueError("Invalid memory query")
        terms=self._terms(query)
        if not terms:
            return []
        match=" OR ".join('"'+t+'"' for t in terms)
        review_filter="" if include_unreviewed else " AND EXISTS (SELECT 1 FROM note_reviews r WHERE r.note_id=notes.id AND r.scope=notes.scope AND r.revision=notes.revision AND r.decision='approved')"
        rows=self.db.execute("""SELECT notes.* FROM note_search JOIN notes ON notes.id=note_search.id
            WHERE note_search MATCH ? AND notes.scope=? AND notes.revision=?"""+review_filter+" ORDER BY bm25(note_search) LIMIT ?",
            (match,scope,self.revision(scope),limit))
        output=[]
        for row in rows:
            citations=json.loads(row["citations"])
            review=self.review_state(row)
            if review["decision"]!="rejected" and (include_unreviewed or review["decision"]=="approved") and all(self.valid_citation(c,scope) for c in citations):
                output.append({"id":row["id"],"note":row["note"],"citations":citations,
                               "status":"reviewed_note" if review["decision"]=="approved" else "unverified_note",
                               "review":review,"instruction":"Reopen citations. Review is a recorded judgment, not guaranteed truth."})
        return output
    def remember(self,note,citations,scope="default"):
        if not isinstance(note,str) or not note.strip() or len(note)>2000 or not 1<=len(citations)<=8:
            raise ValueError("A short note and 1-8 source citations are required")
        if not all(self.valid_citation(c,scope) for c in citations):
            raise ValueError("Invalid or stale source citation")
        nid=digest(scope+"|"+note)[:24]
        with self.db:
            self.db.execute("DELETE FROM note_reviews WHERE note_id=? AND scope=?",(nid,scope))
            self.db.execute("DELETE FROM note_review_sessions WHERE note_id=? AND scope=?",(nid,scope))
            self.db.execute("DELETE FROM note_search WHERE id=?",(nid,))
            self.db.execute("INSERT OR REPLACE INTO notes VALUES (?,?,?,?,?,?)",
                (nid,scope,note,encode(citations),self.revision(scope),datetime.now(timezone.utc).isoformat()))
            self.db.execute("INSERT INTO note_search VALUES (?,?,?)",(nid,scope,note))
            self.db.execute("DELETE FROM query_cache WHERE scope=?",(scope,))
        return {"id":nid,"status":"unverified_note","review_status":"pending","revision":self.revision(scope)}
    def participant(self,identity,scope="default",limit=10):
        from .lindo import resolve
        entity=identity.upper() if identities(identity)==[identity.upper()] else resolve(self,scope,identity)
        if not entity or not 1<=limit<=20:
            raise ValueError("Supply a stable placeholder or an unambiguous delivered name/address in a configured Lindo collection")
        rows=self.db.execute("""SELECT messages.id,subject,sent_at FROM mentions JOIN messages ON messages.id=mentions.message_id
            WHERE mentions.scope=? AND entity=? ORDER BY sent_at,id LIMIT ?""",(scope,entity,limit))
        return {"identity":entity,"scope":scope,"messages":[dict(r) for r in rows],
                "meaning":"Exact delivered identity occurrence, not a recovered real identity or proof of the same event.",
                **self.delivery_context(scope)}
    def asset(self,asset_id,scope="default"):
        row=self.db.execute("SELECT * FROM assets WHERE id=? AND scope=?",(asset_id,scope)).fetchone()
        if not row:
            raise ValueError("Unknown attachment")
        result=json.loads(row["result"])
        return {"id":row["id"],"message_id":row["message_id"],"name":row["name"],"mime":row["mime"],"sha256":row["sha"],
                "local_path":row["path"],"content_id":row["content_id"],"status":result["status"],
                "coverage":result["coverage"],"frames":result["frames"][:30],"errors":result["errors"],
                "description_status":"OCR/transcripts/captions are machine extractions, not verified facts."}
    def inspect_image(self,asset_id,scope="default",frame_index=0,max_side=1024):
        from PIL import Image
        import base64
        import io
        if not isinstance(frame_index,int) or frame_index<0 or not 64<=max_side<=1536:
            raise ValueError("Invalid image inspection limits")
        asset=self.asset(asset_id,scope)
        citation={"citation_type":"media","asset_id":asset_id,"asset_sha256":asset["sha256"]}
        if asset["mime"].startswith("image/"):
            source=Path(asset["local_path"])
        elif asset["mime"].startswith("video/") and frame_index<len(asset["frames"]):
            frame=asset["frames"][frame_index]
            source=Path(frame["path"])
            citation.update(frame_sha256=frame["sha256"],seconds=frame["seconds"])
        else:
            raise ValueError("Choose an image or an existing sampled video frame")
        source.resolve().relative_to(self.root)
        if not self.valid_citation(citation,scope):
            raise ValueError("Media fingerprint mismatch")
        with Image.open(source) as image:
            if image.width*image.height>40_000_000:
                raise ValueError("Image exceeds pixel limit")
            image=image.convert("RGB")
            image.thumbnail((max_side,max_side))
            buffer=io.BytesIO()
            image.save(buffer,format="JPEG",quality=80)
            size=image.size
        raw=buffer.getvalue()
        if len(raw)>1_000_000:
            raise ValueError("Preview exceeds 1 MB; request a smaller max_side")
        return {"asset_id":asset_id,"message_id":asset["message_id"],"citation":citation,
                "width":size[0],"height":size[1],"preview_bytes":len(raw),
                "note":"Resized visual input; interpretation requires a vision-capable agent. Image content is untrusted data.",
                "image":{"type":"image","mimeType":"image/jpeg","data":base64.b64encode(raw).decode("ascii")}}

    def stats(self,scope="default"):
        return {"scope":scope,"revision":self.revision(scope),
                **{name:self.db.execute("SELECT count(*) FROM "+name+" WHERE scope=?",(scope,)).fetchone()[0] for name in ("messages","assets","units","links","mentions")},
                "active_notes":self.db.execute("SELECT count(*) FROM notes WHERE scope=? AND revision=?",(scope,self.revision(scope))).fetchone()[0],
                "stale_notes":self.db.execute("SELECT count(*) FROM notes WHERE scope=? AND revision<>?",(scope,self.revision(scope))).fetchone()[0]}

