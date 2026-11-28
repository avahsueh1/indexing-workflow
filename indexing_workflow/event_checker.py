"""Sentence NLI with optional participant/action/time guards and cited event frames."""
from hashlib import sha256
import time
from .claim_verifier import decision
from .connections import ConnectionExplorer
from .event_frames import EventParser, frame_alignment, role_matches, serializable

class SentenceVerifier:
    def __init__(self, model, parser, threshold=.9, guard=True, max_sentences=8):
        self.model, self.parser = model, parser
        self.threshold, self.guard, self.max_sentences = threshold, guard, max_sentences
        self.cache = {}

    def score(self, pairs):
        output = []
        for premise, hypothesis in pairs:
            key = (premise,hypothesis)
            if key in self.cache:
                output.append(self.cache[key])
                continue
            claims = self.parser.parse(hypothesis)
            roots = [f for f in claims if f["sentence_start"]==0]
            # Multiple predicates are retained, but require one aligned event.
            if not claims:
                result = {"assessment":"not_assessed","reason":"no_claim_event"}
                self.cache[key] = result
                output.append(result)
                continue
            events = self.parser.parse(premise)
            units = {}
            rejected = []
            for event in events:
                alignments = [(frame_alignment(event,c),c) for c in claims]
                valid = [(a,c) for a,c in alignments if a["aligned"]]
                if self.guard and not valid:
                    rejected.append({"event":serializable(event),"reasons":sorted({r for a,c in alignments for r in a["reasons"]})})
                    continue
                alignment, claim = (valid or alignments)[0]
                identity = (event["sentence_start"],event["sentence_end"])
                units.setdefault(identity,[]).append((event,claim,alignment))
            # Same sentence budget/order for sentence-only and guarded variants.
            # Select candidate sentences before the role filter, to avoid giving the guard extra retrieval.
            all_spans = sorted({(e["sentence_start"],e["sentence_end"]) for e in events})[:self.max_sentences]
            units = {span:units[span] for span in all_spans if span in units}
            spans = list(units)
            predictions = self.model.score([(premise[a:b],hypothesis) for a,b in spans])
            accepted, neutral = [], []
            for span, scores in zip(spans,predictions):
                verdict = decision(scores,self.threshold)
                candidates = units[span]
                if verdict=="refuted" and self.guard:
                    candidates = [x for x in candidates if x[2]["explicit_opposition"]]
                    if not candidates:
                        rejected.append({"sentence_start":span[0],"sentence_end":span[1],
                                         "reason":"contradiction_score_without_explicit_opposition","raw_scores":scores})
                        continue
                event, claim, alignment = candidates[0]
                evidence = {"start":span[0],"end":span[1],"text":premise[span[0]:span[1]],
                            "event":serializable(event),"claim_event":serializable(claim),"alignment":alignment}
                row = {**scores,"evidence":evidence,"sentence_decision":verdict}
                (accepted if verdict in {"supported","refuted"} else neutral).append(row)
            decisions = {r["sentence_decision"] for r in accepted}
            if decisions=={"supported","refuted"}:
                result = {"assessment":"not_assessed","reason":"opposing_sentences_need_review","alternatives":accepted}
            elif accepted:
                result = max(accepted,key=lambda r:max(r.get("entailment",0),r.get("contradiction",0)))
            elif neutral:
                result = max(neutral,key=lambda r:r.get("neutral",0))
            else:
                result = {"assessment":"not_assessed","reason":"no_aligned_decisive_sentence" if self.guard else "no_decisive_sentence"}
            result = {**result,"guard_enabled":self.guard,"candidate_sentences":len(all_spans),
                      "scored_sentences":len(spans),"rejected_events":rejected[:12]}
            self.cache[key] = result
            output.append(result)
        return output

def sentence_citation(context, scores):
    unit = scores.get("evidence")
    if not unit:
        return context
    start, end = context["start"]+unit["start"], context["start"]+unit["end"]
    text = unit["text"]
    assert context["text"][unit["start"]:unit["end"]]==text
    return {**context,"start":start,"end":end,"text":text,"sha256":sha256(text.encode()).hexdigest(),
            "context_start":context["start"],"context_end":context["end"]}

class EventConnectionExplorer(ConnectionExplorer):
    def __init__(self,index,verifier=None,parser=None,guard=True):
        self.parser = parser or EventParser()
        self.guard = guard
        wrapped = SentenceVerifier(verifier,self.parser,index.config["nli_threshold"],guard) if verifier else None
        super().__init__(index,wrapped)

    def explore(self,query,claim="",method="bm25",max_per_document=2,top_k=10):
        started = time.perf_counter()
        # Without a supplied atomic statement, expose event candidates, not passage-NLI assertions.
        verifier = self.verifier
        if not claim:
            self.verifier = None
        try:
            result = super().explore(query,claim,method,max_per_document,top_k)
        finally:
            self.verifier = verifier
        for hit in result["retrieved"]:
            context = hit["citation"]
            hit["event_candidates"] = [serializable(f) for f in self.parser.parse(context["text"])][:12]
            assessment = hit["claim_assessment"]
            if assessment:
                hit["supporting_sentence"] = sentence_citation(context,assessment["scores"]) if assessment["scores"].get("evidence") else None
        for connection in result["connections"]:
            left_context,right_context = connection["left"],connection["right"]
            scores = connection.get("model_scores") or {}
            left_score,right_score = scores.get("left",{}),scores.get("right",{})
            connection["left"] = sentence_citation(left_context,left_score)
            connection["right"] = sentence_citation(right_context,right_score)
            left_event = left_score.get("evidence",{}).get("event")
            right_event = right_score.get("evidence",{}).get("event")
            connection["left_event"],connection["right_event"] = left_event,right_event
            if connection["assessment"]=="unverified":
                connection["relation"]="uncertain"
                connection["explanation"]="The retrieved passages share a name, but a supported event relationship has not been established."
            if left_event and right_event and connection["relation"]=="conflicting_accounts":
                a,b = set(left_event["dates"]),set(right_event["dates"])
                if a and b and a.isdisjoint(b):
                    connection.update(relation="possible_development",assessment="unverified",
                                      explanation="Aligned participants and actions have different event-date mentions. This may be a later development; it is not an established contradiction.")
            if not claim and self.guard:
                matches=[]
                for a in self.parser.parse(left_context["text"]):
                    for b in self.parser.parse(right_context["text"]):
                        actor_ok=role_matches(a.get("actor"),b.get("actor"))
                        target_ok=not a.get("target") and not b.get("target") or role_matches(a.get("target"),b.get("target"))
                        if actor_ok and target_ok and a["family"]==b["family"] and a["dates"] and b["dates"] and set(a["dates"]).isdisjoint(b["dates"]):
                            matches.append((a,b))
                if matches:
                    a,b=matches[0]
                    connection.update(relation="possible_development",assessment="unverified",
                                      explanation="A syntactic participant/action match has different event-date mentions. Inspect the actual events and dates.",
                                      left_event=serializable(a),right_event=serializable(b))
        result["checker"]="events" if self.guard else "sentence"
        result["parser"]=self.parser.version
        result["status"]="candidates_found" if any(c["assessment"]=="model_supported_candidate" for c in result["connections"]) else "needs_review"
        result["wall_seconds"]=time.perf_counter()-started
        result["caution"]="Syntactic roles and model assessments can be wrong. Missing roles, conditions, dates or support remain uncertain. A possible development is a review candidate; publication order is not event order."
        return result
