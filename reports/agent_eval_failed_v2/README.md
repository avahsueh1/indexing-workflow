# Full-context CPU timeout

Run [46225304986](https://github.com/avahsueh1/indexing-workflow/actions/runs/46225304986), source 2442107b77cb2f52301b0b4d35014d3ee132a0f0. The revised schema passed the live protocol check: the model generated a complete, cited answer to a separate tiny example. Its actual response and usage are in preflight.json.

The first full-context benchmark request exceeded the 300-second client timeout on the four-thread CPU configuration. No benchmark attempt completed, and the interrupted request's token usage is unknown. The later protocol restores two CPU threads and permits 600 seconds per evaluation request. This failure is retained; it is not counted as an answer-quality or memory-savings measurement.
