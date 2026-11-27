# Test collection and labels

The committed collection has **25 documents / 50 short passages**:

| Corpus | Documents | Provenance |
|---|---:|---|
| `news` | 5 | Brief original notes derived from NASA primary sources about DART and Artemis I |
| `research` | 5 | Brief original notes derived from the RAG, DPR, GraphRAG, LightRAG, and Sentence-BERT papers |
| `technical` | 5 | Brief original notes derived from SQLite and Dart documentation |
| `synthetic` | 10 | Fictional fixtures for aliases, collisions, similar identifiers, multi-document evidence, missing attributes, and contradictions |

These are **source-derived notes, not copies of the full articles, papers, or documentation**. They intentionally make a small offline experiment easy to inspect and reproduce. The underlying URLs are in each record and `sources.json`. Public-source notes and synthetic fixtures have different `source_type` values. Synthetic events must never be presented as real events. There are no private documents or credentials in this dataset.

The public-source notes were checked against the linked primary sources on November 27, 2026. Dates inside them describe the historical reports, not necessarily the current state of the source webpage. Source text and images retain their owners' terms. This repository contains original brief paraphrases and fictional fixtures.

## Document format

Each UTF-8 JSONL row requires `id`, `corpus`, `title`, and `text`. Optional runtime metadata: `source_url`, `source_type`, and `published`. `rights` and `retrieved` are additional collection documentation. Paragraphs are separated by blank lines. Passage IDs are deterministic document IDs plus zero-based passage ordinal, for example `nasa_initial:p000`.

Offsets refer to the exact committed note text. They are not page offsets in the original website. The source URL points to the primary source used to write the note. A production adapter must preserve offsets or page coordinates in its own normalized source snapshot.

## Questions

`questions.jsonl` has 25 manually authored development questions: five each for exact lookup, paraphrases, multiple-document connections, collection themes, and unanswerable questions. Twenty are answerable and five are unsupported. Gold labels are fixed in the committed file and are never read by the indexing or search implementation.

- `relevant_passages`: binary passage relevance judgments.
- `required_evidence_groups`: each group is one required fact; any passage within a group can support that fact. Retrieving all groups is a stronger measure of evidence coverage than finding one relevant passage.
- `reference_answer`: a short inspection aid, not model input and not scored as generated text.
- `forbidden_passages`: a small set of explicitly identified distractors, not an exhaustive set of irrelevant passages.
- `split`: all rows are development data. They must not be described as a held-out test.

The system returns evidence candidates, not generated answers. Unsupported questions therefore evaluate a weak evidence gate, not truthful answer generation. A plausible related passage does not answer a missing attribute question.

## Graph audit

`link_audit.json` contains 13 independent entity-pair judgments. The expected label concerns shared referents, not shared spelling and not causation. A true pair can disagree about a fact. A false pair can have the same acronym or a generic component name. The literal mention graph is expected to miss implicit references and can merge homonyms.

Audited precision/recall applies only to these selected pairs. It is not a statistically representative estimate over all graph edges. Add a blind random audit before making a production-quality claim.

## Extending the experiment

1. Add original full documents through the folder adapter or normalized JSONL, keeping source IDs and exact text.
2. Freeze a corpus version, then have a separate reviewer author held-out questions and evidence labels.
3. Include long documents, OCR errors, multilingual text, repeated names, revised claims, and documents without answers.
4. Report each domain and synthetic fixtures separately. Broad performance claims require substantially more data.
