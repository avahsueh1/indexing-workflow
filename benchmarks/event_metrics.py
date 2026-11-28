"""Evaluation only: never imported by indexing or query modules."""
from collections import Counter
from itertools import combinations
from statistics import mean

def average(values):
    return mean(values) if values else None

def reference_stances(question):
    if "evidence" in question:
        return {e["document_id"]:e["stance"] for e in question["evidence"]}
    return {**{d:"supported" for d in question.get("support_documents",[])},
            **{d:"refuted" for d in question.get("refute_documents",[])}}

def expected_relation(a,b):
    return "corroboration" if a==b=="supported" else "joint_refutation" if a==b=="refuted" else "conflicting_accounts"

def case_metrics(q,response):
    stances=reference_stances(q)
    docs=set(stances)
    retrieved=[h["citation"] for h in response["retrieved"]]
    accepted=[c for c in response["connections"] if c["assessment"]=="model_supported_candidate"]
    reference_pairs={tuple(sorted((a,b))):expected_relation(stances[a],stances[b]) for a,b in combinations(sorted(docs),2)}
    matched=set()
    for c in accepted:
        key=tuple(sorted((c["left"]["document_id"],c["right"]["document_id"])))
        if reference_pairs.get(key)==c["relation"]:
            matched.add(key)
    row={"id":q["id"],"gold":q["gold_decision"],"predicted":response["claim_status"],
         "correct":q["gold_decision"]==response["claim_status"],
         "accepted_connections":len(accepted),"reference_pairs":len(reference_pairs),
         "matched_reference_pairs":len(matched),"unmatched_accepted_connections":len(accepted)-len(matched),
         "wall_seconds_with_shared_caches":response["wall_seconds"]}
    for k in (5,10):
        got={c["document_id"] for c in retrieved[:k]}
        row[f"reference_doc_recall@{k}"]=len(docs&got)/len(docs) if docs else None
        row[f"all_reference_docs@{k}"]=docs<=got if len(docs)>=2 else None
        evidence=q.get("evidence",[])
        # Count a reference span only if a retrieved passage fully contains it.
        row[f"reference_span_recall@{k}"]=average([any(c["document_id"]==e["document_id"] and c["start"]<=e["start"] and c["end"]>=e["end"] for c in retrieved[:k]) for e in evidence])
    return row

def aggregate(rows):
    answerable=[r for r in rows if r["gold"]!="insufficient_evidence"]
    unsupported=[r for r in rows if r["gold"]=="insufficient_evidence"]
    asserted=[r for r in rows if r["predicted"] not in {"insufficient_evidence","not_assessed"}]
    counts=Counter(r["gold"]+" -> "+r["predicted"] for r in rows)
    out={"cases":len(rows),"correct":sum(r["correct"] for r in rows),"accuracy":average([r["correct"] for r in rows]),
         "assertions":len(asserted),"incorrect_assertions":sum(not r["correct"] for r in asserted),
         "decision_precision":average([r["correct"] for r in asserted]),
         "supported_or_refuted_recall":average([r["correct"] for r in answerable]),
         "answerable_cases_declined":sum(r["predicted"]=="insufficient_evidence" for r in answerable),
         "unsupported_cases":len(unsupported),
         "unsupported_decline_rate":average([r["predicted"]=="insufficient_evidence" for r in unsupported]),
         "accepted_connections":sum(r["accepted_connections"] for r in rows),
         "reference_pairs":sum(r["reference_pairs"] for r in rows),
         "matched_reference_pairs":sum(r["matched_reference_pairs"] for r in rows),
         "confusion":dict(sorted(counts.items()))}
    out["reference_pair_recall"]=out["matched_reference_pairs"]/out["reference_pairs"] if out["reference_pairs"] else None
    out["reference_pair_match_rate_NOT_precision"]=out["matched_reference_pairs"]/out["accepted_connections"] if out["accepted_connections"] else None
    out["unmatched_accepted_connections_need_review"]=out["accepted_connections"]-out["matched_reference_pairs"]
    for metric in ("reference_doc_recall@5","reference_doc_recall@10","all_reference_docs@5","all_reference_docs@10",
                   "reference_span_recall@5","reference_span_recall@10","wall_seconds_with_shared_caches"):
        out[metric]=average([r[metric] for r in rows if r[metric] is not None])
    return out
