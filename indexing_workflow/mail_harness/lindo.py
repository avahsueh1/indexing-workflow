"""Opt-in indexing profile for delivered synthetic identities, never real mappings."""
import argparse
from collections import defaultdict
from email.utils import getaddresses
import json
from pathlib import Path
import re
import unicodedata
from .mail import split_body

ROLE_WORDS={"admin","billing","contact","help","helpdesk","info","mail","noreply","no-reply",
            "notifications","office","postmaster","sales","support","team","webmaster"}
GENERIC={"redacted","unknown","anonymous","name","person","participant","removed"}

def normalize(value):
    return " ".join(unicodedata.normalize("NFC",value).casefold().split())

def profile(store,scope):
    row=store.db.execute("SELECT value FROM meta WHERE key=?",("lindo_profile:"+scope,)).fetchone()
    return json.loads(row[0]) if row else None

def configure(store,scope,namespace,date_basis="unknown"):
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",scope) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,120}",namespace):
        raise ValueError("Use simple collection and delivery namespace identifiers")
    if date_basis not in {"unknown","preserved","shifted_by_record_set"}:
        raise ValueError("Unknown date basis")
    value={"profile":"lindo-delivered-v1","namespace":namespace,"date_basis":date_basis,
           "identity_basis":"Exact delivered full names/contact addresses; no real identity recovery",
           "date_warning":"Dates may be shifted per record set; do not infer actual dates or cross-record chronology unless the delivery report establishes comparability."}
    old=profile(store,scope)
    if old and old["namespace"]!=namespace:
        raise ValueError("A different identity namespace requires a separate collection scope")
    if old==value:
        return value
    if store.db.execute("SELECT 1 FROM assets WHERE scope=? AND (mime LIKE 'audio/%' OR mime LIKE 'video/%') LIMIT 1",(scope,)).fetchone():
        raise ValueError("Lindo deliveries use transcripts, not raw audio/video; choose a separate delivered collection")
    with store.db:
        store.db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)",("lindo_profile:"+scope,json.dumps(value)))
        store._rebuild_links(scope)
        store._bump(scope)
    return value

def full_name(value):
    value=normalize(value)
    parts=value.split()
    if not 2<=len(parts)<=6 or any(p in GENERIC or p in ROLE_WORDS for p in parts):
        return None
    if any(len(p.strip(".-'"))<2 for p in parts) or not all(c.isalpha() or c in " -'’" for c in value):
        return None
    return value

def phrases(text,word_limit=None):
    text=normalize(text)
    words=list(re.finditer(r"[\w@.+’'-]+",text))
    if word_limit is not None:
        words=words[:word_limit]
    for i in range(len(words)):
        for width in range(1,min(6,len(words)-i)+1):
            # Preserve punctuation between words so separate clauses do not become names.
            yield text[words[i].start():words[i+width-1].end()].rstrip(".")

def rebuild_mentions(store,scope,rows):
    if not profile(store,scope):
        return
    store.db.execute("CREATE TABLE IF NOT EXISTS surrogate_aliases(scope TEXT,alias TEXT,entity TEXT,kind TEXT,PRIMARY KEY(scope,alias))")
    store.db.execute("DELETE FROM surrogate_aliases WHERE scope=?",(scope,))
    candidates=defaultdict(set)
    kinds={}
    contacts=[]
    for row in rows:
        headers=json.loads(row["headers"])
        values=[v for k,v in headers.items() if k.lower() in {"from","to","cc","bcc","reply-to"}]
        for name,address in getaddresses(values):
            address=normalize(address)
            if not re.fullmatch(r"[^\s<>@]+@[^\s<>@]+",address):
                continue
            local=address.split("@",1)[0]
            role=local in ROLE_WORDS or all(w in ROLE_WORDS for w in re.split(r"[._+-]+",local))
            name=full_name(name) if not role else None
            entity="SURROGATE_NAME:"+name if name else "MAILBOX:"+address
            kinds[entity]="named_contact_not_verified_person" if name else "mailbox_not_person"
            aliases=[address]+([name] if name else [])
            for alias in aliases:
                candidates[alias].add(entity)
            contacts.append((row["id"],aliases))
    # A name-free appearance of an address may refer to its one explicit header name.
    for alias,entities in candidates.items():
        named={e for e in entities if e.startswith("SURROGATE_NAME:")}
        if len(named)==1:
            entities.difference_update(e for e in list(entities) if e.startswith("MAILBOX:"))
    unique={a:next(iter(es)) for a,es in candidates.items() if len(es)==1}
    store.db.executemany("INSERT INTO surrogate_aliases VALUES (?,?,?,?)",
        [(scope,a,e,kinds[e]) for a,e in unique.items()])
    for mid,aliases in contacts:
        for entity in {unique[a] for a in aliases if a in unique}:
            store.db.execute("INSERT OR IGNORE INTO mentions VALUES (?,?,?)",(scope,entity,mid))
    # Full names are learned only from explicit contact fields in this opted-in namespace.
    # No initials, surnames alone, fuzzy matches or generic redaction marks are joined.
    for row in rows:
        own="\n".join(p["text"] for p in split_body(row["body"]) if p["kind"]=="body")
        # Linear in body tokens (at most six probes per token), not contacts x messages.
        for entity in {unique[p] for p in phrases(own) if p in unique}:
            store.db.execute("INSERT OR IGNORE INTO mentions VALUES (?,?,?)",(scope,entity,row["id"]))
    store.db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)",("lindo_alias_summary:"+scope,
        json.dumps({"aliases":len(unique),"ambiguous_aliases_ignored":sum(len(v)>1 for v in candidates.values())})))

def resolve(store,scope,value):
    if not profile(store,scope):
        return None
    row=store.db.execute("SELECT entity FROM surrogate_aliases WHERE scope=? AND alias=?",(scope,normalize(value))).fetchone()
    return row[0] if row else None

def query_units(store,scope,query,candidates=()):
    """Probe the alias index using query n-grams; never scan the contact catalog."""
    if not profile(store,scope):
        return []
    probes=list(set(phrases(query,64)))
    if not probes:
        return []
    marks=",".join("?" for _ in probes)
    entities=[r[0] for r in store.db.execute("SELECT DISTINCT entity FROM surrogate_aliases WHERE scope=? AND alias IN ("+marks+")",(scope,*probes))]
    if not entities:
        return []
    marks=",".join("?" for _ in entities)
    relevant=[]
    if candidates:
        unit_marks=",".join("?" for _ in candidates)
        hits={r[0] for r in store.db.execute("""SELECT units.id FROM mentions JOIN units ON units.message_id=mentions.message_id
            WHERE mentions.scope=? AND units.scope=? AND entity IN ("""+marks+") AND units.id IN ("+unit_marks+")",
            (scope,scope,*entities,*[r["id"] for r in candidates]))}
        relevant=[r for r in candidates if r["id"] in hits]
    fallback=list(store.db.execute("""SELECT DISTINCT units.*,0 AS score FROM mentions JOIN units ON units.message_id=mentions.message_id
        WHERE mentions.scope=? AND units.scope=? AND units.kind='body' AND entity IN ("""+marks+") ORDER BY units.message_id,units.id LIMIT 40",(scope,scope,*entities)))
    seen={r["id"] for r in relevant}
    return relevant+[r for r in fallback if r["id"] not in seen]

def main():
    from .store import EvidenceStore
    from .media import MediaConfig
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--store",required=True)
    p.add_argument("--scope",required=True)
    p.add_argument("--namespace",required=True,help="Delivered identity namespace; never an original-name registry")
    p.add_argument("--date-basis",choices=["unknown","preserved","shifted_by_record_set"],default="unknown")
    p.add_argument("--source",help="Optional delivered EML/mbox/mail JSON input")
    args=p.parse_args()
    store=EvidenceStore(args.store)
    try:
        result={"profile":configure(store,args.scope,args.namespace,args.date_basis)}
        if args.source:
            result["ingest"]=store.ingest(args.source,args.scope,MediaConfig(transcribe=False))
        result["stats"]=store.stats(args.scope)
        print(json.dumps(result,indent=2))
    finally:
        store.close()

if __name__=="__main__":
    main()
