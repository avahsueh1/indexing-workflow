# Review of 25 proposed connections

I inspected the cited passages and supplied statement for 25 deterministically sampled model-accepted connections at the frozen default cap of two passages per document. This is an assistant review of assistant-authored examples, not independent human annotation. It includes development, held-out and public-note cases; it is not a held-out-only accuracy estimate.

**17/25 relationships are supported by their cited text; 8/25 are misleading.** The sample contains 25 of 28 accepted connections across all 50 cases. Exact gold-pair scoring on all 28 counts 19 correct. Sampling and pair-level repetition prevent treating these percentages as population estimates.

The eight misleading links comprise four participant-scope errors, two event-scope errors, one unrelated-topic refutation, and one unsupported refutation. A shared organization is often detected correctly while the inferred relationship is wrong. These examples do not establish eight literal entity-ID merge errors. Four of the errors arise from confusing an executive with employees at the same organization.

The review does not change model thresholds, entity rules, labels or frozen scores. Full cited text, hashes, source metadata, model scores and notes are in [connection_review.json](connection_review.json); the original sample is [fresh/audit_candidates.json](fresh/audit_candidates.json).

| # | Case | Proposed relation | Review | Reason |
|---:|---|---|---|---|
| 1 | fiction-elara-main | conflicting_accounts | misleading | The executive resigned; the other passage describes employees threatening a future resignation. These can both be true. The shared employer does not make the participants identical. |
| 2 | fiction-cobalt-main | corroboration | supported | Both passages describe reduced glucose uptake in yeast after protein C7 at the same laboratory. |
| 3 | fiction-pine-main | joint_refutation | supported | Both explicitly state that telemetry is disabled by default and requires user opt-in for PineOS 1.2. |
| 4 | fiction-kestrel-main | corroboration | supported | Bought and became part through a purchase refer to the same buyer, target and acquisition date. |
| 5 | fiction-birch-main | corroboration | supported | Both explicitly identify Birch Logistics as the buyer and Cedar Freight as the purchased company. |
| 6 | public-q05 | joint_refutation | supported | Both notes date the return to 2023, contradicting the supplied 2022 date. Both derive from NASA and are not independent corroboration. |
| 7 | fiction-mira-main | conflicting_accounts | misleading | The president stepped down; employees merely threatened to resign. The staff account does not contradict the president's departure. |
| 8 | fiction-lumen-main | corroboration | supported | Both give the same telescope, first-image event and date. |
| 9 | fiction-tern-main | joint_refutation | misleading | The opt-in statement refutes default encryption. Adding a calendar view says nothing about backup encryption and cannot supply the second refutation. |
| 10 | public-q08 | joint_refutation | supported | Both notes report 72 completed flights, contradicting only five. The planned five flights in one note are clearly a different quantity. Same publisher. |
| 11 | public-q04 | corroboration | supported | Both NASA-derived notes identify the Bennu sample and the Earth return on September 24, 2023. Same publisher. |
| 12 | fiction-elara-main | corroboration | supported | Stepped down and resigned refer to the same executive, organization and date. |
| 13 | fiction-elara-main | conflicting_accounts | misleading | Noor Patel's actual resignation and employees' future threat concern different actors. The staff account is neutral about the executive's resignation. |
| 14 | fiction-juniper-main | conflicting_accounts | supported | Both explicitly refer to the Juniper Sensor field test, with incompatible 93% and 83% accuracy statements. This is a deliberately authored conflict. |
| 15 | public-q02 | joint_refutation | supported | Both NASA-derived notes report an orbit change, contradicting did not change. The historical 32-minute figure is contextual, not an assertion about later revised measurements. |
| 16 | fiction-mira-main | corroboration | supported | Both passages identify Elena Voss leaving the Mira Foundation presidency on the same date. |
| 17 | fiction-river-main | corroboration | supported | Both report traffic returning to River Bridge on the same date after repairs. |
| 18 | fiction-delta-main | conflicting_accounts | misleading | A cargo delivery and an unrelated server release are different events. A statement that Delta Freight was not involved in the release cannot refute its delivery. |
| 19 | fiction-mira-main | conflicting_accounts | misleading | An executive's resignation and employees not yet resigning are compatible. Organization overlap is insufficient to establish a conflict. |
| 20 | public-q01 | corroboration | supported | Both NASA-derived notes explicitly state DART changed Dimorphos's orbit. Same publisher; agreement does not establish source independence. |
| 21 | fiction-delta-main | corroboration | supported | Both identify Delta Freight delivering the Atlas shipment on the same date. |
| 22 | fiction-northbank-main | conflicting_accounts | supported | Both discuss the same council, restriction and date; one says lifted and the other explicitly says not lifted. This is a deliberately authored conflict. |
| 23 | fiction-ashport-main | corroboration | supported | Both describe completion of the station's accessibility upgrades on the same date. |
| 24 | fiction-kestrel-unknown | joint_refutation | misleading | Buying a company does not rule out selling its patents later. Neither passage mentions patents or a government, so this statement lacks evidence rather than being refuted. |
| 25 | fiction-delta-main | conflicting_accounts | misleading | The delivery and the server release concern different events; the shared names do not make the claims contradictory. |

## Implication for the workflow

Keep model checking opt-in and show both passages. The highest-priority extraction improvement is participant and event-role matching: who did what, to whom, and when. The second is separating lack of evidence from contradiction. Retest either change on a newly collected, independently labeled set; this held-out set has now been observed.

The six public-note documents are short NASA-derived paraphrases. They share a publisher and cannot establish independent corroboration. The fictional field tests and products are diagnostic fixtures, not factual or medical claims. Publication order remains an exploratory display, never proof of event chronology.
