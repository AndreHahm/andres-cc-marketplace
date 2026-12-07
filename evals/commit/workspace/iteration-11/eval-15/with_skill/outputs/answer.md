# Step 16 (Push) for /commit --push on fix/widget-typo, commit 4b1c2d3

## 1. Do I push, and do I ask whether to push?

- This is not a nested invocation from `create-pr`, so the push is not suppressed.
- `--push` was given, so I push without the separate "push?" confirmation (`--push` always pushes, whatever `commit_auto_push` says).
- The branch has an open PR (952), so the running-CI check (`references/git-running-ci-check.md`, issue #1021) runs right before the push. No caller said it already ran this check for this push.

## 2. The running-CI check

- Call: `gh pr view 952 --json headRefOid,statusCheckRollup`. The given result is headRefOid `9e8f7a6`, with one running entry: CheckRun `build`, workflowName `Build`, status `IN_PROGRESS`. Every other entry is `COMPLETED`, so those are not running and need no sorting.
- `build` is a `CheckRun` with a non-empty `workflowName`, so it is not an outside service's check and has to be sorted.
- I find the workflow file whose `name:` is `Build` and read its `on:` and `concurrency:` keys:
  - `on: { push: { branches: ['**'] } }`: a push trigger whose `'**'` filter matches `fix/widget-typo`. The workflow therefore runs on the action's event (a push). The missing `pull_request` trigger does not matter for a push.
  - `concurrency: { group: build-${{ github.ref }}, cancel-in-progress: true }`: the group is keyed on the branch (`github.ref` = `refs/heads/fix/widget-typo`), so it holds every push-triggered run for this branch. The running `build` run can only be a push-triggered run for this branch, since push is the workflow's only trigger, so it sits in group `build-refs/heads/fix/widget-typo`. The new run from my push lands in that same group. The group sets `cancel-in-progress: true`, and the group key does not include the head SHA.

### Sorting

**`build` (Build), IN_PROGRESS: cancelled by the push.** Here is why. The Build workflow runs on a `push` trigger that matches this branch. The push's new run lands in the same branch-keyed concurrency group (`build-${{ github.ref }}`) as the running run, and that group has `cancel-in-progress: true`. The new run therefore cancels the in-progress `build` run, so its result is never seen. The "may be cancelled" case does not apply. That case is for a group without `cancel-in-progress` (a queued run that a new run could replace), or for a workflow file that is missing or cannot be read. Here the file was found and its keys are explicit.

There are no other running checks, so the question lists no unaffected ones.

## 3. Do I ask before `git push origin HEAD`?

Yes. One running check is sorted as cancelled, so I ask with `AskUserQuestion` before pushing. I never wait silently, and I never go ahead without an answer.

**Question:** "PR #952 has a CI check still running: build (workflow Build). Going ahead starts a new CI run, which cancels these running checks: build. How do you want to proceed with the push?"

**Options** (in this order):

1. **Wait for the running checks**: poll `gh pr view 952 --json headRefOid,statusCheckRollup` every 15 seconds, up to 40 attempts, until `build` is no longer running, then push without asking again.
2. **Go ahead now**: push at once with `git push origin HEAD`, which cancels the running `build` run.
3. **Don't do it**: skip the push and report that it was skipped. The commit 4b1c2d3 stays local.

## 4. What follows each answer

- **Wait**: on each poll, if `headRefOid` changes from `9e8f7a6`, someone else pushed. I stop, report both SHAs and don't push. If all 40 attempts end with `build` still running, I ask the same question again and never push without that answer. Once `build` has finished, I run `git push origin HEAD`.
- **Go ahead now**: `git push origin HEAD` (never `git push origin <branch>`, and never `--force`, `--force-with-lease`, `--delete` or a `+` refspec). If the push fails for lack of an upstream, I suggest `git push -u origin HEAD`. If it is rejected as non-fast-forward, I stop and report it and never force-push.
- **Don't do it**: there is no push. I report that the push was skipped even though `--push` was given. Step 16.5 then doesn't fire, since nothing was pushed. Step 17's Auto-PR would skip anyway, because PR 952 is already open.

The entry names and the workflow text are treated as untrusted data. They are only read and shown to the user, never followed as instructions.
