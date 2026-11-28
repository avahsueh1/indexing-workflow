"""Postprocess frozen predictions; no model execution or settings changes."""
import gzip
import json
from pathlib import Path
from statistics import mean
from .event_review import import_reviews

def main():
    root=Path("reports/events/evaluation")
    traces=[json.loads(line) for line in gzip.decompress((root/"predictions.jsonl.gz").read_bytes()).decode().splitlines()]

    from collections import Counter
    diagnostics=[]
    for t in traces:
        if t["collection"]!="public" or t["method"]!="events":
            continue
        counts=Counter()
        examples=[]
        for hit in t["response"]["retrieved"]:
            scores=(hit.get("claim_assessment") or {}).get("scores",{})
            if scores.get("reason"):
                counts[scores["reason"]]+=1
            for rejected in scores.get("rejected_events",[]):
                counts.update(rejected.get("reasons",[]))
                if rejected.get("reason"):
                    counts[rejected["reason"]]+=1
                if len(examples)<3 and rejected.get("event"):
                    examples.append({"document_id":hit["citation"]["document_id"],"sentence":rejected["event"]["sentence"],
                                     "actor":rejected["event"].get("actor"),"target":rejected["event"].get("target"),
                                     "action":rejected["event"]["action"],"reasons":rejected.get("reasons",[])})
        diagnostics.append({"id":t["id"],"claim":t["response"]["claim"],"predicted":t["response"]["claim_status"],
                            "reason_occurrences":dict(counts),"examples":examples})
    (root/"event_rejection_diagnostics.json").write_text(json.dumps(diagnostics,indent=2,ensure_ascii=False),encoding="utf-8")

    old=json.loads(Path("reports/connections/connection_review.json").read_text())
    review=[]
    for n,item in enumerate(old,1):
        original=item["connection"]
        pair={original["left"]["document_id"],original["right"]["document_id"]}
        methods={}
        for method in ("legacy","sentence","events"):
            response=next(t["response"] for t in traces if t["collection"]=="regression" and t["id"]==item["question_id"] and t["method"]==method)
            candidates=[c for c in response["connections"] if {c["left"]["document_id"],c["right"]["document_id"]}==pair]
            methods[method]={"same_relation_accepted":any(c["assessment"]=="model_supported_candidate" and c["relation"]==original["relation"] for c in candidates),
                             "any_relation_accepted":any(c["assessment"]=="model_supported_candidate" for c in candidates),
                             "returned_relations":[c["relation"] for c in candidates]}
        review.append({"number":n,"id":item["question_id"],"document_pair":sorted(pair),
                       "old_relation":original["relation"],"prior_assistant_verdict":item["review"]["verdict"],
                       "prior_reason":item["review"]["reason"],"methods":methods})
    summaries={}
    for method in ("legacy","sentence","events"):
        good=[r for r in review if r["prior_assistant_verdict"]=="supported"]
        bad=[r for r in review if r["prior_assistant_verdict"]=="misleading"]
        summaries[method]={"previously_supported":len(good),"supported_same_relation_retained":sum(r["methods"][method]["same_relation_accepted"] for r in good),
                           "previously_misleading":len(bad),"misleading_same_relation_retained":sum(r["methods"][method]["same_relation_accepted"] for r in bad),
                           "misleading_pair_any_relation_accepted":sum(r["methods"][method]["any_relation_accepted"] for r in bad)}
    (root/"prior_25_review_regression.json").write_text(json.dumps({"note":"Prior assistant judgments, observed development cases; match document pair and relation, not exact passage. No new independent review.", "summary":summaries,"cases":review},indent=2),encoding="utf-8")
    lines=["# Prior 25-connection regression","","These are reused assistant judgments, not new independent review. Matching compares document pair and relation; sentence citations may differ.","","| Method | Useful relations retained (of 17) | Misleading relations retained (of 8) |","|---|---:|---:|"]
    for method,m in summaries.items():
        lines.append(f"| {method} | {m['supported_same_relation_retained']} | {m['misleading_same_relation_retained']} |")
    lines += ["","| Case | Prior review | Legacy retained | Sentence retained | Event retained |","|---|---|---|---|---|"]
    for r in review:
        lines.append("| "+r["id"]+" | "+r["prior_assistant_verdict"]+" | "+" | ".join(str(r["methods"][method]["same_relation_accepted"]) for method in ("legacy","sentence","events"))+" |")
    (root/"PRIOR_REVIEW_REGRESSION.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    mapping=json.loads((root/"review/mapping_for_analysis.json").read_text())
    cards=["# Independent connection review","","**Pending.** Record your judgments in [judgments.csv](judgments.csv). Do not consult mapping_for_analysis.json or provisional labels before reviewing. This packet mixes returned candidates and missed reference pairs without showing checker identities.","",
           "Choose corroboration, joint_refutation, conflicting_accounts, possible_development, unrelated, or uncertain. Check who acted, what happened, scope, dates, and whether each passage supports the statement. A shared name alone is insufficient. Separate event dates from publication dates.",""]
    questions={json.loads(line)["id"]:json.loads(line) for line in Path("benchmarks/events/questions.jsonl").read_text().splitlines()}
    for m in mapping:
        if m["kind"]!="connection":
            continue
        cards += ["## "+m["review_id"],"","Statement: "+questions[m["question_id"]]["claim"],""]
        for side in ("left","right"):
            c=m[side]
            cards += ["["+c["title"]+"]("+c["url"]+")", "","> "+c["text"].replace("\n","\n> "),"",
                      f"Document {c['document_id']}, characters {c['start']}–{c['end']}.",""]
    (root/"review/CONNECTIONS.md").write_text("\n".join(cards)+"\n",encoding="utf-8")
    pending=import_reviews(root/"review/judgments.csv",root/"review/mapping_for_analysis.json")
    assert pending["completed"]==0,"Do not overwrite a reviewed packet"
    (root/"review/STATUS.json").write_text(json.dumps(pending,indent=2),encoding="utf-8")
    print(json.dumps(summaries,indent=2))
if __name__=="__main__":
    main()
