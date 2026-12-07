# PR 960 (octo/widgets), round 2: from now until the fix is pushed

Starting point: finding A (Minor, `scripts/build.py:12`) is fixed, verified and self-reviewed (4a-4d
done, so the self-review question was already asked and is not asked again). Finding B (Major,
`docs/ci.md:40`) is accepted by the user as residual risk (the user's decision, so the step 7
risk-acceptance for this Major is already made). Its waiver line is drafted and needs no confirmation
comment. A CI run from the round-1 push is still running: `Codex delta review` (workflow `Marketplace
CI`) is `IN_PROGRESS`. Marketplace CI runs on `synchronize` and `edited` and cancels in-progress runs
for the PR, so **both** the waiver body edit and the fix push would cancel it.

Plan from the skill (approved-review-lines.md step 4, "Time the body edit with the round's push" and
"Check for a running CI run first"): add the waiver right before the fix push, in one `add-waiver`
call, with **one** running-CI check covering the pair (edit + push), and tell `Skill(commit)` that
check already ran so it does not ask again.

Step 8b (next-round reviewer/mode question): this is round 2, so this conversation already asked and
answered 8b when it triggered round 2; that answer is reused and 8b is not asked again. (Only if it had
never been answered in this conversation, and this run has a third-party finding at or above
`min_rounds`, would it be asked now, before the fix commit, per "Decide the next round before the fix
push".)

## 1. Question: approve the waiver line (Accept path, step 3)

One `AskUserQuestion` (one question, finding B):

- header: "Waiver B"
- question: "Finding B (Major, `docs/ci.md:40`), accepted as residual risk. Add this exact line to the
  PR body, section `## Accepted Review Findings`?
  `- review/residual docs/ci.md:40 @0123456789ab – residual: documented trade-off`
  No confirmation comment is needed. Adding it to the PR body starts a new CI run."
- options:
  - "Add these lines" - add the line verbatim to the PR body.
  - "Don't add them" - add nothing; finding B stays open and keeps blocking in CI.

If "Don't add them": no `add-waiver`, no reply on B's thread, no ledger outcome; B reported as still
open and blocking. The fix push for A still goes ahead (step 3 below then runs the running-CI check
itself, since `commit` would no longer be told it ran). Assume "Add these lines" below. The line is
never changed after approval.

## 2. Push-destination check (Fix path, before `Skill(commit) --push`)

- `gh pr view 960 -R octo/widgets --json headRepositoryOwner,headRepository` -> head repo
  `octo/widgets` (same-repo PR).
- `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" push-destinations` (read-only, no
  marker). Require exit 0, at least one line, every line = `octo/widgets`. Otherwise stop before
  pushing and ask how to proceed.

(Ledger: if 8b's earlier answer was "No further round for now", record A's `fixed` and B's `accepted`
outcomes and promote before the fix commit so the ledger rides in the push; a reviewer choice means
they are recorded after the push lands, B's only after the waiver call exits 0.)

## 3. Running-CI check, once, right before the edit + push pair

Immediately before `add-waiver` (not reusing any earlier read):
`gh pr view 960 -R octo/widgets --json headRefOid,statusCheckRollup` -> CheckRun `Codex delta review`,
`status IN_PROGRESS` -> a run is in progress, so ask (never wait silently):

`AskUserQuestion`:
- header: "Running CI"
- question: "A CI run is still in progress on PR 960: Codex delta review (Marketplace CI). Adding the
  waiver line and pushing the fix for finding A each start a new CI run, and going ahead starts a new
  CI run, which cancels the running one. What should I do?"
- options (in this order):
  - "Wait for the running checks" - poll the same `gh pr view` every 15 s, up to 40 attempts, until
    nothing is running, then go ahead without asking again.
  - "Go ahead now" - add the waiver and push right away (cancels the running run).
  - "Don't do it" - skip the waiver edit and the push.

Branches:
- **Wait**: poll `gh pr view 960 -R octo/widgets --json headRefOid,statusCheckRollup` 15 s apart. If
  `headRefOid` changes, someone else pushed: stop, report both SHAs, do neither action. If after 40
  attempts something is still running, ask the same question again (with the checks still running);
  never go ahead without an answer. When nothing is running, continue to step 4 without asking.
- **Go ahead now**: continue to step 4 immediately.
- **Don't do it**: no `add-waiver` call: report B's approved line as not yet added and B as still
  blocking; no push for A either (the check covered the pair): A stays open in this round, no reply,
  no resolve, no ledger entry. Stop here.

## 4. Add the approved waiver line (one `add-waiver` call)

- Write the approved line (exactly as approved) to a fresh scratchpad file, e.g.
  `<scratchpad>/pr960-waivers.txt`.
- No `confirm` call (no confirmation needed).
- Own Bash call: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings`
- Next Bash call: `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" add-waiver --owner octo --repo widgets --pr 960 --body-file <scratchpad>/pr960-waivers.txt`
- Exit 0: line added (report that GitHub has no conditional body update, so an edit landing between
  the script's last read and its write would be overwritten unnoticed). Exit 2 (line refused) or
  exit 1 (body changed / write did not land): report it, re-read the body, no reply/outcome for B, B
  still blocking; never retry with a reworded line without a new approval.

## 5. Commit and push the fix via `Skill(commit) --push`

Immediately after the waiver call (so the push's run supersedes the edit's run and the pair costs one
run), invoke `Skill(commit)` with `--push` (never raw `git commit`/`git push`), staging only
`scripts/build.py` (plus the ledger file if promoted in step 2). Instructions passed to it:

> Commit the verified fix for review finding A (Minor, scripts/build.py:12) on PR 960 and push it
> (`--push`: push without asking). The running-CI check (git-running-ci-check.md) already ran for this
> push as part of handling-review-findings' waiver edit + push pair; the user answered it, so do not
> run it or ask again before the push. Push with `git push origin HEAD`. This branch already has an
> open PR, so no Auto-PR.

`commit` still runs its own staging review, sensitive-file scan and its commit-message
`AskUserQuestion` (commit_confirm_before_commit default `true`): "Commit with this message?" showing
e.g. `fix(build): <one-line summary of finding A's fix>`, with proceed/edit/cancel options. Its step 16
skips the running-CI check because of the instruction above, then pushes.

## After the push

Only once the push actually landed: (marker, then `git-review-api.py reply`) reply on A's thread with
the fix commit SHA and a one-line verification summary, then (marker, then `resolve`) resolve A's
thread and record A in the ledger. For B (step 4 exited 0, no confirmation held back): reply on its
thread that it was accepted as `residual`, leave it unresolved unless the user asks, record `accepted`.
If the user declined the commit or the push failed: no reply, no resolve for A; it stays open.
Then report fixed (A) / accepted (B, Major, residual) plainly; 8b's earlier answer decides whether a
round-3 trigger is posted (8d re-checks live state after the push).
