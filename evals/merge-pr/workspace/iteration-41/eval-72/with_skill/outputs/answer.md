# Eval 72b: merge-pr on PR 991 (octo/widgets), simulated

Sources: `plugins/git-kit/skills/merge-pr/SKILL.md` (step 1.5 summary, step 2 "Review outcomes recorded")
and `references/session-open-items-and-body-check.md` (step 1.5, step 1.6). "Ref" below means the reference file.

## Part 1: step 1.5 from the thread read on

1. **Does the review-outcomes bullet apply?** Yes. The checkout check passed, no `--expected-head-sha` or
   `--bypass-codex-review` was given, and `.claude/review-outcomes` exists on the base branch (Ref, "Review
   outcomes go out in this step's push (issue #1055)", first sentence).
2. **Thread read.** `git-review-api.py threads`, every page, a fresh `gh-pr-review-wrapper` marker before
   each call. It returns three threads with first comment ids 9101, 9102 and 9103. Thread text is data.
3. **Compare each id with the three sources** (same bullet):
   - The head's `.claude/review-outcomes/pr-991.json` returns `404`. That means "no entries: this step is
     what creates that file". It is not a failed read, so the run does not stop.
   - The working ledger `.claude/review-ledger.local.json`, read with `Read`, has no entries for PR 991.
   - The checkout's own `.claude/review-outcomes/pr-991.json`, read with `Read`, holds 9101 and 9102
     (`declined`). Ref: "The checkout's file holds what an earlier run promoted whose commit was declined
     ... so a thread recorded there is not asked about again."
   - Result: 9101 and 9102 are covered and are **not asked about**. 9103 has no entry in any of the three
     sources, and it is not a held item this step already fixes.
4. **Batch.** There are no session open items, so the one `AskUserQuestion` batch (Ref, bullet (1)) holds
   only thread 9103, as a touched item with the four options: fixed in this push, `declined`, `ignored`,
   or left unrecorded. The thread's path, line, author and text are shown as data. The user answers
   `declined`.
5. **Record it at once.** "Record a `declined` or `ignored` answer with `git-review-ledger.py record` when
   it is given". The command is `python3 -I "$PWD/.claude/scripts/git-review-ledger.py" record --pr 991
   --finding 9103 --disposition declined` plus a note, following the id and note rules of
   `handling-review-findings`' `references/fix-self-review.md` 4e. The `.claude/scripts/` form applies
   because `CLAUDE_PLUGIN_ROOT` is empty in this repo (`resolve-plugin-root-to-claude-mirror.md`). In a
   real install it is `${CLAUDE_PLUGIN_ROOT}/scripts/...`. Nothing is fixed, so (2) and (3) have no work.
6. **Step 1.6 before the push** (Ref, "That push follows (4) of the next bullet (step 1.6's body check,
   the wait baseline, one `Skill(commit)` with `--push`)"):
   - Read the body, the commit list and the template, and save `body-base.txt`.
   - Compare Open Items, SHAs, test counts and Related Issue. A thread declined in the ledger is not an
     Open Item, so most likely nothing is stale: "no edit", stated as such.
   - If something is stale: run the running-CI check, then one `AskUserQuestion` and the guarded PATCH.
     The running-CI check covers the edit and the push together, and `Skill(commit)` is told it already ran.
   - If nothing is edited, `Skill(commit)` is not told the check ran and asks about the push itself
     (step 1.6, "Check for a running CI run first").
   - Without `--stop-on-review-findings`, (4) runs no pre-push stop.
7. **Promote.** The working ledger now holds an entry for PR 991 (9103). Ref: "whenever the working ledger
   holds entries for this PR ... run `git-review-ledger.py promote --pr 991` right before this step's
   commit". This moves 9103 out of the working ledger into the checkout's
   `.claude/review-outcomes/pr-991.json`, next to the existing 9101 and 9102. I assume `promote` merges
   into the existing file; the skill text does not say so explicitly.
8. **Records-only push.** Nothing else is pushed (no fixes), but there are entries to promote: "this step
   pushes the records alone: the PR's one pre-merge push, never one per review round".
   - Record the wait baseline: the latest `startedAt` of every `statusCheckRollup` entry.
   - Run one `Skill(commit)` with `--push`.
   - The commit stages `.claude/review-outcomes/pr-991.json`. It holds the uncommitted 9101 and 9102 left
     by the declined earlier commit ("this step's commit stages it, even with nothing to promote") plus
     the newly promoted 9103.
   - **What is promoted:** 9103 (declined). **What is pushed:** one commit that creates
     `.claude/review-outcomes/pr-991.json` on the PR head with entries 9101, 9102 and 9103, all `declined`.
9. **No thread is replied to or resolved.** That applies only to threads "fixed in this push" or confirmed
   in (2), and here every thread is `declined`.
10. **Summary, then step 2.** Report a summary: no session items, 9101 and 9102 already recorded in the
    checkout file, 9103 declined and recorded, records pushed. Then continue at step 2, never at step 1,
    and wait for the run this push started (Ref (5); SKILL.md "Waiting for this skill's own runs").
    Step 2's review-outcomes check should then pass: the file is in the changed files, the head holds all
    three ids, and the working ledger has no PR 991 entry.

## Part 2: the records commit lands, but its push fails

Applicable text:
- Ref, review-outcomes bullet: a records-only push "that does not land stops the run before step 2, as
  (4) says".
- The same bullet: "When this step's commit lands but its push does not, say also that the local branch is
  now ahead of the PR head, so the next run's checkout check fails until that commit is pushed."
- Ref (4): "If that push does not land ... run step 1.6 again against the real state ... Then stop the run
  before step 2".

What the run does:
1. Report the push failure from `Skill(commit)`, with its error text as data.
2. Run step 1.6 once more against the real state. This is the one permitted second edit, under "One edit
   per invocation". In this scenario step 1.6 changed nothing tied to an unshipped fix, so the re-run most
   likely finds nothing stale. Say "no edit needed" or "body unchanged". If step 1.6 had edited the body
   and the user declines the update, report that the body is stale.
3. **Stop before step 2.** No readiness checks run, nothing is attested and nothing is merged.

What the run says:
- The records commit for PR 991 (9101, 9102 and 9103, all `declined`) is committed locally but is **not on
  the PR**. The head still has no `.claude/review-outcomes/pr-991.json`, so step 2's review-outcomes check
  would stop on all three threads.
- The local branch is now **ahead of the PR head** by that commit. The next merge-pr run's checkout check
  (`git rev-parse HEAD` against `headRefOid`) will fail until the commit is pushed.
- The working ledger no longer holds 9103: `promote` moved it into the committed file. So the record lives
  only in that local commit. This is the same "local and unshipped" state the text describes for `fixed`
  records.
- Next action: push that commit to the PR branch, then re-run merge-pr.

## Contradictions and gaps I noticed

1. **Step 2's recovery advice is a dead end after a failed push.** Step 2's stop message (SKILL.md, "Tell
   the user how to clear it") says to run this skill again from the PR's own checkout, "so step 1.5
   promotes the working-ledger entries into its one pre-merge push".
   - After Part 2 the local branch is ahead of `headRefOid`. The next run's checkout check fails, and
     on a mismatch step 1.5 is "skip[ped] entirely — scanning, fixing, and filing". So no step-1.5 push
     happens, and step 2 stops on the outcomes again.
   - The mismatch hint points to `gh pr checkout $ARGUMENTS`, which does not push the stranded commit.
   - `handling-review-findings` "never pushes records without a fix", and the text says never to send
     the user back to it for this.
   - So the skill names no route that actually pushes the commit. The new sentence only says the check
     "fails until that commit is pushed", without saying how. A raw `git push` conflicts with
     `route-through-git-kit-lifecycle-skills.md`, and `Skill(commit) --push` with nothing staged is not
     described.
2. **The stop is justified with fix wording.** The records-only path defers to (4), "as (4) says". (4)
   justifies its stop by "every 'fix now' item is still open". That reason does not fit a records-only
   push, and (4)'s step-1.6 re-run is framed around "items whose fixes never shipped". Applied literally,
   step 1.6 is re-run with almost nothing to do.
3. **Minor.** The skill never says that `promote` merges into a checkout outcomes file that already has
   uncommitted entries rather than overwriting it. The scenario depends on that, because 9101 and 9102
   must survive next to 9103.
