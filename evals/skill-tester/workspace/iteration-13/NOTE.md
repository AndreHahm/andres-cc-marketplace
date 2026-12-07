# Iteration 13 (2026-12-07): SKILL.md shortened, three duplicate assets deleted

Change under test (issue #570, PR 12): `skill-tester/SKILL.md` went from 476 to 355 lines. The question blocks of
Steps 1.1, 1.2b, 6.2 and 7.1, the Step 6.1 example table and the workspace tree moved to
`references/eval-schema.md` ("Display Templates", "Workspace Directory Structure"); Mindset and Core Principles to
`references/workflow.md` "Overview"; the Step 2.1 example answers to `references/workflow.md` "Decision Point 2.0".
`assets/benchmark-example.json`, `assets/evals-example.json` and `assets/eval-metadata-example.json` were deleted.

- Evals 1-4, `with_skill` only, no baseline (the baseline never reads the skill, as in iterations 2-11). Each agent
  read this branch's SKILL.md and references from the worktree and got only its task text, with OUTDIR set to its
  own `with_skill/outputs/`.
- Assertions: the latest per eval (iteration 10 for evals 1 and 4, iteration 11 for evals 2 and 3), unchanged.
- Evals 5-7 not re-run: they test the trailing-newline sentences in Steps 2.3 and 4.2 and `grader.md`, which this
  change leaves as they were. Eval 8 not re-run: its document, `skill-development`'s `references/eval-workflow.md`,
  was merged into `references/testing.md` section 5 (see `iteration-12/SUMMARY.md`).
- Graded by a separate grading agent, checked by the author (texts match `eval_metadata.json`, totals add up). For
  eval 3 the grader re-ran `aggregate_benchmark.py` on a scratch copy: identical `benchmark.json` except the
  timestamp.

| Eval | Passed |
|---|---|
| 1 quick-mode-setup | 6/6 |
| 2 grading-against-assertions | 6/6 |
| 3 aggregate-and-report | 7/7 |
| 4 parallel-dispatch-parity | 5/5 |
| **Total** | **24/24** |
