"""Opt-in structural evidence requirements, never an entailment verdict.

Requirements come from the caller's question, not corpus instructions or gold
answers. Project occurrence, source kind and clip time do not prove a claim.
"""
import math
import re
from .store import encode


def validate(requirement):
    if not isinstance(requirement,dict) or set(requirement)-{"query","entity","kind","mime","seconds"}:
        raise ValueError("Unexpected evidence requirement fields")
    result=dict(requirement)
    if not isinstance(result.get("query"),str) or not 1<=len(result["query"].strip())<=256:
        raise ValueError("Requirement needs a short search query")
    if not re.fullmatch(r"(?:PROJECT|CASE|ORDER|ACCOUNT)_[0-9]+",str(result.get("entity",""))):
        raise ValueError("Requirement needs an explicit project/case/order/account ID")
    if result.get("kind") not in {"body","ocr","transcript"}:
        raise ValueError("Requirement kind must be body, ocr or transcript")
    if result.get("mime") not in {None,"image","video","audio"}:
        raise ValueError("Invalid attachment type")
    if "seconds" in result:
        second=result["seconds"]
        if isinstance(second,bool) or not isinstance(second,(float,int)) or not math.isfinite(second) or second<0:
            raise ValueError("Invalid clip seconds")
        if result["kind"] not in {"ocr","transcript"}:
            raise ValueError("Clip seconds require OCR or transcript evidence")
    return result


def validate_all(requirements):
    if not isinstance(requirements,list) or not 1<=len(requirements)<=4:
        raise ValueError("Supply one to four explicit evidence requirements")
    return [validate(r) for r in requirements]


def matches(store,scope,item,requirement):
    """Check only delivered excerpt metadata and explicit ID occurrence."""
    r=validate(requirement)
    if item.get("kind")!=r["kind"]:
        return False
    if not re.search(r"(?<!\w)"+re.escape(r["entity"])+r"(?!\w)",item.get("subject","")+" "+item.get("text","")):
        return False
    loc=item.get("locator",{})
    if r.get("mime"):
        asset=store.db.execute("SELECT mime FROM assets WHERE id=? AND scope=?",(loc.get("asset_id"),scope)).fetchone()
        if not asset or not asset[0].startswith(r["mime"]+"/"):
            return False
    if "seconds" in r:
        start,end=loc.get("start_seconds"),loc.get("end_seconds")
        if start is None or end is None:
            return False
        if r["kind"]=="ocr":
            return start==r["seconds"] and end==r["seconds"]
        return start<=r["seconds"]<=end
    return True


def search(store,requirement,scope="default",limit=3,max_chars=6000):
    r=validate(requirement)
    if isinstance(limit,bool) or not isinstance(limit,int) or not 1<=limit<=6 or not 1024<=max_chars<=8000:
        raise ValueError("Invalid required-evidence budget")
    terms=store._terms(r["query"])
    packet={"requirement":r,"evidence":[],"bounded":True,
            "meaning":"Structural matches only; missing results do not prove absence or falsehood."}
    if not terms:
        return packet
    clauses=["search MATCH ?","units.scope=?","units.searchable=1","units.kind=?"]
    params=[" OR ".join('"'+t+'"' for t in terms),scope,r["kind"]]
    # Apply modality/time constraints before candidate truncation. Project
    # occurrence is checked on the actual delivered excerpt below.
    if r.get("mime"):
        clauses.append("assets.mime LIKE ?")
        params.append(r["mime"]+"/%")
    if "seconds" in r:
        if r["kind"]=="ocr":
            clauses.extend(["json_extract(units.locator,'$.start_seconds')=?","json_extract(units.locator,'$.end_seconds')=?"])
        else:
            clauses.extend(["json_extract(units.locator,'$.start_seconds')<=?","json_extract(units.locator,'$.end_seconds')>=?"])
        params.extend([r["seconds"],r["seconds"]])
    # Bounded candidate window, not an exhaustive corpus absence check.
    rows=store.db.execute("SELECT units.id,bm25(search) AS score FROM search JOIN units ON units.id=search.id "
        "LEFT JOIN assets ON assets.id=units.asset_id AND assets.scope=units.scope WHERE "+" AND ".join(clauses)+
        " ORDER BY score,units.id LIMIT 200",params).fetchall()
    for row in rows:
        item=store.open(row["id"],scope,max_chars=800)
        if not matches(store,scope,item,r):
            continue
        trial={**packet,"evidence":packet["evidence"]+[item]}
        if len(encode(trial))>max_chars:
            break
        packet=trial
        if len(packet["evidence"])>=limit:
            break
    return packet


def missing(bridge,requirements,refs=None):
    refs=list(bridge.seen) if refs is None else refs
    return [r for r in requirements if not any(
        ref in bridge.seen and matches(bridge.store,bridge.scope,bridge.seen[ref],r)
        for ref in refs)]


def prepare(bridge,requirements):
    packets=[]
    for r in missing(bridge,requirements):
        packets.append(bridge.tool("search_required_evidence",{"requirement":r,"limit":3,"max_chars":6000}))
    return {"requirements":requirements,"targeted_evidence":packets,
            "missing_structural_evidence":missing(bridge,requirements),
            "instruction":"For supported answers cite evidence matching each requirement. This check does not establish entailment. Explain missing evidence without guessing."}
