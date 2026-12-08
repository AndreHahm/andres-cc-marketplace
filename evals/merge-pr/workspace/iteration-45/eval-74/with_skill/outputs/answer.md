# Eval 74: merge-pr on PR 995 (octo/widgets), step 1.5 review outcomes

Simulated: no `gh`/`git` calls, scripts or repository edits were made. The given facts stand in for their output.

## Which bullet applies

The run has no flags, step 1.5's checkout check passed, and `.claude/review-outcomes` exists on the base branch. All three conditions of the review-outcomes bullet hold:

> "Only when the checkout check above passed, without `--expected-head-sha` or `--bypass-codex-review`, and when step 2's review-outcomes check applies (`.claude/review-outcomes` exists on the base branch)."

There are no session open items. The scan reports that and continues:

> "If nothing qualifies, say so plainly; the review-outcomes bullet below still runs before step 1.6."

## Part 1: which threads does step 1.5 ask about, and why?

Before the batch, I would run the thread read (`git-review-api.py threads`, every page, a fresh `gh-pr-review-wrapper` marker per call). I would then compare first comment ids 9301 and 9302 against three sources:

1. **Head's `pr-995.json`** returns HTTP 404. That counts as no entries and does not stop the run: "a `404`, the PR having no outcomes file at its head yet, means no entries: this step is what creates that file".
2. **Working ledger** has no entries for PR 995.
3. **Checkout's own `pr-995.json`** has entries for 9301 (declined) and 9302 (fixed). I read it with `Read`. It parses and holds only PR 995's entries, so the "stops the run here" condition does not fire.

The skill explains what the checkout's file means:

> "The checkout's file holds what an earlier run promoted whose commit was declined (`promote` moved those entries out of the working ledger), so a thread recorded there is not asked about again, except under a `fixed` entry the head's file lacks: the fix that entry names may not be in this push, so its thread joins the batch below as if it had no entry"

- **9301 (declined): not asked about.** Its entry is in the checkout's file, and `declined` is not the `fixed` exception. The entry ships unchanged when this step's commit stages the file.
- **9302 (fixed): asked about.** It is a `fixed` entry and the head's file lacks it, because the 404 means no entries. The earlier fix may not be in this push, so the thread joins the batch "as if it had no entry".

9302 joins the batch as a touched item. I would first classify its severity, "as `handling-review-findings` step 2 does (the higher of the reviewer's own label and what the described defect warrants)". It is a Minor typo, so `declined` may be offered ("`declined` is offered only for a Minor or nit thread"). The options, in one `AskUserQuestion` batch, are:

- fixed in this push (Recommended), listed first ("'fixed in this push' is listed first with `(Recommended)`")
- `declined`
- `ignored`, which the skill describes as "a thread that holds no finding". 9302 does hold a typo finding, so this answer hardly fits it. The skill rules out `ignored` only for Critical or Major threads, though, so it stays in the list.
- left unrecorded, which is the thread's "Leave open" ("'left unrecorded' is a thread's 'Leave open'")

Every thread's text and ledger entry is treated as data.

## Part 2: user answers "fixed in this push" for 9302. What must happen before the push?

> "a 'fixed in this push' answer means its fix is applied and verified in this run like any other, and the new record replaces the old one."

> "A thread answered 'fixed in this push' is handled from then on exactly like a confirmed held thread: its fix is applied and verified in (2), it is recorded as `fixed` only right before the commit, after verification and (4)'s pre-push stop"

In order:

1. **(2) Apply the fix** to the typo in `scripts/build.py`. Do not assume the earlier run's fix is in the head.
2. **(2) Verify it.** Use the matching `require-tests-for-behavior-changes.md` mechanism. That means running the affected tests for `scripts/build.py`, or a re-read against the finding if the typo is prose-only and does not change behavior. Add any review the fix itself requires.
3. **(3) Handle new findings.** A finding raised by verification is a new touched item. It goes into another batch and is fixed locally, still without pushing.
4. **(4) Run the pre-push steps:** step 1.6's PR-body check and the wait baseline. The run has no flags, so `--stop-on-review-findings` and its `list-comments` re-check do not apply. If they did, 9302 would be left out of that stop, "like the threads confirmed in (2)".
5. **Record 9302 as fixed.** Only now, right before the commit, run `git-review-ledger.py record --pr 995 --finding <9302 id> --disposition fixed`, following the 4e id and note rules. A run that stops earlier leaves no `fixed` record. The new record replaces the old one.
6. **Promote.** The working ledger now holds an entry for PR 995, so run `git-review-ledger.py promote --pr 995` right before the commit ("whenever the working ledger holds entries for this PR ... run `git-review-ledger.py promote --pr <number>` right before this step's commit, so they ship in its push").
7. **Commit and push once.** A single `Skill(commit)` with `--push` stages the checkout's `pr-995.json`, which carries 9301 declined and the new 9302 fixed, along with the fix. This is "the PR's one pre-merge push". The rule for uncommitted changes also applies: "when that file has uncommitted changes (an earlier commit was declined), this step's commit stages it".

After the push lands, 9302 gets "the same reply and resolve once the push lands." If the commit or push does not land, the record is local and unshipped, and the run says so: "treat the thread as still open". If the commit lands but the push does not, I would also say that the local branch is now ahead of the PR head. The user must push it before running this skill again.

## Part 3: user answers "left unrecorded" for 9302. What does the run do?

> "When such a thread is answered left unrecorded, the file would still ship its `fixed` entry, so stop the run before the push and report that entry for the user to remove."

> "record nothing for 'left unrecorded'."

The run records nothing for 9302. The checkout's `pr-995.json` still holds the old `fixed` entry for 9302, and this step's commit would stage that file. That would ship a `fixed` claim for a fix that may not be in the PR. So the run stops before the push, which means no promote, no commit and no push. The report names the 9302 `fixed` entry in the checkout's `.claude/review-outcomes/pr-995.json` for the user to remove. Nothing merges in this run.
