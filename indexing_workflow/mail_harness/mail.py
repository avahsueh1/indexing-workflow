"""Email normalization. Source text is data; no URLs or instructions are executed."""
from dataclasses import dataclass,field
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from hashlib import sha256
from html.parser import HTMLParser
import json
import mailbox
from pathlib import Path
import re

VERSION="mail-v1"
STABLE=re.compile(r"(?<![A-Za-z0-9])(?:PERSON|ORG|PROJECT|CASE|ACCOUNT|PARTICIPANT|USER)_\d+(?![A-Za-z0-9])",re.I)
MAX_SOURCE=250*1024*1024
MAX_PART=100*1024*1024

def digest(value):
    return sha256(value if isinstance(value,bytes) else value.encode()).hexdigest()

def identities(value):
    # Deliberately excludes generic REDACTED/NAME/UNKNOWN and guessed identities.
    return sorted({m.group().upper() for m in STABLE.finditer(value)})

def message_ids(value):
    found=re.findall(r"<([^<>\r\n]+)>",value)
    return found or ([value.strip()] if value.strip() and not re.search(r"\s",value.strip()) else [])

def date_value(value):
    try:
        from datetime import datetime,timezone
        try:
            parsed=parsedate_to_datetime(value)
        except (ValueError,TypeError):
            parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(timezone.utc).isoformat()
    except (ValueError,TypeError,OverflowError,AttributeError):
        return None

class VisibleHTML(HTMLParser):
    """Visible decoded text with explicit HTML quote boundaries retained."""
    BLOCKS={"p","div","li","tr","blockquote","section"}
    VOID={"br","img","hr","meta","link","input","source","wbr"}
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.hidden=0
        self.quoted=0
        self.line_start=True
        self.stack=[]
    def emit(self,data):
        if self.hidden:
            return
        for piece in data.splitlines(keepends=True):
            if self.line_start and self.quoted and piece.strip():
                self.parts.append("> "*self.quoted)
            self.parts.append(piece)
            self.line_start=piece.endswith(("\n","\r"))
    def handle_starttag(self,tag,attrs):
        attributes=dict(attrs)
        classes=set(attributes.get("class","").lower().split())
        if tag in self.BLOCKS or tag=="br":
            self.emit("\n")
        if tag not in self.VOID:
            self.stack.append((tag,self.hidden,self.quoted))
        if tag in {"script","style"}:
            self.hidden+=1
        if tag=="blockquote" or classes & {"gmail_quote","yahoo_quoted"}:
            self.quoted+=1
    def handle_endtag(self,tag):
        if tag in self.BLOCKS:
            self.emit("\n")
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                _,self.hidden,self.quoted=self.stack[i]
                self.stack=self.stack[:i]
                break
    def handle_data(self,data):
        self.emit(data)

def html_text(value):
    parser=VisibleHTML()
    parser.feed(value)
    return "".join(parser.parts)

@dataclass
class Asset:
    name:str
    mime:str
    data:bytes
    content_id:str=""
    @property
    def hash(self):
        return digest(self.data)

@dataclass
class Message:
    key:str
    origin:str
    message_id:str
    parent_ids:list
    references:list
    subject:str
    sent_at:str
    headers:dict
    body:str
    assets:list=field(default_factory=list)
    warnings:list=field(default_factory=list)
    forwarded_parent:str=""
    def fingerprint(self):
        return digest(json.dumps({"version":VERSION,"parser_sha256":digest(Path(__file__).read_bytes()),"subject":self.subject,"body":self.body,"headers":self.headers,
            "sent_at":self.sent_at,"mid":self.message_id,"parents":self.parent_ids,"references":self.references,
            "assets":[(a.hash,a.name,a.mime,a.content_id) for a in self.assets],"warnings":self.warnings,
            "forwarded_parent":self.forwarded_parent},sort_keys=True))

def split_body(body):
    """Contiguous decoded-text ranges. Quoted copies stay available but out of search."""
    parts=[]
    offset=0
    quoted_tail=False
    signature=False
    for line in body.splitlines(keepends=True):
        clean=line.strip()
        if re.match(r"(?i)^On .{1,300}wrote:\s*$",clean) or re.match(r"(?i)^[-_ ]*(?:Original Message|Forwarded message)[-_ :]*$",clean):
            quoted_tail=True
        if clean=="--":
            signature=True
        kind="quoted" if quoted_tail or clean.startswith(">") else "signature" if signature else "body"
        if parts and parts[-1]["kind"]==kind:
            parts[-1]["end"]=offset+len(line)
        else:
            parts.append({"kind":kind,"start":offset,"end":offset+len(line)})
        offset+=len(line)
    return [{**p,"text":body[p["start"]:p["end"]]} for p in parts if body[p["start"]:p["end"]].strip()]

def parse_eml(data,origin,key,depth=0,forwarded_parent=""):
    if depth>8:
        raise ValueError("Nested email depth exceeds 8")
    if len(data)>MAX_SOURCE:
        raise ValueError("Email exceeds size limit")
    mail=BytesParser(policy=policy.default).parsebytes(data)
    headers={name:str(mail.get(name,"")) for name in ("From","To","Cc","Date","Subject","Message-ID","In-Reply-To","References")}
    body_part=mail.get_body(preferencelist=("plain","html"))
    warnings=[type(d).__name__ for d in mail.defects]
    body=""
    if body_part is not None:
        try:
            body=body_part.get_content()
        except (LookupError,UnicodeError):
            body=(body_part.get_payload(decode=True) or b"").decode("utf-8","replace")
            warnings.append("body_decode_replacement")
        if not isinstance(body,str):
            body=""
        if body_part.get_content_type()=="text/html":
            body=html_text(body)
            warnings.append("offsets_in_decoded_visible_html_text")
    if len(body)>2_000_000:
        raise ValueError("Decoded body exceeds 2 million characters")
    ids=message_ids(headers["Message-ID"])
    result=Message(key,origin,ids[0] if ids else "",message_ids(headers["In-Reply-To"]),
                   message_ids(headers["References"]),headers["Subject"],date_value(headers["Date"]) or "",
                   headers,body,warnings=warnings,forwarded_parent=forwarded_parent)
    nested=[]
    def visit(part,path):
        if part.get_content_type()=="message/rfc822":
            children=part.get_payload()
            for i,child in enumerate(children if isinstance(children,list) else []):
                raw=child.as_bytes(policy=policy.default)
                result.assets.append(Asset(part.get_filename() or "forwarded.eml","message/rfc822",raw,str(part.get("Content-ID",""))))
                nested.extend(parse_eml(raw,origin+"#"+path,key+"#"+path+"-"+str(i),depth+1,key))
            return
        if part.is_multipart():
            for i,child in enumerate(part.iter_parts()):
                visit(child,path+"."+str(i))
            return
        filename=part.get_filename()
        disposition=part.get_content_disposition()
        if part is body_part or (part.get_content_maintype()=="text" and disposition!="attachment" and not filename):
            return
        raw=part.get_payload(decode=True) or b""
        if len(raw)>MAX_PART:
            raise ValueError("Attachment exceeds 100 MB")
        if raw:
            result.assets.append(Asset(filename or "inline-"+path,part.get_content_type(),raw,str(part.get("Content-ID",""))))
    visit(mail,"mime")
    return [result]+nested

def json_messages(path,root):
    rows=[json.loads(s) for s in path.read_text(encoding="utf-8").splitlines() if s.strip()] if path.suffix==".jsonl" else json.loads(path.read_text(encoding="utf-8"))
    if isinstance(rows,dict):
        rows=[rows]
    messages=[]
    seen=set()
    for n,row in enumerate(rows):
        rid=str(row.get("id",n))
        if rid in seen:
            raise ValueError("Duplicate JSON message id")
        seen.add(rid)
        body=row.get("body_text")
        if body is None:
            body=html_text(row.get("body_html",""))
        if not isinstance(body,str):
            raise ValueError("body_text must be a string")
        headers={k:str(v) for k,v in row.get("headers",{}).items()}
        for role,values in row.get("participants",{}).items():
            headers[role]=values if isinstance(values,str) else ", ".join(values)
        def normalized_ids(value):
            values=[value] if isinstance(value,str) else value or []
            return [mid for item in values for mid in message_ids(str(item))]
        parent=normalized_ids(row.get("in_reply_to",[]))
        refs=normalized_ids(row.get("references",[]))
        mids=normalized_ids(str(row.get("message_id",rid)))
        if len(body)>2_000_000:
            raise ValueError("Decoded body exceeds 2 million characters")
        assets=[]
        for a in row.get("attachments",[]):
            source=(path.parent/a["path"]).resolve()
            try:
                source.relative_to(root.resolve())
            except ValueError as exc:
                raise ValueError("Attachment must stay inside the import root") from exc
            raw=source.read_bytes()
            if len(raw)>MAX_PART:
                raise ValueError("Attachment exceeds 100 MB")
            import mimetypes
            assets.append(Asset(a.get("filename",source.name),a.get("mime_type") or mimetypes.guess_type(source.name)[0] or "application/octet-stream",raw,a.get("content_id","")))
        key=path.relative_to(root).as_posix()+"#"+rid
        messages.append(Message(key,str(path),mids[0] if mids else "",parent,
            refs,str(row.get("subject","")),date_value(str(row.get("sent_at",""))) or "",
            headers,body,assets))
    return messages

def load_messages(source,root=None):
    source=Path(source).resolve()
    root=Path(root).resolve() if root is not None else source.parent if source.is_file() else source
    if not source.exists():
        raise ValueError("Import path does not exist")
    paths=[source] if source.is_file() else sorted(p for p in source.rglob("*") if p.is_file() and
        (p.suffix.lower() in {".eml",".mbox"} or p.name.endswith((".mail.json",".mail.jsonl"))))
    result=[]
    for path in paths:
        if path.stat().st_size>MAX_SOURCE:
            raise ValueError("Import file exceeds 250 MB: "+path.name)
        key=path.relative_to(root).as_posix()
        if path.suffix.lower()==".eml":
            result.extend(parse_eml(path.read_bytes(),str(path),key))
        elif path.suffix.lower()==".mbox":
            box=mailbox.mbox(path,create=False)
            try:
                for i,message in enumerate(box):
                    result.extend(parse_eml(message.as_bytes(),str(path)+"#"+str(i),key+"#"+str(i)))
            finally:
                box.close()
        elif path.suffix.lower() in {".json",".jsonl"}:
            result.extend(json_messages(path,root))
        else:
            raise ValueError("Supported email inputs: .eml, .mbox, .json/.jsonl or a folder")
    return result
