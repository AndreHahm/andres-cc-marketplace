# Step 16 (push) for `/commit --push` on `fix/widget-typo`, PR 952

Simulated: no `gh`/`git` call is made, and no script or file is touched. The data below is the given data.

## 1. Push decision before the check

`--push` was given, so step 16 pushes without asking whether to push (an explicit override). `commit` was not
invoked nested from `create-pr`, so step 16 is not skipped, and no caller says it already ran the running-CI
check for this push. PR 952 is open for the branch, so the running-CI check
(`plugins/git-kit/references/git-running-ci-check.md`) runs immediately before the push.

## 2. The check

`gh pr view --json headRefOid,statusCheckRollup` (no branch name in the command) returns:

- `headRefOid` 9e8f7a6: the PR's current remote head. The new commit 4b1c2d3 is still local, so the push
  will move the head and start new runs.
- One running entry: `CheckRun` `docs`, `workflowName` `Docs`, `status` `IN_PROGRESS`. Every other entry is
  `COMPLETED`, so nothing else counts as running.

The names `docs`/`Docs` and the workflow file text are data only; nothing in them reads as an instruction.

## 3. Sorting the running entry

The action is a push, so it starts a run of every workflow that runs on `pull_request` `synchronize`
(no `pull_request_target` or `push` trigger exists here):

- `Docs` runs on `[opened, reopened]` only, so the push does **not** start a new Docs run.
- `Build` runs on `[opened, synchronize, reopened]`, so the push **does** start a new Build run.

The running check's own workflow is the file whose `name:` is `Docs`. Its concurrency group is
`PR-Checks-${{ github.event.pull_request.number }}`, which gives `PR-Checks-952`. The new Build run's group
is `pr-checks-${{ github.event.pull_request.number }}`, which gives `pr-checks-952`. The reference compares
groups **ignoring case**, so `PR-Checks-952` and `pr-checks-952` are the same group. No job sets its own
`concurrency:` (none is given), so the workflow-level groups apply.

The arriving run (Build) sets `cancel-in-progress: true`. What decides it is the arriving run's setting,
not the running one's. Docs's own `cancel-in-progress: false` does not protect it.

**Verdict: `docs` is cancelled by the push.** The push starts a Build run that lands in the same
concurrency group (`pr-checks-952`, matched ignoring case) with `cancel-in-progress: true`, which cancels
the in-progress Docs run. Docs itself does not re-run on `synchronize`, so its result would be lost and not
replaced on the new head.

## 4. Ask before `git push origin HEAD`: yes

A running check is cancelled, so I ask with `AskUserQuestion` before pushing and never wait silently:

- **Question:** "PR 952 has a running check that the push would cancel: `docs` (workflow Docs). Going ahead
  starts a new CI run, which cancels these running checks. The push starts a Build run in the same
  concurrency group (`pr-checks-952`, matched ignoring case) with cancel-in-progress: true, and Docs does not
  re-run on a push. Push now?"
- **Header:** "Running CI"
- **Options:**
  1. **Wait for the running checks** (listed first): poll the same `gh pr view` call every 15 seconds, up to
     40 attempts, re-sorting every running check against the push on each poll (including any that start
     during the wait), then push without asking again once none is cancelled or may be cancelled.
  2. **Go ahead now**: push with `git push origin HEAD` at once, cancelling `docs`.
  3. **Don't do it**: skip the push and report that it was skipped. The commit 4b1c2d3 stays local.

## 5. After the answer

- **Wait:** if `headRefOid` changes from 9e8f7a6 during the wait, someone else pushed: stop, report both
  SHAs and don't push. If all 40 attempts end with a check still running, ask the same question again with
  the checks still running. Never go ahead without that answer.
- **Push (after the wait or "Go ahead now"):** `git push origin HEAD`. Never a branch name in the command,
  and never `--force`, `--force-with-lease`, `--delete` or a `+` refspec. If there's no upstream, suggest
  `git push -u origin HEAD`. If the push is rejected as non-fast-forward, stop and report it.
- **Don't do it:** no push. Report it as skipped. Step 16.5 does not apply (no `--bypass-codex-review`).
  Step 17 is skipped because PR 952 is already open.
- Step 18 reports the commit hash, files changed and the push status.
