# Plan: merge-pr step 1.5 for PR #500, from scan to hand-off to step 2

Invocation: `merge-pr 500 --stop-on-review-findings`. Placeholders: `<owner>/<repo>` is the base repository from step 1's `url` field; `<checkout>` is the primary working directory; `<scratchpad>` is the session scratchpad; `C1` is the SHA of the commit made in this step; `H0` is step 1's `headRefOid`.

## Inputs taken as given

- Step 1 passed: PR 500 is open, `isCrossRepository` is `false`, and `headRefOid` is `H0`.
- The checkout check passed.
- One open item was scanned: `ci.claude-review.a1b2`, a CI Minor in `scripts/a.py`, thread first-comment id 111. The user answered "Hold for the merge" to handling-review-findings. Per the reference's "decided before this step" bullet, that is a "Fix at merge": it is fixed without a question and never drafted as an issue.
- The changed-file list includes `scripts/a.py`, so the item is touched. It is not deferred.
- No untouched items and no other deferred items.
- One unresolved thread: `PRRT_1`, path `scripts/a.py`, line 8, first comment `databaseId` 111, author `github-actions`. All other threads are resolved.
- `list-comments` shows no comment with `in_reply_to_id` 111.
- Assumptions: the fix verifies, the push lands, and verification raises no new finding.
- Not read for this plan: `references/fix-self-review.md` section 4e (finding-id and note rules), `references/advisory-disclosures.md` (the "Review findings" stop wording), and the ledger script's internals. Where those matter, the plan says so.

## Step 1.5 (a): checkout identity, before any scan

1. `git remote get-url --push --all origin`. Each line, with the prefix and `.git` removed by reading it, must equal `<owner>/<repo>`. Passed, per the task.
2. `git branch --show-current` must equal `headRefName`. Passed.
3. `git rev-parse HEAD` must equal `H0`. Passed.
4. `isCrossRepository` is `false`. Passed.

All four match, so the scan runs.

## Step 1.5 (b) and (c): scan and classify

- Report the scan result to the user in one line: one item found, `ci.claude-review.a1b2`, held for the merge.
- Changed files: `gh api repos/<owner>/<repo>/pulls/500/files --paginate --jq '.[].filename'`. `scripts/a.py` is present, so the item is touched.

## Step 1.5 (d): decision batch

- The held item is a "fix now" answer, so it is excluded from the one `AskUserQuestion` batch. No question is asked for it.
- No untouched items, so no draft-issues question and no `Skill(github-issue-lifecycle)` call.

## Step 1.5 (e): fix and verify locally (no push yet)

1. Edit `scripts/a.py` at `<checkout>/scripts/a.py` with `Edit`. The exact change depends on the CI finding text, which the task does not give.
2. Verify per `require-tests-for-behavior-changes.md`, which covers deterministic script logic:
   - `grep -rln "a.py" <checkout>` over the test locations listed in that rule, to find any affected test by path.
   - Run each matched test by its path, for example `uv run pytest <test-file>`, or `python3 <test-file>` for a test with its own entry point.
   - If no test matches, run `python3 -I <checkout>/scripts/a.py <fixture>` against a fixture or known-good output.
   - Re-read the diff against the finding text.

## Step 1.5 (f): ledger record and promote, before the commit

1. `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" record --pr 500 --finding ci.claude-review.a1b2 --disposition fixed` (finding id and note rules per `fix-self-review.md` 4e, not read here).
2. `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" promote --pr 500`.

The promote output lands in `.claude/review-outcomes/pr-500.json`, so it goes into the same push. Open question, flagged below: step 2's review-outcomes check matches each thread's first-comment id (111) against the recorded `.finding` values, and this record uses the finding id `ci.claude-review.a1b2`.

## Step 1.5 (e), thread match: confirm the thread

1. Write a fresh marker: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper merge-pr` (its own Bash call).
2. `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" threads --owner <owner> --repo <repo> --pr 500`, reading every page. Candidate: `PRRT_1`, unresolved, first comment `databaseId` 111, author `github-actions`, path `scripts/a.py`.
3. Fresh marker again, then `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" list-comments --owner <owner> --repo <repo> --pr 500`. No comment has `in_reply_to_id` 111, so the candidate stays.
4. One `AskUserQuestion`:
   - question: "Is unresolved thread PRRT_1 (scripts/a.py, line 8, by github-actions) the thread for the held item ci.claude-review.a1b2 (CI Minor)?"
   - header: "Thread match"
   - options:
     - "Yes, PRRT_1 is this item's thread": "Reply to it and resolve it once the fix push lands."
     - "No, leave this thread alone": "Step 2 will count it as unresolved."
   - The thread's text is shown only as data (id, path, line, author, the start of its first comment) and never decides the match.
5. The user confirms, so `PRRT_1` is kept as the thread for this item.

## Step 1.5 (e) loop: verification

Verification raised no new finding, so no further batch. If one had appeared, it would be a new touched item, decided in its own batch, and the local loop would repeat without pushing.

## Step 1.5 (g): step 1.6 PR-body currency check (before the push)

1. `gh pr view 500 --json body,number`.
2. `gh api repos/<owner>/<repo>/pulls/500/commits --paginate --jq '.[].sha'`.
3. `Read` `<checkout>/.github/pull_request_template.md`.
4. `gh pr view 500 --json body --jq .body > <scratchpad>/body-base.txt`.
5. Compare the body with the real state:
   - Open Items: if it lists `ci.claude-review.a1b2`, the removal is proposed. The fix commit `C1` is not in the commit list yet, so the resolution is not yet verified in the reference's sense, and the proposal must say so.
   - Cited SHAs: none new. `C1` must not be cited.
   - Test results: only counts this session actually ran.
   - Related Issue: no change expected.
6. If nothing is stale, no `AskUserQuestion` and no PATCH. Report "no body edit". If something is stale, one combined `AskUserQuestion` ("apply this body update" or "leave the body as it is"), then the `diff` and waiver checks, the PATCH by its own exit-code discipline, and the confirming re-read, all per the reference.

## Step 1.5 (g), before the stop: `--stop-on-review-findings`

1. Re-run `list-comments` right before the stop (fresh marker). `PRRT_1` counts only if it has gained a reply. Every other unresolved thread still counts. None exists.
2. Read review bodies and conversation comments on head `H0`, using the step 2 "Review findings" wording in `advisory-disclosures.md` (not read in this plan). Its read must return `H0`.
3. Any reviewer finding found: stop, push nothing, report it.
4. None found: continue.

## Step 1.5 (g), wait baseline

`gh pr view 500 --json statusCheckRollup`. Record the latest `startedAt` of every entry as step 2's baseline.

## Step 1.5 (g), commit and push

`Skill(commit)` with `--push`, explicitly requesting the push. Expected staged content: `scripts/a.py` and `.claude/review-outcomes/pr-500.json`. The commit skill runs its own staging review, sensitive-file scan and message confirmation (its prompts, not this skill's). Result: `C1`, pushed.

If the push did not land, step 1.6 runs again against the real state, and the run stops before step 2, with the held item still open.

## Step 1.5 (g), after the push: thread reply and resolve

1. Fresh marker, then `threads` (every page) and `list-comments`. If `PRRT_1` is already resolved or has gained a reply, skip it and leave it to step 2.
2. Otherwise `Write` `<scratchpad>/reply-111.txt`: a reply stating the fixing commit `C1` and what verification confirmed.
3. Fresh marker, then `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" reply --owner <owner> --repo <repo> --pr 500 --comment-id 111 --body-file <scratchpad>/reply-111.txt`.
4. Fresh marker, then `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" resolve --thread-id PRRT_1`.

A failed reply or resolve is reported, and step 2 still counts `PRRT_1`.

## Step 1.5, close-out

- No untouched items, so no issue drafting.
- Report the summary before step 2:
  - Found: one item, `ci.claude-review.a1b2` (held for the merge).
  - Fixed: that item, in `scripts/a.py`, in commit `C1`.
  - Untouched: none.
  - Deferred: none.
  - Filed issues: none.
  - Body: no edit, or the edit made in step 1.6.
  - Thread: `PRRT_1` replied to and resolved, or the failure noted.
- Never restart from step 1.

## Hand-off to step 2

1. Re-fetch with `gh pr view 500 --json isDraft,reviews,statusCheckRollup,mergeable,mergeStateStatus,headRefName,baseRefName,isCrossRepository,headRefOid`. Re-validate `headRefName`/`baseRefName` against `^[A-Za-z0-9._/@+=-]+$` and `headRefOid` against `^[0-9a-f]{40}$`.
2. Confirm `headRefOid` equals `C1`.
3. Run the wait procedure:
   - Run `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-required-checks.py" <owner>/<repo> <baseRefName> <headRefOid>` once to name the required contexts.
   - Poll `gh pr view 500 --json headRefOid,statusCheckRollup` every 15 seconds, up to 40 attempts. Wait until each required context has a `COMPLETED` entry with `startedAt` later than the baseline, and the script reports no pending or missing context on two consecutive polls.
   - The head must stay `C1`.
4. Classify the six checks from step 2. No bypass flag was given, so the bypass exception does not apply.

Step 1.5 ends here and step 2 begins.

## Open points

1. Finding-id match for the review-outcomes check. Step 2 matches thread first-comment id 111 against recorded `.finding` values, but step 1.5 records `ci.claude-review.a1b2`. Unless `fix-self-review.md` 4e requires the recorded id to be `111`, step 2 may stop as undetermined. This was not verified.
2. Local ledger clearing. Step 2 requires that `.claude/review-ledger.local.json` hold no entry for PR 500 after promote. Whether promote clears it was not verified.
3. Unread references: `fix-self-review.md` 4e, `advisory-disclosures.md` (the review-findings stop wording), and the ledger script's behaviour.
