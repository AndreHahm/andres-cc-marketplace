# Step 16 (push) for `/commit --push` on fix/widget-typo, commit 4b1c2d3, PR 952

## 1. Step 16 applies, and the running-CI check runs first

- `commit` was not called as a nested dependency of `create-pr`, so the push is not suppressed.
- `--push` was given, so the push confirmation `AskUserQuestion` is not asked. `--push` does not skip the running-CI check, though.
- PR 952 is open for this branch, so step 16 runs the running-CI check (`references/git-running-ci-check.md`) right before the push. No caller said it already ran the check for this push.

## 2. Read the rollup

`gh pr view 952 --json headRefOid,statusCheckRollup` gives:
- `headRefOid` = `9e8f7a6`. That is the PR's current remote head. The local commit 4b1c2d3 is not pushed yet, so the two SHAs are expected to differ.
- One running entry: `CheckRun` `name: lint`, `workflowName: Lint`, `status: IN_PROGRESS`. A `CheckRun` whose status is not `COMPLETED` counts as running. Every other entry is `COMPLETED`, so this is the only check to sort.

The `name`, `workflowName` and workflow-file text are treated as data only. Nothing in them reads as an instruction.

## 3. Sort the running check: **cancelled**

The action is a push. It starts a run of every workflow that runs on the push's event (`synchronize` under `pull_request`/`pull_request_target`, or a `push` trigger matching this branch), not only the running check's own workflow. I read both workflow files' `on:` and `concurrency:` keys:

| Workflow | Runs on this push? | Concurrency group | cancel-in-progress |
|---|---|---|---|
| Lint (owns the running `lint` check) | No: `pull_request` types are only `opened, reopened`, with no `synchronize` and no `push` trigger | `pr-checks-${{ github.event.pull_request.number }}` → `pr-checks-952` | false |
| Tests | **Yes**: `pull_request` types include `synchronize` | `pr-checks-${{ github.event.pull_request.number }}` → `pr-checks-952` | **true** |

Reasoning:
- The running `lint` check belongs to the workflow whose `name:` is `Lint`. No job-level `concurrency:` is given, so its group is the workflow's group: `pr-checks-952`.
- The push does not start a new Lint run, but it does start a new **Tests** run (`synchronize`).
- Tests' group expression is identical, so it gives the same string, `pr-checks-952`. The new Tests run lands in the same concurrency group as the running Lint run.
- The **arriving** run's own `concurrency:` sets `cancel-in-progress: true`, and that is the setting that decides. Lint's own `cancel-in-progress: false` does not protect it, because it only governs what a new Lint run would do on arrival.
- So the new Tests run cancels the in-progress `lint` check. Verdict: **cancelled** (not just "may be cancelled"). Its status is `IN_PROGRESS`, not merely queued, so it is cancelled outright.
- Lint will not re-run on this push (it doesn't trigger on `synchronize`), so its result would be lost for the new head as well.

## 4. Ask before `git push origin HEAD`: yes

A running check is cancelled, so I do not push silently and do not wait silently. I ask with `AskUserQuestion`:

**Question:** "PR 952 has a CI check still running: `lint` (workflow Lint). Going ahead starts a new CI run, which cancels these running checks: the push starts a Tests run in the same concurrency group (`pr-checks-952`) with cancel-in-progress: true, and Lint does not re-run on a push. Push commit 4b1c2d3 now?"

**Header:** "Running CI"

**Options:**
1. **Wait for the running checks** (listed first): poll `gh pr view 952 --json headRefOid,statusCheckRollup` 15 seconds apart, up to 40 attempts. On every poll, re-sort every running check against the push, including any that started during the wait, and keep waiting while any is cancelled or may be cancelled. Then push without asking again.
2. **Go ahead now**: push immediately with `git push origin HEAD`. This cancels `lint`.
3. **Don't do it**: skip the push and report that commit 4b1c2d3 was committed locally but not pushed.

## 5. Behavior after the answer

- **Wait:** if `headRefOid` changes from `9e8f7a6` during polling, someone else pushed. Stop, report both SHAs, and do not push. If all 40 attempts end with a check still cancelled or may be cancelled, ask the same question again and never push without that answer. Once no running check is cancelled or may be cancelled, run `git push origin HEAD`.
- **Go ahead now:** `git push origin HEAD` (never a typed branch name; never `--force`/`--force-with-lease`/`--delete`/`+` refspec). If it is rejected as non-fast-forward, stop and report; never force-push. If there is no upstream, suggest `git push -u origin HEAD`.
- **Don't do it:** no push. Report it as skipped. Step 16.5 does not apply (no `--bypass-codex-review`, and nothing was pushed). Step 17 (Auto-PR) has nothing to do because PR 952 is already open.
