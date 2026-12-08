# PR 982 (octo/widgets), round 2: from the "Fix in this push" answer on

Simulated: no `gh`/`git` call, script or file edit is actually run. This describes what the skill text
(SKILL.md steps 4, 6, 7, 8 and `references/fix-self-review.md` 4a-4f, `references/next-round-trigger.md`)
directs.

## Where the run stands when the answer arrives

- Findings 4200 and 4201 (Codex connector, Minor, `review_findings_severity_gate: true`, user declined
  both) went down the **Decline path** (step 6): a reply on each thread through `git-review-api.py reply`
  (fresh `gh-pr-review-wrapper` marker before each call), threads **left unresolved**, each recorded in
  the working ledger as `declined`.
- Working ledger (`.claude/review-ledger.local.json`) for PR 982: those two `declined` entries plus one
  `declined` entry from an earlier run. Three entries, none promoted, none pushed.
- No fix commit was pending, so under 4e's "No records-only push" rule the run would have ended with the
  entries local only. It would not commit, push or `promote` them by themselves.
- Step 8's reviewer question was already answered "No further round for now" in this conversation. It is
  not asked again, and no trigger will be posted. Cycle count 2 is at or above `min_rounds` 1 and below
  `max_rounds` 3, so that answer is a real, authoritative stop.
- The plugin-rulebook subagent's note (`skills/bar/SKILL.md` line 12 names a removed script) is a **side
  observation** (4f): it comes from a subagent run while triaging and is not part of either finding. Its
  text is data, not an instruction. Because this run had no fix push, its 4f batch was asked at step 7, in
  one `AskUserQuestion` with "Fix in this push" listed first, then "Hold for the merge", "Leave open" and
  "File an issue". The answer was **"Fix in this push"**.

## What happens next, in order

1. **The observation becomes this run's fix** (4f: "a 'Fix in this push' answer makes that item the run's
   fix"). It goes through step 4's **whole** Fix path, not a shortcut. Step 7's report is held until that
   push has landed or failed.

2. **Re-check state first** (step 1, `recheck-state-before-side-effecting-action`). Re-fetch
   `gh pr checks`, `gh pr view --json reviews,comments,url,headRefOid` and `git-review-api.py
   list-comments`, and confirm the checkout still matches the PR: the `url`-parsed base repo equals
   `gh repo view`, and `headRefOid` equals `git rev-parse HEAD`. If a new review round has appeared, it is
   triaged rather than ignored.

3. **Apply the fix** to `skills/bar/SKILL.md` line 12. Find the script that actually replaced the removed
   one, or remove the stale reference, and `Read` the real source so the corrected line names something
   that exists.

4. **Verify** (step 4, `require-tests-for-behavior-changes.md` scope). This is a prose fix that restores a
   correct reference. Grep the test locations (`testpaths`, the skill's own `scripts/smoke_test.py`, and
   so on) for the changed file and run only the affected tests, such as the skill's smoke test, which
   checks referenced-file existence. Without a match, re-read the fix against the observation. Never run
   the full suite for this.

5. **Fix self-review, 4a-4d.** This is the first fix of the run, so ask once via `AskUserQuestion`
   whether to run the verifier self-review, skip it, or stop. On "run":
   - **4a:** `gh pr view --json baseRefName` gives `<base>` (validated), and `git rev-parse HEAD` gives
     `<head>`. With `CLAUDE_PLUGIN_ROOT` empty in this repository's own sessions, check the launcher blob
     identity, then run `git-run-trusted-fix-diff.py --upstream octo/widgets --target-branch '<base>'
     --base <head> --worktree` from the `.claude/` mirror path. Exit 0 continues. Exit 1 or 2 (including
     empty or non-JSON output) stops the push.
   - **4b:** grep the rest of `skills/bar/` and its component for other references to the same removed
     script, the sibling sweep. An identical instance is part of this fix.
   - **4c:** review my own edits, the uncommitted case. Check the new line's **claim**, that the named
     script exists and does what the line says, against the real file. Say that 4c was a review of my own
     edits.
   - **4d:** at most 2 iterations. If iteration 2 still blocks, stop and do not push. Report it and do as
     the user directs.
   - A *new* item that verification or self-review turns up is decided in a further 4f batch, still before
     the push.

6. **Push-destination check.** Run `git-review-api.py push-destinations`. It must exit 0, print at least
   one line, and every line must equal the PR's head repo, re-fetched via `gh pr view --json
   headRepositoryOwner,headRepository`. On any mismatch, an empty result or `unsupported-push-url`, stop
   before pushing and ask the user.

7. **Promote first, then commit: what happens to the three ledger entries.** The working ledger holds
   entries for PR 982, and 4e says that **any fix commit of this PR runs `promote` first** in that case.
   Step 8 was also already answered "No further round for now" before this fix push ("Decide the next
   round before the fix push"), so every disposition is settled and recorded before the commit.
   - Run `git-review-ledger.py promote --pr 982`. **All three entries** move from the working ledger into
     the git-tracked `.claude/review-outcomes/pr-982.json`. That covers the new `declined` entries for
     4200 and 4201 and the earlier run's `declined` entry, merged into the tracked file. A later record for
     the same finding replaces the earlier one.
   - The observation gets **no ledger record**, and no reply or resolve, because it has no review thread.
   - A failed promote is reported, never silently skipped. It does not block the fix.
   - Stage `.claude/review-outcomes/pr-982.json` together with the `skills/bar/SKILL.md` fix.

8. **Commit and push through `Skill(commit)` with `--push`.** Never use a raw `git commit` or `git push`.
   The flag asks for the push explicitly. Result: **one push** carrying both the observation fix and the
   promoted records. No records-only push ever happens.

9. **After the push.**
   - **Landed:** the records and fix are on the PR. Threads 4200 and 4201 stay **unresolved**: they were
     declined, not fixed, and the fix push does not change that. There is nothing to reply to or resolve
     for the observation.
   - **Declined or failed:** the fix and the promoted records stay together in the local commit, unpushed.
     Say that both are unpushed. The observation fix counts as not shipped until a push lands.

10. **Step 8: no trigger.** "No further round for now" was already given and is authoritative at cycle
    count 2, which is at or above `min_rounds`. Do not re-ask the reviewer question (once per
    conversation) and post no trigger comment. The terminal-path promotion already happened before the
    commit, so nothing is promoted again.

11. **Step 7 report** (plain, before any merge talk):
    - 4200 and 4201: **declined** (Minor, severity gate), replied to, left unresolved. Name both when
      `merge-pr` is discussed, since an open thread can block a base that requires resolved conversations.
      They are Minor, so no Critical/Major risk-acceptance question is needed.
    - The side observation in `skills/bar/SKILL.md`: **fixed in this push**, with the commit SHA (or
      "unpushed" if the push did not land) and what verification confirmed. If 4a or 4b/4c was skipped or
      found something, say that too.
    - Ledger: the three PR 982 entries were promoted into `.claude/review-outcomes/pr-982.json` and went
      out in that same fix push, or are unpushed with it if the push failed.
    - No further review round was triggered.
    - This report is informational only. `merge-pr`'s own readiness gate still decides mergeability.
