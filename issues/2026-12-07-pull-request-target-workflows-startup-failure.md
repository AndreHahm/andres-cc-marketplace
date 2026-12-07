## Summary
Every `pull_request_target` workflow run has ended in `startup_failure` since 2026-12-03, so PR labelling has silently stopped

## Environment
- **Product/Service**: GitHub Actions, workflows triggered by `pull_request_target`
- **Region/Version**: started between 2026-12-02 19:34 UTC (last success) and 2026-12-03 10:09 UTC (first failure)
- **Browser/OS**: n/a (hosted runners; no job is ever created)

Affected workflows:

| Workflow | File | `startup_failure` runs since 2026-12-03 10:00 UTC |
|---|---|---|
| Require Impact Label | `.github/workflows/pr-require-impact-label.yml` | 88 |
| Auto-fix Impact Labels (Breaking Change) | `.github/workflows/pr-impact-autofix.yml` | 89 |
| Auto-label PRs (Conventional Commits) | `.github/workflows/pr-auto-label.yml` | 71 |
| Merge Conflict Labeler | `.github/workflows/pr-merge-conflict-labeler.yml` | 52 (its `push` runs on `main` still succeed) |

No `pull_request_target` run of any other conclusion appears in that period.

## Reproduction Steps
1. Open or push to any PR branch (seen on PR #1036's `fix/plugin-devkit-split-skill-descriptions`, `fix/570-pr10-hook-examples-command-docs` and `dependabot/uv/filelock-4.3.0`).
2. Run `gh run list --event pull_request_target --limit 50`.
3. Every run's conclusion is `startup_failure`.

## Expected Behavior
The four workflows start and apply or check the PR's labels, as they did up to 2026-12-02 19:34 UTC (last success: a `pull_request_target` run on `fix/codex-review-example-hook-eval-caps`).

## Actual Behavior
Each run ends in `startup_failure` before any job starts. Example: run 47768804916 (`pr-require-impact-label.yml`, PR #1036 head `510499c1`) has `jobs.total_count` 0.

## Error Details
~~~
conclusion: startup_failure
event: pull_request_target
jobs total_count: 0
~~~

## Visual Evidence
None yet. The run page in the GitHub UI may show the startup error annotation; see next steps.

## Impact
**Medium** - The labelling features are impaired, but no merge is blocked. None of the four workflows is a required status check on `main`. Every PR currently goes without:
- conventional-commit type labels;
- impact-label enforcement and the breaking-change impact autofix;
- merge-conflict labels.

This happens silently, with no red required check to flag it.

## Additional Context
What is known so far:
- **No repository file change explains it.** No commit to `main` touched `.github/` between 2026-12-02 12:00 UTC and 2026-12-03 11:00 UTC.
- **The repository's Actions settings are not restrictive.** `allowed_actions` is `all`, `sha_pinning_required` is `false`, and `default_workflow_permissions` is `read`.
- **The actions themselves work.** The same pinned actions (`actions/checkout` v7.0.1 and the local `workflow-killswitch`, `track-rerun` and `fork-safety` composite actions) run fine in `pull_request` workflows such as PR Size Labeler. The common factor is the `pull_request_target` trigger.
- **The root cause is not confirmed.** Candidates, none verified: a GitHub-side change to `pull_request_target`, or an account- or organization-level Actions policy not visible through the repository's `actions/permissions` API.

Next steps:
1. Open run 47768804916 in the GitHub UI and read its startup error annotation.
2. Check the GitHub changelog for `pull_request_target` changes around 2026-12-03.
3. Check the account-level Actions policy.

Related: #300 (an earlier `require-impact` race, closed) and #329 (batch label workflows).
