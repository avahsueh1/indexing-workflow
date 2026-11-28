"""Evidence graph: passages -> literal mentions -> conservatively resolved entities.

Edges mean shared mentions or explicitly declared aliases. They never imply cause,
agreement, or event identity. This module is independent of benchmark labels.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict
from hashlib import sha256
import math
import re
import unicodedata

from .retrieval import STOP, tokens

ALIAS = re.compile(r"\b([A-Z][A-Za-z-]*(?:[ -]+(?:[A-Z][A-Za-z-]*|of|and|for|the)){1,7})\s*\(([A-Z][A-Z0-9-]{1,14})\)")
NAMES = re.compile(r"\b[A-Z][a-z]+(?:[ -][A-Z][a-z]+){1,5}\b|\b[A-Z][A-Z0-9-]{1,14}\b|\b[A-Za-z]+[A-Z][A-Za-z0-9]*\b|\b[A-Z]{1,5}-\d+\b")


def norm(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


class EvidenceGraph:
    def __init__(self, passages):
        self.passages = passages
        self.entities = {}
        self.mentions = []
        self.by_passage = defaultdict(set)
        self.by_entity = defaultdict(set)
        self.alias_evidence = []
        aliases = defaultdict(set)
        local_aliases = defaultdict(set)
        for p in passages:
            for match in ALIAS.finditer(p.text):
                long, short = match.group(1), match.group(2)
                aliases[(p.corpus, norm(short))].add(norm(long))
                local_aliases[(p.document_id, norm(short))].add(norm(long))
                self.alias_evidence.append({"corpus": p.corpus, "alias": short, "canonical": long,
                                            "passage_id": p.id, "start": match.start(),
                                            "end": match.end(), "quote": match.group()})
        for i, p in enumerate(passages):
            spans = {(m.start(), m.end(), m.group()) for m in NAMES.finditer(p.text)}
            for m in ALIAS.finditer(p.text):
                spans.add((m.start(1), m.end(1), m.group(1)))
                spans.add((m.start(2), m.end(2), m.group(2)))
            for start, end, surface in sorted(spans):
                if norm(surface) in STOP or len(surface) < 2:
                    continue
                key = norm(surface)
                targets = aliases.get((p.corpus, key), set())
                ambiguity = False
                if len(targets) == 1:
                    key = next(iter(targets))
                elif len(targets) > 1:
                    local = local_aliases.get((p.document_id, key), set())
                    key = next(iter(local)) if len(local) == 1 else f"{p.document_id}::{key}"
                    ambiguity = len(local) != 1
                entity_id = sha256(f"{p.corpus}\0{key}".encode()).hexdigest()[:20]
                entity = self.entities.setdefault(entity_id, {"id": entity_id, "corpus": p.corpus,
                                                               "canonical": key, "labels": set()})
                entity["labels"].add(surface)
                self.mentions.append({"entity_id": entity_id, "passage_id": p.id,
                                      "start": start, "end": end, "quote": surface,
                                      "ambiguous": ambiguity})
                self.by_passage[i].add(entity_id)
                self.by_entity[entity_id].add(i)

    def expand(self, seeds, limit=30, hops=1):
        """Bounded traversal with hub downweighting; returns scores and proof paths."""
        scores = Counter()
        paths = {}
        frontier = [(i, 1 / (rank + 1)) for rank, (i, _) in enumerate(seeds[:3])]
        visited = set()
        for depth in range(hops):
            next_frontier = Counter()
            for origin, weight in frontier:
                for eid in sorted(self.by_passage.get(origin, ())):
                    members = self.by_entity[eid]
                    if len(members) > max(8, len(self.passages) * .35):
                        continue
                    for target in sorted(members):
                        if target == origin or self.passages[target].document_id == self.passages[origin].document_id:
                            continue
                        score = weight / (1 + math.log(1 + len(members))) / (depth + 1)
                        scores[target] += score
                        candidate = {"from_passage": self.passages[origin].id,
                                     "to_passage": self.passages[target].id,
                                     "entity_id": eid, "relation": "shared_entity_mention",
                                     "hops": depth + 1}
                        if target not in paths:
                            paths[target] = candidate
                        if target not in visited:
                            next_frontier[target] += score
                visited.add(origin)
            frontier = next_frontier.most_common(limit)
        return scores.most_common(limit), paths

    def passage_links(self):
        """Materialize small-demo links for audit. Never use on a huge corpus."""
        links = []
        for eid, members in sorted(self.by_entity.items()):
            members = sorted(members)
            for position, a in enumerate(members):
                for b in members[position + 1:]:
                    if self.passages[a].document_id != self.passages[b].document_id:
                        links.append({"a": self.passages[a].id, "b": self.passages[b].id,
                                      "entity_id": eid, "relation": "shared_entity_mention"})
        return links

    def export(self, include_links=True):
        return {"schema_version": 1, "semantics": "mention graph; not a factual relationship graph",
                "entities": [{**e, "labels": sorted(e["labels"])} for e in self.entities.values()],
                "mentions": self.mentions, "explicit_aliases": self.alias_evidence,
                "passages": [asdict(p) for p in self.passages],
                "links_materialized": include_links,
                "links": self.passage_links() if include_links else []}

    def stories(self, limit=12):
        """Evidence bundles around shared entities, not generated narratives."""
        result = []
        for eid, members in self.by_entity.items():
            docs = {self.passages[i].document_id for i in members}
            if len(docs) < 2:
                continue
            result.append({"entity": self.entities[eid]["canonical"],
                           "corpus": self.entities[eid]["corpus"],
                           "document_count": len(docs),
                           "passage_ids": [self.passages[i].id for i in sorted(members)],
                           "interpretation": "Shared mentions; review evidence before inferring a narrative."})
        return sorted(result, key=lambda x: (-x["document_count"], x["entity"]))[:limit]
