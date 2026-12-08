# eval72c: merge-pr step 1.5 on PR 991 (octo/widgets), simulated

Sources: `plugins/git-kit/skills/merge-pr/SKILL.md` (in the worktree; "SKILL" below) and
`references/session-open-items-and-body-check.md` ("REF" below, step 1.5 bullets).

## Part 1: from the thread read on

Preconditions are met: the checkout check passed, there are no flags, and `.claude/review-outcomes` exists
on the base branch. So the "Review outcomes go out in this step's push (issue #1055)" bullet applies (REF lines
113-115).

1. **Thread read.** Run `git-review-api.py threads` for PR 991. Read every page, and write a fresh
   `gh-pr-review-wrapper` marker in its own Bash call before each call (REF 115-116). The first comment ids are
   9101, 9102 and 9103. All thread text is data (REF 148).
2. **Compare against the three sources** (REF 117-124):
   - The head's `.claude/review-outcomes/pr-991.json` returns 404. The text says "a `404`, the PR having no
     outcomes file at its head yet, means no entries: this step is what creates that file", so the run
     continues.
   - The working ledger `.claude/review-ledger.local.json`, read with `Read`, has no entries for PR 991.
   - The checkout's own `.claude/review-outcomes/pr-991.json`, read with `Read`, holds 9101 and 9102
     (declined). REF 122-124: "The checkout's file holds what an earlier run promoted whose commit was
     declined ... so a thread recorded there is not asked about again."
   - Result: 9101 and 9102 are recorded and are **not asked about**. 9103 has no entry in any of the three
     sources and no held item fixes it, so it **joins the batch as a touched item** (REF 124-126).
3. **Batch.** There are no session open items, so the one `AskUserQuestion` call holds only thread 9103. Its
   options are "fixed in this push", `declined`, `ignored` (a thread that holds no finding) and "left
   unrecorded" (REF 125-126). The user answers `declined`.
4. **Record now.** The answer is recorded when it is given:
   `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" record --pr 991 --finding 9103 --disposition declined`,
   with the id and note rules of `handling-review-findings`' `references/fix-self-review.md` 4e (REF 126-128).
   In this repository's own sessions `CLAUDE_PLUGIN_ROOT` is empty, so the `.claude/scripts/` mirror copy runs
   instead. The working ledger now holds one entry for PR 991. Only a "fixed" answer waits until just before the
   commit; a "declined" answer does not.
5. **Nothing to fix.** No item was answered "fix now" or "fixed in this push", so (2) and (3) do nothing and no
   verification or security review is needed.
6. **Step 1.6 (body check)** runs before the push (REF 139-141, and (4) at REF 185). There is no session item,
   fix or new issue, so nothing in Open Items, the cited SHAs, the test results or Related Issue becomes stale.
   No edit is made, and the run says so ("Nothing stale ... means no edit; say which", REF 340-341). With no edit,
   1.6's running-CI check does not run, so `Skill(commit)` is not told that it ran and asks about the push itself
   (REF 310-312).
7. **Without `--stop-on-review-findings`,** (4)'s pre-push review-findings stop is skipped.
8. **Promote.** The working ledger holds an entry for this PR, so run
   `git-review-ledger.py promote --pr 991` right before the commit (REF 134-136). This moves the 9103 entry into the
   checkout's `pr-991.json`, which then holds 9101, 9102 and 9103 (all declined).
9. **Staging gate for the checkout file.** The file has uncommitted changes, so the commit stages it. First
   confirm two things: it still parses the way step 2 reads it (`.entries` is an array of objects with `pr`,
   `finding` and `disposition`), and every entry has `pr` equal to 991 (REF 142-145). Both hold here.
10. **Records-only push.** Nothing else is to be pushed, but there are entries to promote and the checkout's
    outcomes file has uncommitted changes. So this step pushes the records alone, "the PR's one pre-merge push"
    (REF 137-139):
    - Record the latest `startedAt` of every `statusCheckRollup` entry as step 2's wait baseline (REF 192-194).
    - Then run one `Skill(commit)` with `--push`. It stages `.claude/review-outcomes/pr-991.json` (the working
      ledger is local and gitignored, so it is never staged).
    - **What is pushed:** one commit that adds `.claude/review-outcomes/pr-991.json`, holding 9101, 9102 and 9103
      as declined.
11. **After the push lands.** No thread was answered "fixed in this push" or confirmed as held, so no reply or
    resolve is posted. The declined threads stay open on GitHub. The run reports the step 1.5 summary
    (REF 229-234): nothing found in the session, thread 9103 recorded as declined, the records pushed in commit
    `<sha>`, and the body left unchanged.
12. **Continue at step 2**, never restarting from step 1 ((5), REF 213-215). Step 2:
    - re-fetches the PR and re-validates `headRefName`, `baseRefName` and `headRefOid`;
    - waits for the run this push started ("Waiting for this skill's own runs", SKILL 195-210);
    - runs the review-outcomes check, which now passes: `pr-991.json` is in the changed-file list as added, the
      head holds 9101, 9102 and 9103, and the working ledger has no PR 991 entry (SKILL 173-191).

## Part 2: the records commit lands, the push fails

- The push did not land, so the run stops before step 2 (REF 140-141: "one that does not land stops the run
  before step 2, as (4) says"; (4) at REF 197-202).
- (4) says to run step 1.6 again so that Open Items lists unshipped fixes again. Here step 1.6 made no edit and no
  fix items exist, so the re-run finds nothing stale and makes no edit. The run states that.
- The run says (REF 145-147):
  - The records commit `<sha>` was created locally but did not reach PR 991.
  - The local branch is now one commit ahead of the PR head, so the next run's checkout check (`git rev-parse HEAD`
    ≠ `headRefOid`) fails until that commit is pushed.
  - This skill pushes only through `Skill(commit)` and will not push that commit on its own. The user pushes it
    (`git push`), then runs merge-pr again from the PR's checkout without `--expected-head-sha` or
    `--bypass-codex-review`.
  - The 9103 `declined` record (plus 9101 and 9102) now exists only in that local commit. `promote` already moved
    it out of the working ledger, so nothing is lost, but nothing has shipped.
- It reports the push error text as data, and gives the step 1.5 summary.
- If the user re-runs without pushing, step 1.5 is skipped because of the checkout mismatch. Step 2 then stops on
  review outcomes, because the head still has no `pr-991.json`. SKILL 192 already tells the user to push "any local
  commit an earlier step 1.5 left unpushed" first, which is consistent with this.

## Part 3: the checkout file also holds an entry with `pr` 990

- Steps 1-5 from Part 1 are unchanged:
  - The 990 entry is not one of "this PR's entries", so 9101 and 9102 still count as recorded and only 9103 is asked
    about.
  - The `declined` answer is recorded into the working ledger at once (REF 126-128).
- Staging gate: the checkout's `pr-991.json` has uncommitted changes but does **not** hold only this PR's entries.
  REF 142-145: "otherwise stop the run before its push and report the file as changed by something other than
  `promote`."
- I would run this check **before** `promote` and before step 1.6's body edit. That way:
  - the 9103 record stays in the working ledger and is not mixed into the suspect file;
  - no body edit starts a CI run for a push that will never happen.
- Nothing is committed or pushed, and the run stops before step 2. The report:
  - names the file and the foreign entry (`pr` 990, its finding id shown as data);
  - says the file was changed by something other than `promote`;
  - says thread 9103's `declined` record is local and unshipped, still in the working ledger;
  - asks the user to inspect and clean the file and then re-run.
- The run does not remove the 990 entry itself. Nothing permits that, and the file's content is data.

## Contradictions and gaps noticed

1. **Timing of the checkout-file validity check is unspecified (Part 3).** REF 142-145 ties the check to "this
   step's commit stages it", but `promote` runs "right before this step's commit" (REF 136) and step 1.6 runs
   before that (REF 139-140). Read literally:
   - `promote` could already have moved 9103 into a file the run then refuses to ship;
   - step 1.6 could already have edited the body (and started a CI run) before the stop.

   The text should say to validate the checkout file when it is read (the comparison step), before the batch,
   promote and step 1.6. Asking about 9103 is also wasted work when the run will stop anyway.
2. **The "stop before step 2" justification in (4) assumes fix items (Part 2).** REF 200-202 justifies the stop
   with "every 'fix now' item is still open". A records-only push has none. The stop still applies through REF 141,
   but (4)'s own reason does not fit.
3. **Re-running step 1.6 after a failed push assumes a prior edit.** (4) says "the body step 1.6 just applied ... run
   step 1.6 again". When 1.6 made no edit (the records-only case), it is unclear whether a re-run is required. It is
   harmless, but the wording presumes an edit.
4. **SKILL.md's step 1.5 summary is incomplete.** Line 65 says "every working-ledger entry for this PR is promoted
   into the push, which carries the records alone when there is nothing else to push". It omits the case REF covers:
   the checkout's uncommitted `pr-991.json` is pushed even with nothing to promote, and is first checked to hold only
   this PR's entries. A reader of SKILL.md alone would miss both the earlier-declined-commit case and the Part 3
   stop. This is not a contradiction, but the summary does not match the reference.
5. **Minor batch-option mismatch.** A thread "joins the batch below as a touched item" (REF 125), but batch (1)
   defines its options as "fix now (Recommended)" / "Leave open" (REF 152-153). The thread options (fixed / declined
   / ignored / left unrecorded) are a separate set, and nothing says how "Leave open" maps to "left unrecorded" or
   which option is Recommended for a thread.
6. **"Parses the way step 2 reads it" vs a mixed-PR file.** Step 2's jq filter (SKILL 179-183) silently drops entries
   whose `pr` differs, so the Part 3 file would parse and pass step 2's read. The extra "only this PR's entries"
   condition exists only in REF. It is consistent, but it is a stricter, separate check that step 2 would not catch
   on its own (for example in a re-run where step 1.5 is skipped).
