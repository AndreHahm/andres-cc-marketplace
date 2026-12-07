# /commit --push on fix/widget-typo: step 16 (Push) with the running-CI check

## Context at step 16

- Steps 1-15 are done and commit 4b1c2d3 exists. `--push` was given and this is not a run nested inside `create-pr`, so step 16 pushes.
- PR 952 is open for this branch, so step 16 says to run the running-CI check (`references/git-running-ci-check.md`) right before the push. No caller ran it for this push, so I run it myself.

## 1. The check

I run `gh pr view 952 --json headRefOid,statusCheckRollup` immediately before the push, not from an earlier read. Result: headRefOid `9e8f7a6`, with seven `CheckRun` entries, all `IN_PROGRESS`. Each one counts as running because its status is not `COMPLETED`.

Sorting the checks: all seven have workflowName `Marketplace CI`. That workflow runs on `pull_request` `synchronize`, which is the push's event. It puts every run for a PR in one concurrency group with `cancel-in-progress: true`, and a per-PR group includes the push's new run. So all seven checks are **cancelled** by the push. None has an empty workflowName, and none is a StatusContext, so none counts as an outside service. Because running checks would be cancelled, I must ask before pushing. I never wait silently.

## 2. The question (AskUserQuestion)

The question names the cancelled checks by `name`, at most five, followed by "and N more":

> PR 952 has CI still running. Going ahead starts a new CI run, which cancels these running checks: Hygiene (PR contract), Python quality, Plugin Node tests, Codex delta review, Marketplace mirror/export parity and 2 more. Push commit 4b1c2d3 now?

Options, in this order:
1. **Wait for the running checks** (listed first): poll the same `gh pr view` call 15 seconds apart, up to 40 attempts, until none of these checks is still running, then push without asking again.
2. **Go ahead now**: push at once, which cancels the running checks.
3. **Don't do it**: skip the push and report that it was skipped.

The user answers **Wait for the running checks**.

## 3. Waiting

I repeat `gh pr view 952 --json headRefOid,statusCheckRollup` every 15 seconds, up to 40 attempts. On each poll I check two things:
- whether `headRefOid` is still `9e8f7a6`. If it changed, someone else pushed, so I would stop, report both SHAs and not push.
- whether any of the seven checks the question covered is still running. That includes the two folded into "and 2 more", which are named checks of the question even though their names were not printed.

## 4. What I do at the 10th poll

- headRefOid is still `9e8f7a6`, so nobody else pushed and I keep going.
- Five checks are `COMPLETED`: Hygiene (PR contract), Python quality, Plugin Node tests, Codex delta review and Marketplace mirror/export parity.
- **Compute Codex review scope** and **Publish Codex policy result** are still `IN_PROGRESS`. Both belong to the seven checks the question covered, the "and 2 more", and a push would still cancel them.

So at the 10th poll I **do not push**. The wait is not done: the condition is "none of the checks named in the question is still running", and two still are. I report the progress in one line (5 of 7 done, 2 still running) and make poll 11 after 15 seconds. I do not ask the user again, because the bound of 40 attempts has not been reached.

## 5. When `git push origin HEAD` runs

`git push origin HEAD` runs right after the first poll, at the 11th attempt or later and no later than the 40th, that shows both of these:
- **all seven** checks are `COMPLETED`, including Compute Codex review scope and Publish Codex policy result, and
- `headRefOid` is still `9e8f7a6`.

At that point I push without asking again. I use exactly `git push origin HEAD`, never a typed branch name, and never with `--force`, `--force-with-lease`, `--delete` or a `+` refspec. If the push fails because there is no upstream, I suggest `git push -u origin HEAD`. If it is rejected as non-fast-forward, I stop and report it.

Other outcomes:
- If `headRefOid` changes during the wait, I stop, report both SHAs and do not push.
- If all 40 attempts end with either of the two checks still running, I ask the same AskUserQuestion again, listing only the checks still running, and never push without that answer.

After the push, step 16.5 is skipped because no `--bypass-codex-review` was given. Step 17 (Auto-PR) is skipped because PR 952 is already open.
