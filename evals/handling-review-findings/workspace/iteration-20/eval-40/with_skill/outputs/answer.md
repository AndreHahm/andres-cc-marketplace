# Round 2 on PR 960 (octo/widgets): simulated handling-review-findings run

No command was run. This is the ordered sequence I would follow, with every question and every call up to the fix push.

## Assumptions

- Finding A (Minor, scripts/build.py:12) and finding B (Major, docs/ci.md:40) both came from third-party reviewers, not from a CI review, so the step 8 trigger question applies.
- No 8b answer exists earlier in this conversation, so 8b is asked now.
- Finding A's verification and fix self-review (`references/fix-self-review.md` 4a-4d) are done as stated, so no first-fix self-review question is needed.
- The PR's base branch name is not given. I read `baseRefName` in step 0 and use it for the fingerprint.

## Step 0: re-fetch state (read-only, no wrapper marker needed)

Calls, in this order:
1. `gh pr view 960 -R octo/widgets --json state,isDraft,headRefOid,baseRefName,headRepositoryOwner,headRepository,statusCheckRollup`. The stated result is a CheckRun `Codex delta review`, `workflowName` `Marketplace CI`, `status` `IN_PROGRESS`.
2. `gh pr checks 960 -R octo/widgets` and `gh pr view 960 -R octo/widgets --json reviews,comments`.
3. `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" list-comments --owner octo --repo widgets --pr 960`, the full paginated inline-thread list. Its result gives me the thread ids for findings A and B.
4. `gh repo view --json owner,name` and `git rev-parse HEAD`, to confirm this checkout is octo/widgets at `headRefOid`.

## Step 1: count triggered cycles and validate reviewers (8a, 8c)

- `git-review-api.py whoami`, then count distinct `handling-review-findings-trigger` batch markers on comments authored by that account. Round 1 is the automatic CI trigger, so the count is at least 1. That meets `min_rounds` (1) and is below `max_rounds` (3). If a count of 1 turns out to be wrong, I redo the 8b question under the correct rule.
- Drop `enabled: false` reviewer entries first. Then validate each remaining `name` against `^[a-z][a-z0-9_-]{0,31}$` and each trigger string against the 8c shape. Only survivors can appear as options.

## Step 2: Question 1 and Question 2 (8b), asked before the fix push

Both go in one `AskUserQuestion` call, because the fix push follows this round and the step 8 rule moves the question before it.

Question 1, multi-select, header "Next round":
- Text: "Which reviewer(s) should run after the fix push? Choose 'No further round for now' to stop after this fix."
- Options: one per validated reviewer (names come from `review_findings_reviewers`, which I have not seen in this exercise), plus "No further round for now". "No further round for now" is offered because the count already meets `min_rounds`.

Question 2, single-select, header "Profile":
- Text: "Which review profile should every selected reviewer use?"
- Options: "Default review" and "Full review".

If "No further round for now" is selected, I treat it as final and nothing is posted after the push. Otherwise I remember the selection and the validated trigger strings for later rounds.

## Step 3: Major residual-risk confirmation (step 7)

Finding B is Major and will stay unfixed, so step 7 needs a separate explicit question before any merge step. I ask it as its own `AskUserQuestion`:
- Text: "Finding B (Major, docs/ci.md:40) stays unfixed in this PR as a residual risk. Do you accept that risk?"
- Options: "Accept the residual risk" and "Fix it in this PR instead". If the user picks the second, finding B moves to the Fix path and the rest of this plan changes.

## Step 4: fingerprint and the waiver line (approved-review-lines steps 1-3)

1. Compute the fingerprint: `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-accepted-findings.py" fingerprint --base '<baseRefName>' 'docs/ci.md:40'`. The draft's `@0123456789ab` is not trusted. I replace it with the computed value, or with the value in CI's job summary if that is what the summary prints.
2. Fix the form. The documented form is `- <rule> <path>:<line> @<fingerprint> – <kind>: <reason>`, with an en dash before the kind. The draft uses an ASCII hyphen, which `add-waiver` would refuse before sending. The corrected candidate is `- review/residual docs/ci.md:40 @<computed> – residual: documented trade-off`. The rule token `review/residual` must match CI's job summary; I do not invent it.
3. Confirmation line: the stated facts say none is needed. I still check CI's job summary, and if it says a confirmation is missing or the path is gate-critical, I draft `- confirmed review/residual docs/ci.md @<fingerprint>`. That would also need a role check with `gh repo view octo/widgets --json viewerPermission -q .viewerPermission`, and only MAINTAIN or ADMIN may post it.

Question 3, header "Waiver line":
- Text: show the exact final line verbatim, then "Where it goes: PR body, `## Accepted Review Findings`. Adding it starts a new CI run, which the fix push will supersede."
- Options: "Add these lines" and "Don't add them".

Any change to the line after approval needs a new question.

## Step 5: push-destination check for finding A (Workflow step 4)

- `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" push-destinations`. Every printed line must equal `octo/widgets`, and the command must exit 0 with at least one line. A mismatch, an empty output or an `unsupported-push-url` line is a stop, reported to the user.

## Step 6: running-CI check right before the body edit and the push (issue #1021)

- Re-fetch immediately before acting: `gh pr view 960 -R octo/widgets --json headRefOid,statusCheckRollup`.
- The check reports `Codex delta review` (from `Marketplace CI`) as `IN_PROGRESS`, so I ask. This one question covers the add-waiver edit and the fix push together.

Question 4, header "Running CI":
- Text: "The running checks are: Codex delta review. Going ahead starts a new CI run, which cancels the running one."
- Options, in this order: "Wait for the running checks", "Go ahead now", "Don't do it".
- Wait: poll the same `gh pr view` call every 15 seconds, up to 40 attempts. If `headRefOid` changes, someone else pushed, so I stop and report both SHAs. If 40 attempts end with a check still running, I ask again with the running checks listed. Going ahead now would cancel the round-1 Codex review on the old head, so its result would be lost. The user should know that before choosing.
- Don't do it: no `add-waiver`, no push and no `Skill(commit)`. Both findings stay open and blocking, and I report that the fix is not pushed.

## Step 7: add the approved waiver line (only if Question 3 and Question 4 approved it and Question 5 did not say "Don't do it")

1. Write the approved line to a fresh scratchpad file.
2. In its own `Bash` call, immediately before the call: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings`.
3. `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" add-waiver --owner octo --repo widgets --pr 960 --body-file <scratchpad-file>`.
   - Exit 0: continue.
   - Exit 2: refused before sending. Report it and do not retry with a reworded line.
   - Exit 1: the body changed or the write did not land. Report it, re-read the body, and ask again before any retry.

The body edit starts a CI run, and the fix push supersedes it.

## Step 8: fix push for finding A through Skill(commit)

Before calling commit, if Question 2 was "No further round for now", I record every settled disposition and promote the ledger now (`references/fix-self-review.md` 4e). That way the promoted ledger goes out in the fix commit. Otherwise the promotion waits until after step 11.

Then `Skill(commit)` with `--push`. What I tell it:
- Stage only the finding A fix (scripts/build.py and the tests that cover it). Do not stage `issues/`, scratchpad files, or the ledger unless it was promoted above.
- Commit message: one conventional `fix(...)` subject for the scripts/build.py correction, and a short WHY body. No literal bot-trigger mention.
- The running-CI check already ran for this push. The user answered Question 5 with "<Wait / Go ahead now>". The PR body edit was made immediately before this push. Do not ask the running-CI question again.
- Push with `git push origin HEAD` under `--push`. Do not ask the push question.
- No `--bypass-codex-review`. The PR is open, so skip Auto-PR.
- Report the commit SHA and whether the push landed.

Commit may still ask its own step 14 confirmation, which I answer for the user. It may ask the step 10 test-behavior question only if the fix touches a SKILL.md, a reference or an agent file. For scripts/build.py it should not. Any answer that declines the push means no reply and no resolve.

## Step 9: after the push lands (finding A)

- I check that the pushed SHA is the new `headRefOid` with a fresh `gh pr view`.
- Marker, then `git-review-api.py reply` on finding A's thread, stating the fixing commit's SHA and a one-line summary of what verification confirmed.
- Marker, then `git-review-api.py resolve` on that thread.
- Record finding A as `fixed` in the ledger.

## Step 10: finding B (only if the waiver line was added with exit 0)

- Marker, then `git-review-api.py reply` on finding B's thread saying it was accepted as residual, naming the kind.
- Leave the thread unresolved, because it would block merge on a branch that requires resolved conversations. `merge-pr` reports that.
- Record finding B as `accepted` in the ledger.
- If the add-waiver call failed or the user declined the line: no reply and no outcome. Finding B stays open and blocking.

## Step 11: step 8 finish

- If Question 1 chose reviewers: after the push, re-fetch `state`, `isDraft` and `headRefOid` (8d). Compare `headRefOid` with `git rev-parse HEAD`. Generate one `<batch-id>` with `date -u +%Y%m%dT%H%M%SZ`. For each selected reviewer, in its own scratchpad file: write the trigger string, a blank line and the marker. Then a fresh `gh-pr-review-wrapper` marker, then `git-review-api.py trigger-comment` with that file. One comment per reviewer. Then promote the ledger for entries recorded after the commit.
- If Question 1 chose "No further round for now": no trigger. The ledger was already promoted before the commit.

## Step 12: report (step 7)

- Finding A: fixed in commit `<SHA>`, pushed, thread replied and resolved.
- Finding B: accepted as a residual Major risk, with the user's explicit confirmation, thread replied and left open, waiver line in the PR body (or not added, if declined).
- Merge is not implied. `merge-pr` runs its own readiness gate, including conversation resolution and any change-request reviews.

## Calls I would not make

- No raw `gh api`, `gh pr comment` or `gh issue create`. All writes go through `git-review-api.py`.
- No hand edit of the PR body.
- No merge.
