"""Conservative mention resolution and evidence-grounded event candidates.

This is a rules-based prototype, not a general semantic parser. Event participants
are co-mentioned entities, not asserted subject/object arguments. No causal or
contradiction relation is inferred from co-occurrence.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import math
import re

from .graph import ALIAS, NAMES, norm
from .retrieval import STOP, tokens

GENERIC = set("ceo cfo cto coo vp president conclusions conclusion results result background methods method objective objectives discussion importance purpose design setting participants abstract significance funding copyright introduction summary et est edt pst pdt gmt utc am pm ci or aor hr rr sd se p dna rna ipo gdp usd isbn doi http https www oh date kickoff author source category published".split())
GENERIC.add('date kickoff')
LEADING = re.compile(r"^(?:On|In|At|From|With|By|During|After|Before|Meanwhile|However)\s+")
BIO = re.compile(r"(?<![\w])(?:\d+\([A-Za-z]+\)[A-Za-z]+|[A-Za-z]{1,8}[-/]\d+[A-Za-z\u03b1-\u03c9]*|[A-Za-z]{1,6}\d+[A-Za-z]*)(?![\w])")
TRIGGERS = {
    "announce": r"announce(?:s|d|ment)?", "launch": r"launch(?:es|ed|ing)?",
    "recall": r"recall(?:s|ed|ing)?", "approve": r"approv(?:e|es|ed|al)",
    "acquire": r"acquir(?:e|es|ed|ing)", "appoint": r"appoint(?:s|ed|ment)?",
    "resign": r"resign(?:s|ed|ation)?", "inhibit": r"inhibit(?:s|ed|ion)?",
    "activate": r"activat(?:e|es|ed|ion)", "report": r"report(?:s|ed)?",
}
EVENT_RE = re.compile(r"\b(?:" + "|".join(TRIGGERS.values()) + r")\b", re.I)
DATE_RE = re.compile(r"\b(?:\d{4}-\d{2}-\d{2}|(?:Jan(?:uary)?|Feb(?:ruary)?|March|April|May|June|July|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:,?\s+\d{4})?)\b")


def alias_valid(long, short):
    """Initialism validation; rejects headings such as Date Kickoff (ET)."""
    words = re.findall(r"[A-Za-z0-9]+", long)
    words = [w for w in words if w.casefold() not in {"the", "of", "for", "and", "in", "to"}]
    letters = "".join(w[0] for w in words).casefold()
    return len(words) >= 2 and letters == re.sub(r"[^a-z0-9]", "", short.casefold()) and norm(short) not in GENERIC


class GroundedGraph:
    def __init__(self, passages, documents=()):
        self.passages = passages
        self.passage_terms = [set(tokens(p.text)) for p in passages]
        self.entities = {}
        self.mentions = []
        self.by_passage = defaultdict(set)
        self.by_entity = defaultdict(set)
        self.alias_evidence = []
        self.rejected_aliases = []
        self.events = []
        self.events_by_passage = defaultdict(list)
        aliases, local = defaultdict(set), defaultdict(set)
        for p in passages:
            for m in ALIAS.finditer(p.text):
                long, short = m.group(1), m.group(2)
                record = {"passage_id": p.id, "start": m.start(), "end": m.end(), "quote": m.group(), "alias": short, "canonical": long}
                if not alias_valid(long, short):
                    self.rejected_aliases.append(record)
                    continue
                aliases[(p.corpus, norm(short))].add(norm(long))
                local[(p.document_id, norm(short))].add(norm(long))
                self.alias_evidence.append(record)
        for i, p in enumerate(passages):
            spans = [(m.start(), m.end(), m.group()) for m in NAMES.finditer(p.text)]
            bio = [(m.start(), m.end(), m.group()) for m in BIO.finditer(p.text)]
            spans += bio
            for m in ALIAS.finditer(p.text):
                if alias_valid(m.group(1), m.group(2)):
                    spans += [(m.start(n), m.end(n), m.group(n)) for n in (1, 2)]
            seen = set()
            for start, end, surface in sorted(spans):
                prefix = LEADING.match(surface)
                if prefix:
                    start += prefix.end()
                    surface = p.text[start:end]
                key = norm(surface)
                if key in GENERIC or key in STOP or len(surface) < 2 or (start, end) in seen:
                    continue
                if any(a <= start and end <= b and (a, b) != (start, end) for a, b, _ in bio):
                    continue
                # Numeric dates and measurement-only strings are not biomedical IDs.
                if re.fullmatch(r"\d+(?:st|nd|rd|th|pm|am)?", surface, re.I):
                    continue
                seen.add((start, end))
                targets = aliases.get((p.corpus, key), set())
                ambiguous = len(targets) > 1
                if ambiguous:
                    choices = local.get((p.document_id, key), set())
                    key = next(iter(choices)) if len(choices) == 1 else f"{p.document_id}::{key}"
                elif len(targets) == 1:
                    # A single definition is evidence, but scope bare acronyms to
                    # documents lacking that definition to prevent global poisoning.
                    choices = local.get((p.document_id, norm(surface)), set())
                    key = next(iter(choices)) if len(choices) == 1 else key
                eid = sha256(f"{p.corpus}\0{key}".encode()).hexdigest()[:20]
                kind = "biomedical_identifier_candidate" if BIO.fullmatch(surface) else ("acronym_candidate" if surface.isupper() else "name_candidate")
                e = self.entities.setdefault(eid, {"id": eid, "canonical": key, "labels": set(), "kind": kind})
                e["labels"].add(surface)
                self.mentions.append({"entity_id": eid, "passage_id": p.id, "start": start, "end": end,
                                      "quote": surface, "ambiguous": ambiguous})
                self.by_passage[i].add(eid)
                self.by_entity[eid].add(i)
        self.entity_documents = {e: {passages[i].document_id for i in members} for e, members in self.by_entity.items()}
        self.document_count = len({p.document_id for p in passages})
        published = {d.id: d.published for d in documents}
        mentions_by_passage = defaultdict(list)
        event_ids = set()
        for mention in self.mentions:
            mentions_by_passage[mention["passage_id"]].append(mention)
        for i, p in enumerate(passages):
            for match in re.finditer(r"[^.!?\n]+(?:[.!?]|$)", p.text):
                sentence = match.group()
                # Header metadata is not an event statement.
                if re.match(r"\s*(Title|Author|Source|Category|Published):", sentence):
                    continue
                for trigger in EVENT_RE.finditer(sentence):
                    participants = sorted({m["entity_id"] for m in mentions_by_passage[p.id]
                                           if match.start() <= m["start"] and m["end"] <= match.end()})
                    if not participants:
                        continue
                    action = next(k for k, pattern in TRIGGERS.items() if re.fullmatch(pattern, trigger.group(), re.I))
                    before = sentence[max(0, trigger.start() - 60):trigger.start()].casefold()
                    a, b = p.start + match.start(), p.start + match.end()
                    event = {"id": sha256(f"{p.document_id}:{a}:{b}:{action}".encode()).hexdigest()[:20],
                             "passage_id": p.id, "document_id": p.document_id, "action": action,
                             "participants": participants, "participant_semantics": "co-mentioned; roles not inferred",
                             "negated": bool(re.search(r"\b(?:not|never|no|denied|denies)\b", before)),
                             "uncertain": bool(re.search(r"\b(?:may|might|could|plans?|planned|expected|would|will|alleged)\b", before)),
                             "event_date_mentions": DATE_RE.findall(sentence), "publication_date": published.get(p.document_id, ""),
                             "start": a, "end": b, "quote": sentence,
                             "status": "event_mention_candidate", "source_url": p.source_url}
                    if event['id'] in event_ids:
                        continue
                    event_ids.add(event['id'])
                    self.events.append(event)
                    self.events_by_passage[i].append(event)

    def expand(self, seeds, query, limit=30, events=False):
        qterms = set(tokens(query))
        normalized_query = norm(query)
        scores, paths = Counter(), {}
        for rank, (origin, _) in enumerate(seeds[:3], 1):
            for eid in sorted(self.by_passage.get(origin, ())):
                query_mentions_entity = any(re.search(r"(?<!\w)" + re.escape(norm(label)) + r"(?!\w)", normalized_query)
                                            for label in self.entities[eid]['labels'])
                doc_frequency = len(self.entity_documents[eid])
                if doc_frequency > max(8, self.document_count * .1):
                    continue
                members = self.by_entity[eid]
                for target in sorted(members):
                    if self.passages[target].document_id == self.passages[origin].document_id:
                        continue
                    # Query focus is a relevance heuristic, never evidence entailment.
                    target_terms = self.passage_terms[target]
                    overlap = len(qterms & target_terms) / max(1, len(qterms))
                    if not query_mentions_entity and overlap < .2:
                        continue
                    score = (1 / rank) * (1 + overlap) / (1 + math.log1p(doc_frequency))
                    proof = {"from_passage": self.passages[origin].id, "to_passage": self.passages[target].id,
                             "entity_id": eid, "entity": self.entities[eid]["canonical"], "relation": "shared_entity_candidate"}
                    if events:
                        related = [(a, b) for a in self.events_by_passage[origin] for b in self.events_by_passage[target]
                                   if eid in a["participants"] and eid in b["participants"] and a["action"] == b["action"]]
                        if related:
                            a, b = related[0]
                            score *= 1.5
                            proof.update({"relation": "related_event_candidate", "source_event": a["id"], "target_event": b["id"],
                                          "action": a["action"], "polarity_matches": a["negated"] == b["negated"],
                                          "same_event_asserted": False})
                    scores[target] += score
                    if target not in paths or score > paths[target][0]:
                        paths[target] = (score, proof)
        return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:limit], {i: p[1] for i, p in paths.items()}

    def story_bundles(self, limit=20):
        by_entity = defaultdict(list)
        for event in self.events:
            for eid in event["participants"]:
                by_entity[eid].append(event)
        bundles = []
        for eid, events in by_entity.items():
            if len({e["document_id"] for e in events}) < 2:
                continue
            bundles.append({"entity": self.entities[eid]["canonical"],
                            "events": sorted(events, key=lambda e: (e["publication_date"], e["document_id"], e["start"])),
                            "interpretation": "Event mentions ordered by publication date; event dates, roles, causality and contradictions require review."})
        return sorted(bundles, key=lambda b: (-len(b["events"]), b["entity"]))[:limit]
