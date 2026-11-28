"""Blind review packet and strict importer. Empty judgments remain pending."""
import argparse
import csv
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import random
from itertools import combinations
from indexing_workflow.connection_demo import source_card
from .event_metrics import reference_stances

FIELDS=["review_id","reviewer","decision","reason","supporting_document_ids","confidence"]
DECISIONS={"question":{"supported","refuted","conflicting","insufficient_evidence","uncertain"},
           "connection":{"corroboration","joint_refutation","conflicting_accounts","possible_development","unrelated","uncertain"}}

def build_packet(questions,traces,root):
    root=Path(root)
    root.mkdir(parents=True,exist_ok=True)
    lookup={q["id"]:q for q in questions}
    mapping, cards, question_cards=[],[],[]
    for q in questions:
        review_id="Q-"+sha256(q["id"].encode()).hexdigest()[:10]
        mapping.append({"review_id":review_id,"kind":"question","question_id":q["id"]})
        trace=next(t for t in traces if t["id"]==q["id"] and t["method"]=="legacy")
        question_cards.append("<article><h2>"+review_id+"</h2><p>"+escape(q["query"])+"</p><p><strong>Statement:</strong> "+escape(q["claim"])+"</p>"+"".join(source_card(h["citation"]) for h in trace["response"]["retrieved"])+"</article>")
    candidates={}
    for trace in traces:
        if trace["method"] not in {"legacy","events"}:
            continue
        for c in trace["response"]["connections"]:
            key=(trace["id"],c["left"]["document_id"],c["left"]["start"],c["right"]["document_id"],c["right"]["start"])
            record=candidates.setdefault(key,{"question":lookup[trace["id"]],"left":c["left"],"right":c["right"],"origins":[]})
            record["origins"].append({"method":trace["method"],"relation":c["relation"],"assessment":c["assessment"]})
    rng=random.Random(42)
    pools={domain:[r for r in candidates.values() if r["question"]["domain"]==domain] for domain in ("news","research","technical")}
    for pool in pools.values():
        rng.shuffle(pool)
    chosen=[]
    while len(chosen)<25 and any(pools.values()):
        for pool in pools.values():
            if pool and len(chosen)<25:
                chosen.append(pool.pop())
    missed=[]
    sources=json.loads(Path("data/events/manifest.json").read_text())["sources"]
    for q in questions:
        stances=reference_stances(q)
        if len(stances)<2:
            continue
        event=next(t["response"] for t in traces if t["id"]==q["id"] and t["method"]=="events")
        accepted={tuple(sorted((c["left"]["document_id"],c["right"]["document_id"]))) for c in event["connections"] if c["assessment"]=="model_supported_candidate"}
        for a,b in combinations(sorted(stances),2):
            if (a,b) in accepted:
                continue
            sides=[]
            for docid in (a,b):
                e=next(e for e in q["evidence"] if e["document_id"]==docid)
                source=next(s for s in sources if s["id"]==docid)
                sides.append({"document_id":docid,"title":source["title"],"url":source["url"],"published":source["published"],
                              "text":e["text"],"start":e["start"],"end":e["end"],"sha256":sha256(e["text"].encode()).hexdigest()})
            missed.append({"question":q,"left":sides[0],"right":sides[1],"origins":[{"selection":"missed_provisional_reference"}]})
    rng.shuffle(missed)
    for i,record in enumerate(chosen+missed[:5]):
        review_id="C-"+sha256((record["question"]["id"]+str(i)).encode()).hexdigest()[:10]
        mapping.append({"review_id":review_id,"kind":"connection","question_id":record["question"]["id"],
                        "origins":record["origins"],"left":record["left"],"right":record["right"]})
        cards.append("<article><h2>"+review_id+"</h2><p><strong>Statement:</strong> "+escape(record["question"]["claim"])+"</p>"+source_card(record["left"])+source_card(record["right"])+"</article>")
    rng.shuffle(cards)
    header='<!doctype html><meta charset="utf-8"><title>Independent evidence review</title><style>body{max-width:1000px;margin:30px auto;font:16px/1.6 system-ui;padding:20px}article{border-top:2px solid #777;padding:20px 0}blockquote{white-space:pre-wrap}h3{font-size:17px}</style>'
    intro="<h1>Independent evidence review</h1><p>Record judgments in judgments.csv. Labels and checker identities are withheld here. Read the full source links when the excerpts do not settle the statement. Do not count publication order as event order or shared names as proof of a relationship. Mark uncertain when needed.</p>"
    (root/"questions.html").write_text(header+intro+"".join(question_cards),encoding="utf-8")
    (root/"connections.html").write_text(header+intro+"".join(cards),encoding="utf-8")
    (root/"mapping_for_analysis.json").write_text(json.dumps(mapping,indent=2,ensure_ascii=False),encoding="utf-8")
    with (root/"judgments.csv").open("w",newline="",encoding="utf-8") as handle:
        writer=csv.DictWriter(handle,fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows({"review_id":m["review_id"]} for m in mapping)
    return {"status":"pending","independent_reviewers":0,"questions":len(questions),
            "returned_connection_candidates":len(chosen),"missed_reference_pairs":min(5,len(missed)),
            "selection":"Seed 42, domain round-robin random candidates from legacy/events; then up to 5 missed reference pairs. Not a population precision estimate."}

def import_reviews(csv_path,mapping_path):
    mapping={m["review_id"]:m for m in json.loads(Path(mapping_path).read_text())}
    with Path(csv_path).open(encoding="utf-8-sig",newline="") as handle:
        rows=list(csv.DictReader(handle))
    seen,complete,pending=set(),[],[]
    for row in rows:
        rid=row["review_id"]
        if rid not in mapping or rid in seen:
            raise ValueError("Unknown or duplicate review ID: "+rid)
        seen.add(rid)
        verdict=row["decision"].strip()
        if not verdict:
            if any(row.get(k,"").strip() for k in FIELDS[1:]):
                raise ValueError("Partially filled review: "+rid)
            pending.append(rid)
            continue
        if verdict not in DECISIONS[mapping[rid]["kind"]]:
            raise ValueError("Invalid judgment: "+rid)
        if not row["reviewer"].strip() or not row["reason"].strip():
            raise ValueError("Reviewer and reason required: "+rid)
        if row["confidence"].strip() not in {"low","medium","high"}:
            raise ValueError("Confidence must be low, medium or high")
        complete.append({**row,"kind":mapping[rid]["kind"],"question_id":mapping[rid]["question_id"]})
    if seen != set(mapping):
        raise ValueError("Missing review rows")
    return {"status":"complete" if not pending else "pending","completed":len(complete),"pending":len(pending),
            "judgments":complete,"note":"Reviewer identity is self-reported; this importer does not establish independence."}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv")
    parser.add_argument("--mapping",required=True)
    parser.add_argument("--output",required=True)
    args=parser.parse_args()
    result=import_reviews(args.csv,args.mapping)
    Path(args.output).write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="judgments"},indent=2))
if __name__=="__main__":
    main()
