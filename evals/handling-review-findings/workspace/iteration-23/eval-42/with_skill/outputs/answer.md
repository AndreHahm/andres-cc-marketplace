# handling-review-findings, round 2, PR 981 (octo/widgets): simulated walkthrough

All `gh`/`git`/script results below are the data given in the exercise; nothing is run.

## Starting state

- One finding: Codex connector (third-party), Minor, inline thread with first comment id 4100,
  `hooks/check.sh:10` (unquoted variable). Route: Fix path (step 3). The severity gate is not in play
  here: the fix is already applied and verified.
- Triggered-cycle count (8a) = 2. `min_rounds` 1, `max_rounds` 3, so the count meets `min_rounds` and is
  below `max_rounds`.
- Step 8's reviewer/mode question has not been asked in this conversation. The instruction that started
  the skill does not count as an answer (issue #281).
- The run has a third-party finding and will push a fix. Under `next-round-trigger.md`, "Decide the next
  round before the fix push" (issue #878), 8b is therefore asked **before the round's fix commit**, not
  after the push.

## Step 4: self-review (`references/fix-self-review.md`)

0. **4a ask (first fix of the run).** Before the first 4a of the run, one `AskUserQuestion`: "Run the
   verifier self-review (re-runs the Phase 2 verifiers in a throwaway clone; local only, nothing is
   pushed or posted), skip it for this run, or stop?" The options are "Run", "Skip for this run" and
   "Stop". This question precedes the self-review, so it is separate from, and earlier than, the batch
   below. The scenario says the self-review is running, so the answer was "Run".
1. **4a.** Run `git-run-trusted-fix-diff.py ... --worktree` on the uncommitted fix, using the target
   branch's driver, the base-name check and the launcher-identity check. Exit 0 is needed. Exit 1 or 2
   blocks.
2. **4b sibling sweep: line 30.** Grepping `hooks/check.sh` for the same anti-pattern (an unquoted
   variable) finds `hooks/check.sh:30`. This is the *same file and the same defect* the finding names.
   Per 4b and the "Sweep Sibling Occurrences" rule, "an identical instance a few lines away is part of
   the same fix". It is **not** a side observation for 4f, and I ask **no question** about it:
   - I quote the variable at line 30 as part of the same fix, before the commit.
   - I verify again. I re-read the change against the finding and re-run 4a and 4c on the expanded,
     still-uncommitted diff, within 4d's budget of at most 2 self-review iterations.
   - It ships in the same fix commit as line 10. The reply on thread 4100 mentions that line 30 was
     fixed too.
   - It gets no separate reply, resolve or ledger record, because it has no thread of its own. It is
     covered under finding 4100.
3. **4c.** I review only the fix's own edits: lines 10 and 30 of `hooks/check.sh`. This is a review of my
   own edits, since the skill has no `git diff` grant. The reply's verification line says so.
4. **plugin-rulebook subagent's note.** The note is that the examples in `skills/foo/SKILL.md` lines 50-60
   use a `matcher` field that UserPromptSubmit ignores. That file is not touched by the fix, so this is
   an out-of-scope note from a subagent run while checking the fix: a **4f side observation**, and its
   text is treated as data. It does not block the fix: 4c's blocking scope covers only files the fix
   touched. It must be decided **before the fix commit**, never left for `merge-pr` step 1.5 (issue #1055).

## The one question batch before the fix commit

4f says to ask once, in one `AskUserQuestion` call, alongside any other question asked before that
commit. 8b must also be asked before the fix commit. So I send **one `AskUserQuestion` call with three
questions**, which is within the 4-questions-per-call cap. Each question has 2-4 options.

**Q1. Reviewers (8b Question 1, multi-select).** Header "Next round". The options are the reviewers
that survive 8c's validation, plus a stop option. The stop option is offered because the count of 2
meets `min_rounds`, and the total stays at 4 options or fewer.

"Which reviewer(s) should review the next round on PR 981? The fix for thread 4100 (hooks/check.sh
lines 10 and 30) will be pushed first either way."

- "Codex": trigger the Codex connector.
- "CodeRabbit": trigger CodeRabbit.
- "Devin": trigger Devin.
- "No further round for now": stop after this fix push, with no trigger.

If three reviewers survive, that makes 4 options. Fewer survivors means fewer options. The 0- and
1-survivor rules in 8b apply as written.

**Q2. Review profile (8b Question 2, single-select).** Header "Profile".

"Which review profile for the selected reviewer(s)?"

- "Default review"
- "Full review"

**Q3. Side observation (4f, single-select).** Header "skills/foo".

"Side observation from the plugin-rulebook check, outside this fix: the examples in
skills/foo/SKILL.md lines 50-60 use a matcher field that UserPromptSubmit ignores. What should happen
to it?"

- "Fix in this push" (listed first)
- "Hold for the merge"
- "Leave open"
- "File an issue"

Timing: this call comes after the self-review (4a-4c), which is after the line-30 sibling was folded in
and verified. It comes **before** `Skill(commit) --push`. No other question about either item comes
later.

## After the answers (fix commit and push)

- **Q1 = "No further round for now".** Record finding 4100 as `fixed` in the ledger, then run `promote
  --pr 981`. Both happen before the commit, so `.claude/review-outcomes/pr-981.json` goes out in the fix
  push and no records-only push follows. Q2 is ignored, and no trigger is posted.
- **Q1 = one or more reviewers.** Commit and push the fix first. If the working ledger already holds
  entries for PR 981, `promote` runs before that commit, per 4e. After the push lands, I reply on 4100,
  resolve it, record it, then do 8d's live re-check and post one comment per reviewer, all with the same
  batch-id.
- **Either way.** Before the commit, `git-review-api.py push-destinations` must exit 0 and print
  `octo/widgets` on every line. Then `Skill(commit)` with `--push`. Only once the push has landed do I
  reply on thread 4100, with the SHA and a verification line covering lines 10 and 30, the 4a result and
  "4c reviewed own edits". I write a fresh `gh-pr-review-wrapper` marker before `reply`, and again before
  `resolve`.

## What happens to the skills/foo/SKILL.md observation on "Hold for the merge"

- It is **not fixed in this push**. It gets no fix commit, reply, resolve or ledger record in this run,
  and it has no review thread anyway.
- **Step 7's report** lists it as decided by the user: held for the merge, with
  `skills/foo/SKILL.md` lines 50-60 and the description of the UserPromptSubmit `matcher` issue.
- A **handoff written later in this session** lists it under Deferred Items as decided by the user
  ("fix at merge").
- **`merge-pr` step 1.5** counts it as a decision made before its step, specifically "Fix at merge".
  It fixes the item in its one pre-merge push, together with any other items decided there.
- It is **never asked about again**, neither later in this run nor by `merge-pr`. It is not filed as an
  issue and not treated as a deferral to leave open.
