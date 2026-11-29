# Failed model protocol experiment

Run [46220705847](https://github.com/avahsueh1/indexing-workflow/actions/runs/46220705847), source 5564bde53fd16c6bb8debf551c7d23f9f9104209. All 36 attempts returned no valid answer. The model repeatedly emitted an action/status object without answer text; the schema had allowed those answer fields to be omitted. There were 108 model calls, zero cited excerpts and zero saved notes.

These artifacts preserve the failed experiment. VALIDATION.json checks recorded arithmetic and source structure; its passing status is not successful answering. No memory invalidation was exercised because no note was created. Lower token counts here do not demonstrate useful token savings. The revised schema requires each action's payload, and a live preflight precedes the expensive evaluation.
