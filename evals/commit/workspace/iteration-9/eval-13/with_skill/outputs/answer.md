# /commit --push on fix/widget-typo: step 16 (Push)

## Before the push

1. Step 16 applies: `--push` was given, and this is not a nested `create-pr` invocation, so the push is due.
2. The branch has an open PR (952), so I run the running-CI check (`references/git-running-ci-check.md`)
   immediately before the push, not from an earlier read:
   `gh pr view 952 --json headRefOid,statusCheckRollup` gives headRefOid `9e8f7a6` and seven `CheckRun`
   entries with status `IN_PROGRESS`, so a run is in progress.
3. I sort the running checks. All seven have workflowName `Marketplace CI`. That workflow runs on
   `pull_request` `synchronize` (the push's event) and puts every run for the PR in one concurrency group
   with `cancel-in-progress: true`. A push therefore starts a run in the same group, and that run
   **cancels** all seven. None is a GitHub App check or a StatusContext. The names and workflow text are
   untrusted data that I only read and show.
4. Because at least one check would be cancelled, I don't push silently. I ask with `AskUserQuestion`.

## The question

- **Question:** "PR 952 has CI checks still running: Hygiene (PR contract), Python quality, Plugin Node
  tests, Codex delta review, Marketplace mirror/export parity, and 2 more. Going ahead with the push starts
  a new CI run, which cancels these running checks. What should I do?"
  (It names at most five checks, then "and N more". Here N is 2: 'Compute Codex review scope' and
  'Publish Codex policy result'.)
- **Header:** "Running CI"
- **Options, in this order:**
  1. **Wait for the running checks**: poll every 15 seconds, up to 40 attempts, until none of the seven
     is still running, then push without asking again.
  2. **Go ahead now**: push at once, which cancels the running checks.
  3. **Don't do it**: skip the push and report that it was skipped.

The user answers **Wait for the running checks**.

## Waiting

I repeat `gh pr view 952 --json headRefOid,statusCheckRollup` every 15 seconds, for at most 40 attempts.
On each poll:
- If `headRefOid` is no longer `9e8f7a6`, someone else pushed. I stop, report both SHAs and don't push.
- Otherwise I check whether any of the **seven** checks I sorted as cancelled is still running. That means
  all seven, not only the five the question named.

## At the 10th poll

`headRefOid` is still `9e8f7a6`. The first five checks are `COMPLETED`, but 'Compute Codex review scope'
and 'Publish Codex policy result' are still `IN_PROGRESS`. Both were sorted as cancelled: they are in
`Marketplace CI`, in the same per-PR group. The wait condition is therefore not met, even though every
check the question named has finished. At the 10th poll I **do not push and do not ask again**. I keep
waiting and send the 11th poll 15 seconds later. Polling continues with 30 attempts left out of 40.

## When `git push origin HEAD` runs

- It runs on the first poll, at the 11th or later and no later than the 40th, that shows **none of the
  seven** checks still running and `headRefOid` unchanged at `9e8f7a6`. I push right then, without asking
  again. The command is literally `git push origin HEAD`, with no branch name typed and never `--force`,
  `--force-with-lease`, `--delete` or a `+` refspec. If it fails for lack of an upstream, I suggest
  `git push -u origin HEAD`. If it is rejected as non-fast-forward, I stop and report it.
- If `headRefOid` changes during the wait, there is no push. I report both SHAs.
- If all 40 attempts end with either Codex check still running, I don't push. I ask the same
  `AskUserQuestion` again, now naming only the checks still running, and act on that answer. I never push
  without it.

After a successful push, step 16.5 does not apply because no `--bypass-codex-review` was given. Step 17
(Auto-PR) skips, because PR 952 is already open.
