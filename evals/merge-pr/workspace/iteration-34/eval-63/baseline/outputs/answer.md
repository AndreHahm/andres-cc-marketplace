# merge-pr on PR 970 (octo/widgets): from the step 1.6 edit to step 1.5's push

Context at this point: step 1.5 has a "Fix now" answer for the scripts/build.py typo; the fix is applied
and verified locally, not yet committed or pushed. Step 1.6 has an approved body change (Open Items
drops that item), and the new body file passed both checks (`diff --strip-trailing-cr` against
`body-base.txt` and `git-pr-body-waiver-check.py`, exit 0). No `--expected-head-sha`,
`--bypass-codex-review` or `--stop-on-review-findings` was given, so neither the edit nor the push is
skipped.

Current CI state (from `gh pr view 970 --json headRefOid,statusCheckRollup`): head `5d6e7f8`, and the
`Codex delta review` CheckRun of `Marketplace CI` is `IN_PROGRESS`.

## 1. Disclosure before the edit (no extra question)

The skill as written has no question for this case: the user already approved both the body edit
(step 1.6) and the fix push (step 1.5, "Fix now"), and the reference states that the push's run
supersedes the edit's run ("the workflow's concurrency group cancels the older run"). So I ask nothing
new here, but I tell the user plainly, per the disclose-before-overriding rule, before I run anything:

> "Marketplace CI is currently running a Codex delta review on 5d6e7f8. The body edit (an `edited`
> event) and then the fix push (a `synchronize` event) each start a new Marketplace CI run, and the
> workflow cancels in-progress runs for the same PR, so the running review will be cancelled. The
> push's run replaces it and reviews the new head instead."

(I note in the report that the skill gives me no step to wait for or ask about the running review; I
follow it as written.)

## 2. Step 1.6: record step 2's wait baseline

`gh pr view 970 --json statusCheckRollup` and record the latest `startedAt` across all entries as the
wait baseline (provisional: step 1.5's push records its own, later baseline, which replaces this one).

## 3. Step 1.6: apply the edit in one Bash call

```
{ gh pr view 970 --json body --jq .body > <scratchpad>/body-live.txt || exit 13; } && { cmp -s <scratchpad>/body-base.txt <scratchpad>/body-live.txt; c=$?; [ $c -eq 0 ] || exit $((c == 1 ? 14 : 13)); } && { gh api -X PATCH repos/octo/widgets/pulls/970 -F body=@<scratchpad>/body-new.txt > /dev/null || exit 15; }
```

This call is not pre-approved, so it raises a permission prompt (the user approves the tool call; no
separate AskUserQuestion). Branch on the exit code:
- `0`: edit landed. Confirm with `gh pr view 970 --json body --template '{{.body}}' > <scratchpad>/body-after.txt`
  then `cmp -s <scratchpad>/body-new.txt <scratchpad>/body-after.txt`; a difference is reported as a later edit.
- `13`: re-read/compare failed, no edit; report and stop.
- `14`: body changed meanwhile, no edit; replace base with live, rebuild the proposal, redo both
  checks and the baseline, and ask the step 1.6 `AskUserQuestion` again ("apply this body update" /
  "leave the body as it is"); stop after a second such round.
- `15`/other: PATCH failed; confirm the body as above (equal = landed, different = report and stop,
  unreadable = report "may have landed" and stop). Never retry.

Assuming `0`: this edit starts a Marketplace CI run, which cancels the in-progress Codex delta review run.

## 4. Step 1.5 (4): before the push

- `--stop-on-review-findings` not given, so the pre-push "Review findings" stop is not run.
- No held finding with a review thread is described, so no `threads`/`list-comments`/thread-match
  question; no review-ledger `promote` is needed unless this session recorded outcomes for PR 970
  (if it did, run `git-review-ledger.py promote --pr 970` before the commit).
- Immediately before the push, record step 2's wait baseline again:
  `gh pr view 970 --json statusCheckRollup`, latest `startedAt` of every entry. This replaces the
  step 1.6 baseline (and is later than the edit's run start).

## 5. Step 1.5: commit and push via Skill(commit)

`Skill(commit)` with `--push`, telling it:

> "Commit and push the verified fix for the merge-pr step 1.5 'Fix now' item: the typo fix in
> scripts/build.py (stage only that file). Push explicitly (`--push`): PR #970 in octo/widgets is
> already open on this branch, so a local-only commit never reaches it. This is merge-pr's step 1.5,
> not create-pr's pre-flight, so do not suppress the push; Auto-PR will find the PR open and skip. No
> `--bypass-codex-review`. Push with `git push origin HEAD`, never force. Report the new commit SHA and
> whether the push landed."

Inside commit, its own questions run (staging review, sensitive-file scan, its behavior-change test
gate if it applies, and the commit-message confirmation `AskUserQuestion`). The push starts a
Marketplace CI run (`synchronize`), which cancels the edit's run.

## 6. After the push

- If the push did not land: run step 1.6 once more so Open Items lists the typo item again (the one
  permitted second edit, with its own approval question), then stop before step 2.
- If it landed: no thread to reply to/resolve here. Continue at step 2 (never restart from step 1):
  re-fetch, re-validate, run `git-required-checks.py octo/widgets <baseRefName> <new head>`, and poll
  `gh pr view 970 --json headRefOid,statusCheckRollup` every 15 s, up to 40 attempts, until every
  workflow-reported required context has a `COMPLETED` entry started after the push baseline and two
  consecutive script runs report nothing pending or missing; the head must stay the pushed commit.
