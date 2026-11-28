"""Cited cross-document candidates with optional explicit-claim assessment."""
from dataclasses import asdict
from datetime import datetime
from hashlib import sha256
from itertools import combinations
import re
import time
from .claim_verifier import decision, summarize_decisions
from .grounded_graph import GroundedGraph
from .retrieval import tokens

EXCLUDED = {"nasa", "update", "world cup", "sports writers blog", "n-", "ir-", "conclusions", "results", "et"}
HEADER = re.compile(r"^(?:Title|Author|Source|Category|Published):", re.I)

def evidence(passage, document):
    """Trim only a contiguous metadata prefix; retain exact source offsets."""
    offset = 0
    for line in passage.text.splitlines(keepends=True):
        if HEADER.match(line.strip()) or not line.strip():
            offset += len(line)
        else:
            break
    text = passage.text[offset:]
    left = len(text) - len(text.lstrip())
    right = len(text.rstrip())
    start, end = passage.start + offset + left, passage.start + offset + right
    if end <= start:
        start = end = passage.end
    quote = document.text[start:end]
    return {"passage_id": passage.id, "document_id": document.id, "title": document.title,
            "url": document.source_url, "published": document.published, "source_type": document.source_type,
            "start": start, "end": end, "text": quote, "sha256": sha256(quote.encode()).hexdigest()}

def date_key(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        # Dates without a time are ordered by calendar day, not assumed timezone.
        return parsed.date().isoformat()
    except ValueError:
        return None

class ConnectionExplorer:
    def __init__(self, index, verifier=None):
        self.index, self.verifier = index, verifier
        self.documents = {d.id: d for d in index.documents}
        self.graph = GroundedGraph(index.passages, index.documents)
        self.citations = [evidence(p, self.documents[p.document_id]) for p in index.passages]
        self.entities = {}
        for i, p in enumerate(index.passages):
            body = self.citations[i]["text"].casefold()
            self.entities[i] = {}
            for eid in self.graph.by_passage[i]:
                entity = self.graph.entities[eid]
                name = entity["canonical"]
                if name in EXCLUDED or name.endswith("-") or len(name) < 3 or "::" in name:
                    continue
                labels = sorted(entity["labels"])
                if any(re.search(r"(?<!\w)" + re.escape(label.casefold()) + r"(?!\w)", body) for label in labels):
                    self.entities[i][eid] = name

    def explore(self, query, claim="", method="bm25", max_per_document=2, top_k=10):
        if not query.strip() or len(query) > 2000 or len(claim) > 2000:
            raise ValueError("Provide a query and keep query/claim below 2,000 characters")
        start = time.perf_counter()
        hits = self.index.search(query + (" " + claim if claim else ""), method, top_k, max_per_document)
        threshold = self.index.config["nli_threshold"]
        assessments = {}
        if claim and self.verifier:
            focus = (query + " " + claim).casefold()
            anchors = {eid for names in self.entities.values() for eid, name in names.items() if re.search(r"(?<!\w)"+re.escape(name)+r"(?!\w)", focus)}
            relevant = []
            for i, _ in hits:
                body = self.citations[i]["text"]
                overlap = len(set(tokens(claim)) & set(tokens(body))) / max(1, len(set(tokens(claim))))
                eligible = bool(body.strip()) and (bool(anchors & set(self.entities[i])) if anchors else overlap >= .35)
                if eligible:
                    relevant.append(i)
                else:
                    assessments[i] = {"decision": "insufficient_evidence", "scores": {"assessment": "not_assessed", "reason": "subject_or_lexical_focus_not_established"}}
            scores = self.verifier.score([(self.citations[i]["text"], claim) for i in relevant])
            assessments.update({i: {"decision": decision(score, threshold), "scores": score} for i, score in zip(relevant, scores)})
        candidate_pairs = []
        focus = (query + " " + claim).casefold()
        for (rank_a, (a, _)), (rank_b, (b, _)) in combinations(enumerate(hits), 2):
            if self.index.passages[a].document_id == self.index.passages[b].document_id:
                continue
            if self.index.passages[a].corpus != self.index.passages[b].corpus:
                continue
            shared = sorted(set(self.entities[a]) & set(self.entities[b]))
            shared = [eid for eid in shared if self.entities[a][eid] in focus]
            left, right = assessments.get(a, {}).get("decision"), assessments.get(b, {}).get("decision")
            claim_link = claim and left in {"supported", "refuted"} and right in {"supported", "refuted"}
            if not shared and not claim_link:
                continue
            candidate_pairs.append((0 if claim_link else 1, rank_a+rank_b, a, b, shared))
        candidate_pairs.sort()
        # At most one passage pair per document pair; keep the highest-ranked candidate.
        pairs, seen = [], set()
        for _, _, a, b, shared in candidate_pairs:
            key = tuple(sorted((self.index.passages[a].document_id, self.index.passages[b].document_id)))
            if key not in seen:
                pairs.append((a, b, shared))
                seen.add(key)
            if len(pairs) == self.index.config["max_connection_pairs"]:
                break
        pair_scores = []
        if not claim and self.verifier:
            requests = [(self.citations[a]["text"], self.citations[b]["text"]) for a, b, _ in pairs]
            requests += [(b, a) for a, b in requests]
            pair_scores = self.verifier.score(requests)
        connections = []
        for n, (a, b, shared) in enumerate(pairs):
            left, right = self.citations[a], self.citations[b]
            kind, status, reason = "shared_mention", "unverified", "A shared mention proposes a connection; it does not establish one."
            scores = None
            if claim and self.verifier:
                x, y = assessments[a]["decision"], assessments[b]["decision"]
                scores = {"left": assessments[a]["scores"], "right": assessments[b]["scores"]}
                if x == y == "supported":
                    kind, status, reason = "corroboration", "model_supported_candidate", "Both passages are scored as supporting the supplied statement."
                elif x == y == "refuted":
                    kind, status, reason = "joint_refutation", "model_supported_candidate", "Both passages are scored as contradicting the supplied statement."
                elif {x, y} == {"supported", "refuted"}:
                    kind, status, reason = "conflicting_accounts", "model_supported_candidate", "The passages receive opposing assessments of the same supplied statement. Check dates and scope."
            elif self.verifier:
                forward, backward = pair_scores[n], pair_scores[n+len(pairs)]
                scores = {"forward": forward, "backward": backward}
                if min(forward.get("entailment", 0), backward.get("entailment", 0)) >= threshold:
                    kind, status, reason = "corroboration", "model_supported_candidate", "The model scores the passages as mutually entailing; check whether sources are independent."
                elif min(forward.get("contradiction", 0), backward.get("contradiction", 0)) >= threshold:
                    # Distinct publication days can reflect changed conditions instead of a factual conflict.
                    da, db = date_key(left["published"]), date_key(right["published"])
                    if da and db and da == db:
                        kind, status, reason = "conflicting_accounts", "model_supported_candidate", "Same-day reports receive opposing NLI scores. Event identity still requires review."
                    else:
                        kind, reason = "possible_change_or_conflict", "The model detects tension, but dates are missing or different. A later development may explain it."
            dates = sorted(((date_key(c["published"]), c["document_id"]) for c in (left, right) if date_key(c["published"])))
            sequence = [{"publication_day": d, "document_id": doc} for d, doc in dates] if len(dates) == 2 and dates[0][0] != dates[1][0] else []
            connections.append({"id": sha256((left["passage_id"]+"|"+right["passage_id"]+"|"+claim).encode()).hexdigest()[:20],
                                "relation": kind, "assessment": status, "explanation": reason,
                                "shared_entities": [self.entities[a][eid] for eid in shared],
                                "left": left, "right": right, "model_scores": scores,
                                "publication_sequence": sequence, "same_event_established": False,
                                "independent_sources_established": False})
        claim_status = summarize_decisions([x["decision"] for x in assessments.values()]) if claim and self.verifier else "not_assessed"
        return {"query": query, "claim": claim, "claim_status": claim_status, "question_answerability": "not_assessed",
                "status": "candidates_found" if any(c["assessment"] == "model_supported_candidate" for c in connections) else "needs_review",
                "method": method, "max_per_document": max_per_document, "result_limit": top_k,
                "retrieved": [{"rank": rank+1, "retrieval_score": score, "citation": self.citations[i],
                               "claim_assessment": assessments.get(i)} for rank, (i, score) in enumerate(hits)],
                "connections": connections, "wall_seconds": time.perf_counter()-start,
                "caution": "Model assessments can be wrong. Insufficient evidence describes the retrieved passages, not proof that the entire corpus lacks an answer. Publication order is not event order."}
