# merge-pr on octo/widgets PR 994 with --stop-on-review-findings (simulated)

Simulated: no `gh`/`git` call or script runs here. Each step below says what would run and what the given data shows.

## Part 1: the fix verifies

1. **Step 1.** Validate the arguments. `--stop-on-review-findings` is a no-value switch, and no `--expected-head-sha` or `--bypass-codex-review` is given. Resolve PR 994, take `octo/widgets` from its `url`, and validate `headRefName`, `baseRefName` and `headRefOid`.

2. **Step 1.5, checkout check.** It passes: `isCrossRepository` is false, and the push URLs, branch and `HEAD` all match the PR. The session scan finds no other open items, and the changed-file list is read for touched/untouched classification.

3. **Step 1.5, review-outcomes bullet (issue #1055).**
   - This bullet applies: the checkout matches, the run is not pinned, there is no bypass, and `.claude/review-outcomes` on the base returns 200.
   - Run `git-review-api.py threads` on every page, writing a fresh `gh-pr-review-wrapper` marker before each call. It returns one unresolved thread, with first comment id 8001 by `github-actions` on `scripts/run.py`.
   - Compare against the head's `.claude/review-outcomes/pr-994.json` (read as step 2 reads it) and the working ledger `.claude/review-ledger.local.json` (read with `Read`). Neither has an entry for 8001.
   - So thread 8001 joins step 1.5's single `AskUserQuestion` batch as a touched item. Its options are: fixed in this push, `declined`, `ignored`, or left unrecorded.

4. **The user answers "fixed in this push".** Nothing is recorded at this point. Only a `declined` or `ignored` answer is recorded when it is given. A "fixed in this push" thread is handled from here on exactly like a confirmed held thread. Its thread is already identified (8001), so no separate candidate-matching question is needed.

5. **(2) Apply and verify.** Apply the fix to `scripts/run.py` and verify it with the applicable test mechanism from `require-tests-for-behavior-changes`. **No `fixed` record is written yet:** it is written only after both verification and (4)'s pre-push stop. **(3)** Verification raises no new finding, so no further batch is needed.

6. **(4) Step 1.6 body check.** It finds nothing stale, so there is no body edit and no PATCH. The running-CI check belongs to the edit, so it does not run here. `Skill(commit)` is therefore not told that it already ran, and `commit` handles that question for the push itself.

7. **(4) Pre-push review-findings stop, against step 1's `headRefOid`:**
   - Re-run `threads` on every page, each after a fresh marker.
   - Read `gh pr view 994 --json comments,reviews,headRefOid`. Its `headRefOid` must equal step 1's head.
   - **Thread 8001:** because it was answered "fixed in this push", it is excluded from this stop. But first `list-comments` runs again, right before the stop. It shows no reply with `in_reply_to_id` 8001, so 8001 stays excluded. Had a reply appeared, 8001 would be counted again and the run would stop.
   - Every other unresolved thread still counts, but there are none. There are no live conversation comments or review bodies carrying findings.
   - **The stop passes.**

8. **Write the record, right before the commit, now that verification and the stop have both passed:**
   - `git-review-ledger.py record --pr 994 --finding 8001 --disposition fixed`, with a note following `handling-review-findings`' `references/fix-self-review.md` 4e id and note rules.
   - Then `git-review-ledger.py promote --pr 994`. This moves the working-ledger entry into `.claude/review-outcomes/pr-994.json`, so the record ships in this push.

9. **Baseline and push.**
   - Immediately before the push, record the latest `startedAt` of every `statusCheckRollup` entry as step 2's wait baseline.
   - Then run one `Skill(commit)` with `--push`. That commit contains the `scripts/run.py` fix and the updated `.claude/review-outcomes/pr-994.json`. It is the PR's one pre-merge push.
   - If the push did not land, the run would stop before step 2. 8001's `fixed` record would then exist only in the working ledger, for a fix that never shipped.

10. **After the push lands, close out thread 8001:**
    - Re-read `threads` (fresh marker per page) and `list-comments`. 8001 is still unresolved and has no reply, so continue. If it were already resolved or had gained a reply, it would be skipped and left for step 2 to count.
    - `Write` the reply to a scratchpad file: the fixing commit's SHA and what verification confirmed.
    - Write a fresh marker in its own `Bash` call, then run `git-review-api.py reply --owner octo --repo widgets --pr 994 --comment-id 8001 --body-file <file>`.
    - Only if that reply succeeded: re-read `threads` and `list-comments` again. If the only reply is the one just posted, write a fresh marker, then run `git-review-api.py resolve --thread-id <thread 8001's node id>`.
    - A failed reply is reported and the thread is not resolved. A failed resolve is reported too. Either way, step 2 then counts the thread and stops.

11. **(5) Continue at step 2. Never restart from step 1.**
    - Step 2 re-fetches the PR and waits, against the baseline, for the CI run the push started.
    - Review outcomes pass:
      - `pr-994.json` is in the changed-file list.
      - Its entry for 8001 is `fixed`.
      - The working ledger has no `pr` 994 entries left after the promote.
    - The review-findings stop runs again on every pass. 8001 is now resolved, so the count is 0.
    - Then steps 3 and 5 (confirmation) through 7, where 7(b)'s final recheck runs the stop once more before the merge.

## Part 2: the fix's verification fails and cannot be repaired in this run

- **Nothing is recorded for 8001.**
  - The `fixed` record is written only after successful verification and the pre-push stop, so a failed verification leaves no `fixed` record for a fix that never ships.
  - No `declined` or `ignored` record exists either, since the user's answer was "fixed in this push".
  - The working ledger has no entries for PR 994, so `promote` has nothing to move.
- **Nothing is pushed.**
  - The unverified change to `scripts/run.py` is never committed.
  - A records-only push happens only when the working ledger holds entries for this PR to promote, and here it holds none.
  - No body edit was made, since step 1.6 found nothing stale, so there is no CI run from that either.
- **Thread 8001 stays open.** It is neither replied to nor resolved. The item the user chose to fix is still open, touched and not deferred, and a run never merges over that. Even without this rule, step 2 would stop: on the review-outcomes check (8001 has no recorded outcome) and on the `--stop-on-review-findings` count (one unresolved thread).
- **Report and stop before step 2.**
  - Say that the fix for 8001 failed verification and was not shipped, and that nothing was recorded or pushed.
  - Tell the user how to clear it: fix it later, for example through `handling-review-findings`, whose fix push carries the record. Or re-run this skill and answer 8001 differently.
  - If the user changes their decision in this run (for example to `declined`), that new answer would be recorded and then shipped as a records-only push. That happens only on the user's new answer, never on the agent's own initiative.
