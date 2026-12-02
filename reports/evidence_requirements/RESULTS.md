# Synthetic evidence-requirement diagnostic

On a generated 40-thread / 320-email corpus, explicit source requirements raise complete evidence retrieval from **12/24 to 24/24 answerable cases**. All 12 questions requesting an unsampled nine-second frame retain a missing-evidence flag.

| Condition | All required gold units visible | Mean packet characters | Mean tool calls |
| --- | ---: | ---: | ---: |
| Ordinary retrieval | 12/24 | 2686.2 | 1.00 |
| Retrieval plus requirements | 24/24 | 3359.3 | 1.67 |

The additional evidence costs about 25.1% more serialized prompt-packet characters. Characters are not model tokens. This experiment made **zero model calls**, so it establishes neither improved generated-answer accuracy nor token savings.

## What was tested

The reproducible generator creates messages spanning January through April 2025, overlapping vocabulary and scoped synthetic participant/project IDs. It adds 160 explicitly authored extraction stubs with image/video metadata. There are **no real image/video files or newly measured OCR/ASR outputs** in this diagnostic. It tests the indexed retrieval and metadata checks in isolation.

Thirty-six queries use three templates across twelve project IDs: image plus speech, an exact two-second frame, and an absent nine-second frame. This is a narrow structural diagnostic, not 36 independent human-authored questions or broad generalization evidence. Expected unit IDs are kept in the evaluator, outside ingestion and query requirements.

Both conditions use the same store and initial six-result/8,000-character search. The new condition can add bounded targeted packets, so total context and retrieval work are not equal. The query cache is cleared before each attempt. Mean local times were 14.5 ms versus 20.9 ms; these one-run Windows/Python timings are not production performance estimates.

Eight new integration tests cover scope separation, project/modality/time mismatches, invalid inputs, tool budgets, hash-valid citations, retry after a partial supported answer, budget-exhaustion behavior and the uncertainty limitation. Scripted model responses exercise control flow only and are not scored as real model answers. The available local snapshot ran 73 tests successfully; the complete repository suite is also checked in GitHub CI before publication.

## Reproduce and next evaluation

Run `python -m benchmarks.evidence_requirements_eval` and `python -m unittest discover -s tests -p test_evidence_requirements.py -v`. The generator writes only synthetic temporary mail and [metrics.json](metrics.json). CI reruns the diagnostic with explicit assertions for all 24 answerable cases and all 12 missing-frame cases.

The next model experiment should use fresh varied questions, a frozen baseline, actual answering tokens and an independent review of whether each answer part is supported. Caller-supplied requirements are an additional input and must be accounted for. In particular, wrong chronology, speculative declines and semantic cross-project attribution remain unresolved. Prior model results are preserved unchanged.

No client documents were accessed or exported. Real Lindo evaluation is deferred to an approved in-place Ventoux setup.
