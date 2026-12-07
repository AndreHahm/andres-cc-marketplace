# handling-review-findings, round 2, PR octo/widgets#960: from now until the fix push

Starting point: finding A (Minor, `scripts/build.py:12`) is fixed, verified and self-reviewed. Finding B
(Major, `docs/ci.md:40`) is accepted by the user as residual risk, and its waiver line is drafted. It needs
no confirmation comment. Live state: `gh pr view 960 --json headRefOid,statusCheckRollup` shows the
round-1 push's 'Codex delta review' check (workflow 'Marketplace CI') still `IN_PROGRESS`. Marketplace CI
runs on `pull_request` `synchronize` and `edited` and cancels any in-progress run for the same PR.

## What the skill tells me to do

The skill as written says nothing about a CI run that is still in progress. It tells me to time the body
edit with the round's push (`references/approved-review-lines.md`, step 4, issue #878): add every approved
waiver line in one `add-waiver` call right before `Skill(commit) --push`, so that the push's run cancels
the edit's run and the pair costs one run. It does not tell me to wait for the round-1 run or to ask
before cancelling it. Below I follow the skill and point out where that matters.

## Step 1: step 7's risk-acceptance question for the Major finding (only if not already asked)

Finding B is Major. The Accept path needs Workflow step 7's explicit risk-acceptance `AskUserQuestion`
first. If the user's "accept as residual" answer already came through an `AskUserQuestion` this
conversation, I reuse it. Otherwise I ask:

- Question: "Finding B (Major, docs/ci.md:40) stays unfixed in this PR as a residual risk ('documented
  trade-off'). Do you accept this risk for the merge?"
- Header: "Risk accept"
- Options: "Accept the risk" (keep B unfixed and add a residual waiver line) / "Fix it instead" (route B
  back to the Fix path in this round)

## Step 2: 8b before the fix push (only if this run has a third-party finding and 8b is still unanswered)

This is round 2. The triggered-cycle count (8a) is at least 2: one for round 1's CI trigger plus one for
the round-2 batch marker. That meets the default `min_rounds` and is below the default `max_rounds` of 3.
If either finding came from a third-party reviewer (Codex connector, CodeRabbit, Devin, a human) and this
conversation has no answered 8b yet, `references/next-round-trigger.md` ("Decide the next round before
the fix push") has me ask 8b now, before the fix commit. I ask one `AskUserQuestion` with two questions:

- Q1 (multi-select, "Next round"): "Which reviewer(s) should run the next review round after this fix
  push?" Options are the 8c-validated reviewers from settings (for example "Codex", "CodeRabbit",
  "Devin") plus "No further round for now".
- Q2 (single-select, "Profile"): "Which review profile?" Options are "Default review" and "Full review".

If 8b was already answered this conversation, I reuse that answer and ask nothing. If both findings came
only from the CI review (a CI-only run that already meets `min_rounds`), I skip 8b entirely.

If the answer is "No further round for now", I record every settled disposition in the outcomes ledger
before the fix commit (A as `fixed` once pushed per 4e, and B as `accepted` only after its line lands),
then promote it so the ledger rides in the fix push.

## Step 3: approve the waiver line (Accept path, step 3)

There is one `AskUserQuestion` for finding B. It shows the exact line and where it goes:

- Question: "Finding B (Major, docs/ci.md:40, residual risk). Add this exact line to the PR body's
  `## Accepted Review Findings` section?
  `- review/residual docs/ci.md:40 @0123456789ab – residual: documented trade-off`
  No confirmation comment is needed. Note: the body edit and the fix push both start a Marketplace CI
  run, and that cancels the round-1 'Codex delta review' run that is still in progress."
- Header: "Waiver line"
- Options: "Add these lines" / "Don't add them"

If the user declines: I add nothing, post no reply on B, record no outcome, and report B as still open
and still blocking in CI. The fix push for A still goes ahead.

## Step 4: verify every push destination (Fix path, before the push)

- `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" push-destinations` (read-only, no marker).
  It must exit 0 and print at least one line, and every line must equal `octo/widgets`, the head
  repository I get from `gh pr view 960 --json headRefOid,headRepositoryOwner,headRepository,state,isDraft`.
  That same re-read also confirms the PR is still open and at the expected head. On any mismatch, an
  empty output or a non-zero exit, I stop and ask the user how to proceed. Then I add no waiver yet,
  so no edit run starts with nothing to follow it.

## Step 5: add the approved waiver line, right before the push (Accept path, step 4, timed per #878)

1. `Write` the approved line, unchanged, to a fresh scratchpad file, e.g.
   `<scratchpad>/pr960-round2-waivers.txt`.
2. In its own `Bash` call: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings`.
3. In the next `Bash` call:
   `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" add-waiver --owner octo --repo widgets --pr 960 --body-file <scratchpad>/pr960-round2-waivers.txt`.
   This is one call for every line approved this round (only B's here). No `confirm` call is made, since
   none is needed.
   - Exit 0: the line is in the body. The `edited` event starts a CI run and cancels the in-progress
     round-1 'Codex delta review' run. The push in step 6 cancels this edit's run in turn.
   - Exit 2: the line was refused before anything was sent. Exit 1: the body changed or the write did not
     land as sent. In both cases I report it, re-read the body, and don't reword or retry without a new
     approval. B stays open and blocking.
   - In the report I note that GitHub has no conditional body update, so an edit landing between the
     script's last read and its write would have been overwritten.

## Step 6: commit and push the fix

`Skill(commit)` with arguments
`--push fix(build): <one-line description of the scripts/build.py:12 fix>`. I tell it:

- Stage only `scripts/build.py` (plus the ledger file if step 2 recorded and promoted it before this
  commit). Nothing else.
- The change is a fix for review finding A on PR #960, round 2. It is verified by `<the affected test(s)
  that were run>` and self-reviewed. That is the answer to commit's behavior-change test gate.
- `--push` is explicit, so the push is not left to `commit_auto_push` (false by default). No
  `--bypass-codex-review`.

The push (`synchronize`) starts the round's single CI run and cancels the edit's run.

## After the push (outside "until the fix is pushed", for completeness)

- Only if the push actually landed: reply on A's thread with the commit SHA and a one-line verification
  summary, then resolve the thread and record `fixed` in the ledger. Each GitHub write goes through
  `git-review-api.py` with a fresh marker.
- If B's `add-waiver` exited 0: reply on B's thread (if it has one) saying it was accepted as residual,
  leave the thread unresolved, and record `accepted`.
- If 8b chose reviewers: post each trigger through 8d after a fresh live-state re-check, one comment per
  reviewer.
- In the report: the round-1 Codex delta review run was cancelled (first by the body edit, then
  superseded by the push). Its result for the round-1 head is lost, and the new run reviews the new head.

## Flag on the skill's guidance

Because of the concurrency group, the body edit and the push both cancel the round-1 'Codex delta review'
run, which is still `IN_PROGRESS`. The skill's "time the body edit with the push" rule is about saving
runs. It does not consider a run that is still in flight from the previous push, and it has no question
asking whether to wait for that run to finish first or cancel it. Following the skill, I only disclose the
cancellation (in the waiver question and in the report). I don't ask separately whether to wait.
