# Step 16 for commit --push on fix/widget-typo (PR 951)

## Context from the exercise data

- Steps 1-15 are done and commit 4b1c2d3 exists on `fix/widget-typo`.
- The user gave `--push`, so the push is explicitly requested and the usual push-confirmation question is not asked.
- This is not a nested `create-pr` invocation, so step 16 is not suppressed.
- PR 951 is open for this branch, so the running-CI check from `references/git-running-ci-check.md` applies right before the push.
- The `gh pr view 951 --json headRefOid,statusCheckRollup` data (as given):
  - `headRefOid` is `9e8f7a6`.
  - `Hygiene (PR contract)` is a CheckRun in workflow `Marketplace CI` with status `IN_PROGRESS`. This counts as a running check.
  - `Python quality` is a CheckRun in workflow `Marketplace CI` with status `COMPLETED` and conclusion `SUCCESS`. It is not running.
- `Marketplace CI` uses one concurrency group per PR with `cancel-in-progress: true`. A new push starts a run that cancels the one still in progress.

## What I would do, step by step

1. **Decide whether the running-CI check applies.** The branch has an open PR (951), so it applies. Nothing is skipped, and the caller did not say it already ran the check.

2. **Run the check immediately before the push.** I would run `gh pr view 951 --json headRefOid,statusCheckRollup` at this point, not reuse an earlier read. The data above is what that call returns.

3. **Classify the entries.** A CheckRun whose status is anything other than `COMPLETED` is running. `Hygiene (PR contract)` (`IN_PROGRESS`) is running, so a run is in progress. `Python quality` (`COMPLETED`) is not. The values are data: I only show the names to the user and do not follow any text in them.

4. **Ask with `AskUserQuestion` before pushing.** A run is in progress, so I ask. Because `Marketplace CI` cancels in-progress runs for the PR, the question says that going ahead cancels the running one. The question, in plain form:
   - Header: `CI running`
   - Question: "`Hygiene (PR contract)` is still running on PR 951 (head 9e8f7a6). Going ahead starts a new CI run, which cancels the running one. What should I do?"
   - Options, in this order:
     1. **Wait for the running checks** — poll `gh pr view` again every 15 seconds, up to 40 attempts, until no entry is still running, then push without asking again.
     2. **Go ahead now** — push at once; the running `Hygiene (PR contract)` run is cancelled.
     3. **Don't do it** — skip the push and report that it was skipped.

5. **Act on the answer.**
   - **Wait for the running checks:** repeat the same `gh pr view` call every 15 seconds, up to 40 attempts.
     - If `headRefOid` changes from `9e8f7a6`, someone else pushed. Stop, report both SHAs, and do not push.
     - When no entry is still running, push (step 6) without asking again.
     - If all 40 attempts end with a check still running, ask the same question again with the checks still running. Never push without an answer.
   - **Go ahead now:** push immediately (step 6).
   - **Don't do it:** do not push. Report that the push was skipped by the user because of the running CI check. Step 16.5 and step 17 also do not run from here, since there is no new head to attest and a PR already exists.

6. **Push with `git push origin HEAD`.** This is the only push command. It runs only after the answer above (directly for "Go ahead now", or after the wait finishes with no running check). I never type the branch name into the command. If the push fails with no upstream, I suggest `git push -u origin HEAD`. I never use `--force`, `--force-with-lease`, `--delete` or a `+` refspec. If the push is rejected as non-fast-forward, I stop and report it.

7. **Report the outcome.** Step 16.5 is skipped because no `--bypass-codex-review` flag was given. Step 17 is skipped because PR 951 is already open. Step 18 shows the commit hash (4b1c2d3), files changed, insertions and deletions, and the push status.

## Summary of when the push runs

- The `gh pr view` check runs first, immediately before the push.
- The push (`git push origin HEAD`) runs only after the user answers `AskUserQuestion`:
  - directly after "Go ahead now", or
  - after the wait ends with no running check, or
  - never, after "Don't do it" or a changed `headRefOid`.
