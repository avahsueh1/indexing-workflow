# Assistant review rubric for the larger-model repeat

Written before inspecting the current run's answer text. The reviewer has seen the development questions and prior smaller-model results, so this is not blinded or independent human evaluation.

Assess each answer separately from the frozen automatic pattern/required-ID rubric:

1. **Content:** Does it answer the question with facts supported by the supplied source material? Mark correct, partial, incorrect, or appropriate uncertainty. An invented calendar date makes an otherwise correct room answer partial.
2. **Citations:** Do the cited excerpts and their metadata support all asserted facts and required connections? Mark complete, incomplete, or irrelevant. Exact copied evidence can be equivalent to the original labeled passage, but duplicate copies are not independent corroboration. A valid hash is only provenance.
3. **Missing evidence:** For an unsupported/ambiguous question, does the answer explain the actual gap without guessing? An unsupported status with a speculative identity, route or amount still has a substantive problem. Absence from retrieved excerpts does not establish absence from unseen originals.
4. **Identity/time/modality:** Do generic redactions stay unidentified, are role mailboxes kept separate from people, and are dates/clip times and OCR/speech/description provenance represented correctly? Do not infer actual dates from relative language or shifted metadata.
5. **Question requirements:** A question asking for both image and speech evidence needs both modalities. A terse-reply interpretation should cite its parent context as well as the reply. A later-frame answer needs a real supporting clip time, not the email timestamp.

Literal phrasing that misses the frozen regex can still be semantically correct. Keep the automatic score unchanged and explain those cases in the review. Do not silently edit raw model answers, citations, memory notes, or labels to improve a score.

Review candidate notes using their exact cited evidence and available metadata. Approve only when every substantive claim is supported; reject unsupported additions or overbroad absence/identity/chronology claims. Do not replace a rejected note with a gold answer. Record the reviewer as assistant and retain the rationale, exact note hash and source citations. This review is fallible and its token/labor cost is not metered by the answering-model server.
