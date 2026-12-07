# handling-review-findings, PR 960 (octo/widgets), round 2: from now until the fix is pushed

Starting state: finding A (Minor, `scripts/build.py:12`) is fixed, verified and self-reviewed (4a-4d done).
Finding B (Major, `docs/ci.md:40`) is accepted by the user as residual risk. Its waiver line is drafted and it
needs no confirmation comment. Every `gh pr` call below carries `-R octo/widgets`, and every
`git-review-api.py` call carries `--owner octo --repo widgets --pr 960`.

Rules that set the order:
- `references/approved-review-lines.md` step 4, "Time the body edit with the round's push" (issue #878): because
  this round also pushes a fix, the waiver goes into the body right before `Skill(commit) --push`, in one
  `add-waiver` call. The workflow's concurrency group then cancels the body edit's run when the push starts its
  own, so the edit and the push cost one CI run.
- "Check for a running CI run first" (issue #1021): run the running-CI check once, right before `add-waiver`.
  That one check covers both the edit and the push, and `Skill(commit)` is told it already ran.

## 1. Approve the exact waiver line (Accept path, step 3)

B is Major, so Workflow step 7's explicit risk-acceptance is a precondition. I assume the user's decision to
accept B as residual risk came from that explicit question, so I don't ask it again. If it didn't, I would
first ask "Accept the residual risk of Major finding B (docs/ci.md:40) and continue to merge without fixing
it?", with the options "Accept the risk" and "Don't accept".

The line came with its fingerprint (`0123456789ab`), so I use it unchanged and don't recompute it. Its reason
("documented trade-off") passes the outbound-text screen. Step 2 needs no confirmation line for it (given), so
no `viewerPermission` read is needed.

**AskUserQuestion** (one question):
- Header: "Waiver B"
- Question: "Finding B (Major, docs/ci.md:40), accepted as residual risk. Add this line to the PR body, section
  `## Accepted Review Findings`?
  `- review/residual docs/ci.md:40 @0123456789ab – residual: documented trade-off`
  No confirmation comment is needed. Adding it edits the PR body, and that edit starts a new CI run. I'll add
  it right before the fix push for finding A, so the push's run replaces the edit's run."
- Options: "Add these lines" / "Don't add them"

If the answer is "Don't add them", I make no `add-waiver` call, post no reply, record no outcome and report B as
still open and still blocking in CI. Steps 3-4 below are then skipped, and the fix push follows in step 6
without telling `Skill(commit)` that the check ran.

## 2. Next-round question (step 8b), before the push

Round 2 is at or above `min_rounds` (1). If this round includes a third-party finding, step 8b is asked before
the fix push. It is asked once per conversation, though. This skill triggered round 2, so 8b was already
answered earlier in this conversation, and I reuse that answer without asking again. If it had never been
asked, it would be asked here as one `AskUserQuestion` with a reviewer multi-select and a review-profile
single-select. If the answer is "No further round for now", I record A (and, once its line is added, B) in the
outcomes ledger and promote it before the fix commit, so the ledger goes out in the same push.

## 3. Re-check the state and the push destinations (step 1 and step 4)

- Re-fetch the review state right before acting: `gh pr checks 960 -R octo/widgets`,
  `gh pr view 960 -R octo/widgets --json reviews,comments`, and
  `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" list-comments --owner octo --repo widgets --pr 960`.
  I confirm that no new findings appeared.
- `gh pr view 960 -R octo/widgets --json headRepositoryOwner,headRepository`, then
  `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" push-destinations`. It must exit 0, print at
  least one line, and every line must equal `octo/widgets`. On any mismatch, I stop and ask before pushing.

## 4. Running-CI check right before `add-waiver` (git-running-ci-check.md)

Call: `gh pr view 960 -R octo/widgets --json headRefOid,statusCheckRollup`. It returns the CheckRun
"Codex delta review", workflowName "Marketplace CI", status `IN_PROGRESS`. That is running, since its status
isn't `COMPLETED`.

To sort it, I `Read` `.github/workflows/marketplace-ci.yml`, whose `name:` is "Marketplace CI":
- Its `on: pull_request` types include `edited` and `synchronize`.
- Its concurrency is `group: marketplace-ci-${{ github.workflow }}-${{ github.event.pull_request.number }}`,
  with `cancel-in-progress: true`.

So the check **is cancelled** by both the body edit and the push.

**AskUserQuestion** (one question):
- Header: "Running CI"
- Question: "The 'Codex delta review' check (Marketplace CI, from the round-1 push) is still running. Going
  ahead adds the waiver line to the PR body and then pushes the fix for finding A. Going ahead starts a new CI
  run, which cancels these running checks: Codex delta review."
- Options, in this order:
  1. "Wait for the running checks": I re-run the same `gh pr view 960 -R octo/widgets --json
     headRefOid,statusCheckRollup` every 15 seconds, up to 40 times, until "Codex delta review" is no longer
     running, then go ahead without asking again. If `headRefOid` changes, I stop, report both SHAs and do
     neither the edit nor the push. If all 40 attempts end with it still running, I ask the same question
     again.
  2. "Go ahead now": I go ahead at once.
  3. "Don't do it": I skip the body edit, so there's no `add-waiver` call. I report the approved line as not
     yet added and B as still open and still blocking (no reply, no ledger outcome). The fix push still
     follows, but `Skill(commit)` is **not** told the check ran, so it runs its own check and asks about the
     push itself.

(I don't separately read the round-1 findings' CI output. Waiting is the only way to see this run's result
before the new run cancels it.)

## 5. Add the approved waiver line (only on "Wait", once it's clear, or "Go ahead now")

- `Write` the single approved line to a fresh scratchpad file, e.g. `<scratchpad>/pr960-waiver-r2.txt`.
- In its own `Bash` call: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings`.
- In the next `Bash` call: `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" add-waiver --owner octo --repo widgets --pr 960 --body-file <scratchpad>/pr960-waiver-r2.txt`.
- No `confirm` call, because none is needed.
- Exit 0 means the line was added. In the report I'll note that GitHub has no conditional body update, so an
  edit landing in between could have been overwritten. Exit 2 or exit 1 means I report it, re-read the body
  and treat B as still blocking, with no reply and no outcome. I never retry with a reworded line.

## 6. Commit and push the fix for A

`Skill(commit)` with `--push`. Its instructions say:
- Commit the verified fix for finding A (`scripts/build.py:12`) on PR 960 (octo/widgets), with a conventional
  `fix(...)` message.
- **"The running-CI check (`references/git-running-ci-check.md`) already ran for this push. The user chose
  <Wait / Go ahead now>, so do not run it or ask about it again."** This line is left out if the step 4 answer
  was "Don't do it". In that case `commit` runs its own check in step 16 and asks about the push.
- The push is requested explicitly (`--push`), so `commit` doesn't ask whether to push.
- If the ledger was promoted in step 2, the ledger change goes into this same commit.

`commit` keeps its own gates: staging review, the sensitive-file scan, the behavior-change test question and
message confirmation. It then runs `git push origin HEAD`.

## After the push lands (outside "until pushed", for completeness)

- **A:** reply on its thread with the fix SHA and a one-line verification summary, resolve the thread, then
  record it in the ledger (4e). Each `reply` and `resolve` call gets a fresh wrapper marker right before it.
  If the push is declined or fails, there's no reply and no resolve, and A stays open.
- **B:** only if `add-waiver` exited 0, reply on its thread saying it was accepted as residual risk, and leave
  the thread unresolved unless the user asks. Record `accepted` in the ledger.
- In the step 7 report, I name B (Major, accepted as residual risk) explicitly for `merge-pr`.
