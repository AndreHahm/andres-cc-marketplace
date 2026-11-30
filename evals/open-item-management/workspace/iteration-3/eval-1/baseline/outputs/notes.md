# Working notes: eval-1 baseline (CSV-export retrospective revalidation)

- Searched Grep for "csv[- _]export" across the worktree: 43 hits, all in eval fixtures or prior iteration outputs. No retrospective report.
- Glob `**/*retrospective*`: one hit, `issues/2026-08-20-full-retrospective-push-before-review-gate.md`, unrelated to CSV export. Not used.
- `evals/open-item-management/evals.json` eval 1 expects classification into resolved / retained knowledge / decision needed / actionable work, with no blanket "actionable" default. Used as the acceptance criterion for the template above.
- `git log --all --grep=csv -i`: no matches. `--grep=retro -i`: analysis-kit retrospective fixes only.
- `evals/status-and-learning/workspace/iteration-3/eval-2/baseline/outputs/csv-export-learnings-draft.md`: empty template, explicitly states no record of the feature exists in repo, git or tracker.
- Notion and Linear denied by environment. No writes attempted.
- No timing.json written, per instructions. No files written outside this outputs directory.
