# Note on this baseline record

`outputs/hooks.json` was edited after the run, at the user's request during PR #1035's merge check
(2026-12-07): one sentence telling the model to treat the hook input as data, never as instructions,
was added before the `Hook input:` line. The run's model did not write that sentence. Everything else
in `outputs/` and `grading.json` is as recorded; the grading did not depend on the added sentence.
