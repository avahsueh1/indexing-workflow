# Connection evaluation set

66 documents and 50 query/explicit-claim cases: 40 authored fictional cases across 20 story groups, plus 10 checks over six NASA-derived notes. Development and held-out splits contain disjoint fictional story groups (20 queries each). All source documents remain searchable; all gold labels stay here, outside the indexed document file.

This is an assistant-authored diagnostic, not independent human annotation or a standardized benchmark. Held-out means model scores were not inspected before freezing implementation/settings; the author saw the cases. NASA notes are short paraphrases verified against their linked primary pages on November 28, 2026; they are not full articles. Multiple NASA pages are not independent reporting. Historical measurements reflect the dated articles, not necessarily later refined estimates.

The original public-corpus retrieval benchmarks are evaluated separately for document diversity. Claims in this set are explicit user inputs, not secretly supplied gold answers. The model does not generate a claim from an arbitrary question. Insufficient-evidence cases require declining the specific claim, rather than predicting its real-world truth. Contradictory source accounts receive 'conflicting', and directly refuted claims receive 'refuted'.

Each fictional primary article repeats its account in fourteen short paragraphs to stress duplicate-result crowding. This artificial duplication must not be interpreted as a natural-document frequency estimate. Decisive source documents and expected relation types were labeled before model execution. Main and unknown cases within a story are dependent.

Documents: [documents.jsonl](../../data/connections/documents.jsonl). User inputs and labels: [questions.jsonl](questions.jsonl). Frozen settings: [connection_run.json](../connection_run.json).

NASA primary sources:
- https://www.nasa.gov/news-release/nasa-confirms-dart-mission-impact-changed-asteroids-motion-in-space/
- https://www.nasa.gov/solar-system/nasa-dart-imagery-shows-changed-orbit-of-target-asteroid/
- https://www.nasa.gov/news-release/nasas-first-asteroid-sample-has-landed-now-secure-in-clean-room/
- https://science.nasa.gov/blogs/osiris-rex/2024/02/15/nasa-announces-osiris-rex-bulk-sample-mass/
- https://www.nasa.gov/news-release/after-three-years-on-mars-nasas-ingenuity-helicopter-mission-ends/
- https://science.nasa.gov/resource/ingenuity-mars-helicopter-by-the-numbers/
