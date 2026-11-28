# Assistant inspection of 25 returned connection candidates

This is an assistant inspection, **not independent human review**. The human review sheet remains blank. The sample includes repeated queries/document pairs, accepted links and uncertain suggestions; it is not an estimate of overall precision.

Of 9 model-accepted relationships in this sample (all from the legacy checker), 1 is supported by the cited evidence and 8 are misleading. Seven of the 25 displayed pairs can support the supplied statement, sometimes with explicitly noted article context. The event checker accepts none of these public-corpus relationships. This exposes useful links lost as well as false links suppressed.

The main mistakes are treating unrelated passages as refutations and confusing different systems that share BERT terminology. These are scope errors, not demonstrated literal entity-ID merge errors. Primary-source agreement does not establish publisher independence.

| Review card | Case | Evidence relationship | Reason |
|---|---|---|---|
| C-42a102942b | starliner-5 | uncertain | Neither passage discusses a patent sale. Launch, return and astronaut activities do not refute the supplied sale claim. |
| C-6ffbfbcac6 | retrieval-1 | uncertain | The FiD passage explicitly says DPR uses two BERT networks; the BERT/GPT training passage says nothing about DPR. Joint refutation is wrong. |
| C-3f834c01ad | sqlite-1 | uncertain | The isolation passage supports concurrent readers and writers; RETURNING row ordering does not address that claim. |
| C-5faa23f574 | artemis-2 | corroboration | Both passages describe the SLS launch from Pad 39B as part of Artemis I. Launch and return reports share NASA as publisher. |
| C-d514d73eac | retrieval-1 | uncertain | The FiD passage supports two BERT networks in DPR; SBERT throughput comparisons neither support nor refute DPR's architecture. |
| C-6465395a16 | sqlite-5 | uncertain | WAL storage mechanics and RETURNING ordering provide no evidence about selling a patent to a government. |
| C-7702c42a6e | artemis-1 | corroboration | Both passages explicitly describe Orion's Pacific Ocean splashdown in Artemis I. Same publisher; no independence established. |
| C-c68926e432 | sentence-embeddings-6 | uncertain | SBERT and SimCSE architecture details provide no evidence about BERT authors selling a patent. |
| C-e0d42250a8 | sqlite-6 | uncertain | Transaction visibility and WAL checkpoint sizes do not establish or contradict a monetary RETURNING query price. |
| C-7c1e384f7a | artemis-2 | corroboration | The selected launch sentence and the return report describe SLS departing Pad 39B. Identifying the first as Artemis I also uses its source article context. |
| C-a9d477c9a7 | retrieval-3 | uncertain | BERT attention and SBERT throughput do not address ColBERTv2 residual compression. |
| C-49e3ef3e25 | sqlite-4 | uncertain | Concurrent reading/writing does not imply multiple simultaneous writers; the other passage describes file-format compatibility. |
| C-79cbce700b | artemis-2 | corroboration | Both reports explicitly identify the Artemis I SLS liftoff from Pad 39B. |
| C-69d07b90a5 | retrieval-4 | uncertain | DPR's encoder paragraph refutes the no-BERT claim. A ColBERTv2 evaluation-tools paragraph and DPR URL do not provide a second refutation. |
| C-ef753dd3df | sqlite-1 | corroboration | Both SQLite passages explicitly permit concurrent readers and writers in WAL mode. This supports the supplied claim. |
| C-f158607af6 | starliner-1 | corroboration | The return article names both astronauts launching aboard Starliner; the launch article describes the same astronauts' liftoff. |
| C-a9e880e9b4 | sentence-embeddings-1 | uncertain | The SBERT passage supports siamese networks. DPR's two BERT encoders describe a different system and do not contradict SBERT. |
| C-cf1e4b1da7 | sqlite-5 | uncertain | Both passages discuss WAL mechanics or compatibility, without evidence about patent sales. |
| C-d2c85ddd0c | starliner-5 | uncertain | The return decision and crewed launch do not establish that a patent sale did or did not happen. |
| C-cda75d0621 | sentence-embeddings-1 | uncertain | DPR encoder design and BERT attention describe different systems from SBERT; neither establishes the SBERT siamese-network claim. |
| C-630d1fb4bd | python-2 | uncertain | The free-threading passage directly supports optional GIL operation. The generic threading passage discusses the ordinary GIL and does not establish the same free-threaded-build claim. |
| C-6ae330c0a9 | artemis-2 | corroboration | The launch sentence and later mission review identify the same Pad 39B departure; the launch sentence's Artemis I identity relies on article context. |
| C-2ae242f096 | retrieval-1 | uncertain | SBERT throughput and BERT/GPT pretraining do not specify DPR's encoders. Neither is a refutation of DPR using two BERT encoders. |
| C-589e825ffe | sqlite-4 | uncertain | WAL file compatibility and RETURNING output ordering do not address whether multiple writers can run simultaneously. |
| C-46143b0aeb | starliner-5 | uncertain | The launch and return summaries give no evidence about a Boeing patent sale by Wilmore. Missing evidence is not refutation. |

Exact quoted passages, original predictions and judgments are in [ASSISTANT_REVIEW.json](ASSISTANT_REVIEW.json). Reviewers should use the [blind packet](evaluation/review/CONNECTIONS.md) before reading these judgments.
