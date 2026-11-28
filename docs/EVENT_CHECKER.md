# Event-aware connection checking

The optional event checker adds participant, action, target, date, version, negation, and conditional-context checks before accepting sentence-level NLI results. It is a conservative English dependency-parser prototype, not general semantic-role labeling or automatic entity resolution. Read [the measured results](../reports/events/RESULTS.md) before choosing it.

## Run the demo

Use Python 3.11 for the pinned optional dependencies. From the repository root:

~~~sh
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e '.[events]' 'https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl'
python -m indexing_workflow.connection_demo index path/to/documents --output artifacts/my-index
python -m indexing_workflow.connection_demo serve artifacts/my-index --checker events --verifier nli
~~~

Open the printed local address. Enter search terms and one specific statement to check. Results show exact source sentences, broader retrieved passages, extracted event candidates, and uncertain links. Model scores are not calibrated probabilities of truth.

To save a result:

~~~sh
python -m indexing_workflow.connection_demo query artifacts/my-index "Your search terms" --claim "One specific statement." --checker events --verifier nli --json artifacts/result.json --html artifacts/result.html
~~~

Choices:

- **legacy**: original passage-level checker; still the default for compatibility.
- **sentence**: NLI on up to eight dependency-event-bearing sentences per passage, without participant guards.
- **events**: the same sentence budget plus participant/action/context guards and explicit-opposition requirements for refutation.
- **--verifier none**: search and display candidate structure without supported/refuted judgments.

Retrieval is unchanged across checker choices. Default BM25 returns ten passages, with at most two per document. Hybrid retrieval remains available for an index built with --hybrid.

## Meaning of a relationship

Agreement and joint refutation require two assessed passages about the supplied statement. Opposing assessments produce a conflict candidate. For event checking, a contradiction score alone is insufficient: a matched event also needs explicit negation, an opposing action, or a narrowly matched numeric difference. Different event-date mentions can downgrade a conflict to an unverified possible development. A timeline or shared organization never proves that the same event occurred.

Without a supplied statement, the event checker shows uncertain connections and possible developments only. It does not invent a claim, infer causality, establish independent sources, or generate an answer.

Source offsets are Unicode character positions in the saved extracted document. Sentence citations have absolute document offsets. Event-role and verb offsets are relative to the retrieved context; context_start/context_end are retained when a citation narrows to a sentence. Missing participants and unresolved pronouns cause abstentions. A date mentioned in a sentence may describe a different event; date extraction remains a candidate.

## Reproduce the comparison

The public collection contains 18 complete extracted documents: six NASA articles, six ACL papers (all PDF pages), and six Python/SQLite documentation pages. Text snapshots, extraction hashes, source URLs and license notices are in data/events. They share one searchable collection. Gold labels, reference passages, domains and group splits are outside the index.

~~~sh
python -m benchmarks.evaluate_events
python -m benchmarks.validate_events
python -m benchmarks.summarize_events
~~~

This reuses the saved corpus and fixed protocol; it downloads the pinned public NLI/parser weights if needed. It also reruns the 50 older cases as observed regression cases. The benchmark creates saved document-only indexes under artifacts/events-index.

The 36 new labels are assistant-provisional, split into 18 development and 18 held-out cases by document group. Shared research background is possible; model pretraining contamination is unknown. No genuine conflicting-accounts example is included in the fresh set. Genuine conflict behavior is checked only by authored regressions. Reference evidence is non-exhaustive, so an unmatched document pair is not automatically a false relationship.

## Complete independent review

Open [the connection review packet](../reports/events/evaluation/review/CONNECTIONS.md) and the downloaded questions.html. The packet has 36 statement reviews, 25 sampled returned connection candidates, and up to five missed reference pairs. Checker identities and proposed labels are withheld from the review pages; keep mapping_for_analysis.json and provisional labels closed until judgments are recorded.

Fill judgments.csv with reviewer, decision, reason, supporting_document_ids (semicolon-separated if useful), and confidence (low, medium, high). Blank rows remain pending; they are never counted as incorrect judgments. Allowed question decisions are supported, refuted, conflicting, insufficient_evidence, uncertain. Connection decisions are corroboration, joint_refutation, conflicting_accounts, possible_development, unrelated, uncertain.

~~~sh
python -m benchmarks.event_review reports/events/evaluation/review/judgments.csv --mapping reports/events/evaluation/review/mapping_for_analysis.json --output artifacts/independent-review.json
~~~

The importer checks completeness, IDs, allowed decisions and required fields. It cannot authenticate a reviewer or certify independence. A second reviewer and adjudication of disagreements would strengthen the evaluation. The current review is explicitly pending; assistant-authored labels and previous assistant audits are not independent human validation.

## Limitations

This checks English syntactic participants with a small spaCy model. Passive normalization and a small generic action dictionary help some paraphrases; causative alternations, pronouns, long sentences, PDF artifacts, and scientific terminology can still defeat it. Negation and conditions are approximate. Numeric scope and event identity are not fully resolved. Missing evidence in ten retrieved passages does not prove the entire corpus lacks evidence.

Use the measured precision/recall tradeoff to decide whether an abstention is worthwhile. The project remains a research prototype, and a larger independently labeled corpus is needed before generalization claims.
