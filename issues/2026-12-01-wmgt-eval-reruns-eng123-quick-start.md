## Summary
Five workmanagement-kit skills were last evaluated against the old `ENG-123` Quick Start text; the current `<issue-id>` text has never been re-run.

Follow-up split out of #252.

## Environment
- **Product/Service**: `workmanagement-kit`: `development-to-pr`, `linear-github-linking`, `linear-github-reconciliation`, `merge-to-completion`, `work-to-development` (21 evals)
- **Region/Version**: branch `test/workmanagement-kit-full-pipeline` at `b0a956f9c`, checked 2026-12-01

## Reproduction Steps
1. Open each skill's latest eval iteration under `evals/<skill>/workspace/`.
2. Compare the Quick Start text the run used with the skill's current Quick Start.

## Expected Behavior
The latest recorded run of each skill tested its current Quick Start text, or the run record says it did not.

## Actual Behavior
The latest runs (for example `linear-github-linking` iterations 3-4, `merge-to-completion` iterations 4-5) used the earlier `ENG-123` wording. The current text was never re-run, and the run records do not say so.

## Impact
**Low** - evidence currency only; no runtime defect is known.

## Additional Context
Related Minors from the same grade (plugin-grader report of 2026-12-01):
- Placeholder eval-set descriptions: `linear-github-reconciliation`, `pr-to-linear`.
- No recorded dated `smoke_test` run: `linear-github-linking`, `linear-github-reconciliation`, `merge-to-completion`, `repository-gates`, `work-to-development`, `work-linking`, `pr-to-linear`.
