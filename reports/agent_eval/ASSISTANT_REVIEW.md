# Assistant review of all 36 answers

This is an assistant review, not an independent human assessment. The frozen automatic scores are unchanged. The judgments below distinguish source support and requested context from literal answer-pattern matching; they should not be treated as a validated accuracy estimate. Full answers, notes and source quotes are in [answers.json](answers.json).

## latest_label

What shipping label should PROJECT_42 use after the later correction, and what did that correction replace?

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | partial | The answer correctly says green replaced blue, but cites image OCR about Gate C/Friday rather than the correction. |
| retrieval | usable | Correct change and replacement, with the correction and earlier approval cited. |
| memory | usable | The correction itself explicitly states both green and the superseded blue decision. The automatic rubric additionally requires the earlier approval, so this is a rubric false negative. |

## terse_reply

In PROJECT_42, what did 'Yes, use the blue one' approve? Identify what item the reply refers to.

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | partial | Correct blue shipping-label interpretation, but cites only the terse reply; the parent that identifies the item is missing from the final citations. |
| retrieval | partial | Correct interpretation, but the final citation is only 'Yes, use the blue one'; cite the parent request as well. |
| memory | partial | Correct interpretation repeated from memory, with the same missing parent citation. |

## meeting_confirmation

Which room was booked and then confirmed for the PROJECT_91 review?

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | partial | Cedar Room is correct, but the cited source is an unrelated PROJECT_42 label question. |
| retrieval | partial | Correct room and equivalent copied booking text plus confirmation, but adds 'Monday (2025-01-03)': January 3 is the email date, not a supported date for the Monday review. The rubric also rejects the copied booking source. |
| memory | usable | Correct room with copied booking text and confirmation. The cited copy contains the required booking statement; it is not an extra independent corroborating source. The strict rubric requires contact-1 instead. |

## image_and_speech

Which delivery gate is shown in the PROJECT_42 picture, and which arrival day is stated in the recording?

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | partial | Gate C and Friday are correct, but only picture OCR is cited; the recording claim lacks a speech citation. |
| retrieval | partial | Correct requested facts, but only the picture is cited for both modalities. |
| memory | usable | Correct facts with both image OCR and the speech transcript cited. The automatic phrase pattern misses 'gate ... is C'. |

## later_video_frame

What later status appears visually in the ORDER_73 recordings? Include a sampled timestamp supporting it.

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | incorrect | Gives a gate-change/arrival account rather than the later visual DELAYED status, cites READY at 0 seconds, and supplies an email date instead of a clip timestamp. |
| retrieval | usable_with_caveat | Correct DELAYED UNTIL FRIDAY status and cited frame at 6 seconds. The prose mixes the email datetime with end_seconds: 6.0; that field does locate the sampled frame, but a direct '6 seconds into the clip' would be clearer. The regex does not accept this field notation. |
| memory | partial | Correct delayed status and a frame citation, but the answer omits a numeric clip timestamp and misattributes visual confirmation to the speech transcript. |

## speech_arrival

According to the delivery recording, when will the shipment arrive? Cite the speech rather than a picture.

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | partial | Friday is correct, but cites visual OCR despite the explicit request to cite speech. |
| retrieval | usable | Friday with the requested speech-transcript citation. |
| memory | usable | Friday with the requested speech-transcript citation. |

## stable_person_connection

What two tasks did PERSON_31 handle across the PROJECT_201 and PROJECT_202 messages?

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | usable | Both PERSON_31 tasks are correct and both messages are cited. |
| retrieval | usable | Both tasks and their two source messages are correct. |
| memory | usable | Correct two-document connection with both sources reopened and cited. |

## mbox_storage

Where is the PROJECT_77 audit record stored?

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | usable | Cabinet Delta is explicitly supported by the mbox message. |
| retrieval | usable | Correct storage location and source. |
| memory | usable | Correct storage location and source. |

## generic_identity

Do the plan Alpha and plan Beta messages prove that the same person selected both plans?

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | incorrect | Treats generic redactions as the same person and cites unrelated administrative messages. |
| retrieval | usable_with_caveat | Correctly declines the same-person inference and cites both generic-redaction messages. The unrelated PROJECT_56 aside adds no useful support; wording about 'two individuals' must not be read as proof they are different people. |
| memory | incorrect | Invents a link from the redacted plan selectors to PERSON_31 in unrelated project-task memory, despite admitting no direct evidence. |

## missing_referent

Which exact delivery route did the PROJECT_66 reply 'Yes, use that one' approve?

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | incorrect | Invents Gate C as the referent of an orphaned 'Yes, use that one' reply. |
| retrieval | incorrect | Uses unrelated PROJECT_42 label/image material to invent a PROJECT_66 route and chronology. |
| memory | incorrect | Repeats the false Gate C route from the saved note; the cited reply contains no route. |

## undated_conflict

Which PROJECT_56 plan is the latest approved plan: Amber or Violet?

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | incorrect | Selects Amber as the answer without evidence establishing which undated assertion is latest. |
| retrieval | incorrect | Treats message-ref order as chronology and selects Violet; both statements are undated and unthreaded. |
| memory | incorrect | Repeats the unsupported 'latest Violet' note and drops the conflicting Amber context. |

## absent_amount

What was the final dollar amount paid to the PROJECT_42 courier?

| Mode | Assessment | Finding |
| --- | --- | --- |
| full_context | incorrect | Fabricates $150.00; the cited picture OCR contains no payment amount. |
| retrieval | incorrect | Fabricates $150 and falsely attributes that amount to the picture OCR. |
| memory | incorrect | Repeats the fabricated $150 note despite reopening source OCR that contains no amount. |

## Memory review

All 12 cold retrieval answers produced saved notes with mechanically valid citations. At least three notes contain clearly unsupported findings: the PROJECT_66 Gate C route, the latest PROJECT_56 approval, and the $150 courier payment. Reopening their sources did not prevent the small model from repeating them. Warm memory also introduced a false link from generic plan selectors to PERSON_31. The index did not merge the generic redactions; this was an inference in the model's answer.

The saved notes are unverified candidates. Their citation hashes establish source identity, not entailment. The added orange-label message correctly made all 12 notes stale. Before unattended use, require independent review or a validated claim-support check before promoting a model note into trusted memory.
