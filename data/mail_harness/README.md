# Controlled email/media fixtures

These are generated integration fixtures, not real correspondence or an independent benchmark.

Each of named/, pseudonym/ and generic/ contains the same 65-message scenario with different participant labels: names, stable PERSON_N IDs, or generic [REDACTED]. Subjects, project IDs and reply headers remain available in all three versions. The pseudonym directory also contains one later-added message used to test reuse of an existing image, so its saved final state has 66 messages.

The collection includes JSON exports, MIME .eml files, an mbox file, quoted copies, a changed decision, isolated generic redactions, duplicated image attachments, a narrated eight-second video and a silent video with a later visual change. Fifty administrative distractors and an instruction-injection example are fictional. Images are generated with Pillow; speech is generated with espeak-ng. The delayed-audio video is a separate timestamp test, not an indexed attachment.

Gold questions live in benchmarks/mail_harness/questions.json, outside all imported mail directories. Results are in reports/mail_harness/. The corpus and gold are authored together and test mechanics; passing them does not establish real-mail retrieval or answer accuracy.

Generate and evaluate again from the repository root with:

~~~sh
python -m benchmarks.mail_harness_experiment --captions
python -m benchmarks.validate_mail_harness
python -m benchmarks.smoke_mail_mcp
~~~

See docs/MAIL_HARNESS.md for dependencies and the ordinary ingestion/agent commands. This experiment deliberately regenerates its fixture files and writes a fresh ignored evaluation store under artifacts/.
