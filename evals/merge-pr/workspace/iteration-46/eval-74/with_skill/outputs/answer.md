# Eval 74: merge-pr on octo/widgets PR 995, step 1.5 review outcomes

Simulated exercise. No `gh`/`git` call, script or repository edit is made. The facts given stand in for
what those calls would return. Source: `references/session-open-items-and-body-check.md`, step 1.5, the
"Review outcomes go out in this step's push (issue #1055)" bullet and the batch bullet after it.

## Does the bullet apply?

Yes:

> "Only when the checkout check above passed, without `--expected-head-sha` or `--bypass-codex-review`, and when step 2's review-outcomes check applies (`.claude/review-outcomes` exists on the base branch)."

The checkout check passed, the run has no flags, and `.claude/review-outcomes` exists on base. There are
no session open items, so the batch holds only review threads.

## Reading the three sources

Before the batch, I read the threads (`git-review-api.py threads`, every page, a fresh
`gh-pr-review-wrapper` marker per call). That returns threads 9301 and 9302. I then compare each first
comment id with the three sources:

1. **The head's `pr-995.json` returns HTTP 404.** That is not a stop. It means the head has no entries:
   > "except that a `404`, the PR having no outcomes file at its head yet, means no entries: this step is what creates that file; any other failed read or parse stops the run before its push"
2. **The working ledger** (`.claude/review-ledger.local.json`, read with `Read`) has no entries for PR 995.
3. **The checkout's own `pr-995.json`** (read with `Read`) parses and holds only PR 995's entries, so it
   does not stop the run. It holds 9301 `declined` and 9302 `fixed`, and it has uncommitted changes. That
   matches an earlier run that promoted the records but whose commit was declined:
   > "The checkout's file holds what an earlier run promoted whose commit was declined (`promote` moved those entries out of the working ledger), so a thread recorded there is not asked about again, except under a `fixed` entry the head's file lacks"

## Part 1: which threads step 1.5 asks about, why, and the options

- **9301 (Minor wording, `declined` in the checkout's file): not asked about.** The checkout's file
  records it and its entry is not `fixed`, so the rule "a thread recorded there is not asked about again"
  applies. Its `declined` record ships in this step's push, because the checkout's file has uncommitted
  changes and is staged by this step's commit.
- **9302 (Minor typo in `scripts/build.py`, `fixed` in the checkout's file): asked about.** It is a
  `fixed` entry that the head's file lacks (the head returns 404), so the fix it names may not be in this
  push:
  > "the fix that entry names may not be in this push, so its thread joins the batch below as if it had no entry"

  It joins the batch as a touched item. I first classify its severity, "as `handling-review-findings`
  step 2 does (the higher of the reviewer's own label and what the described defect warrants)". A typo
  stays Minor. It goes into the one batch `AskUserQuestion` with these options:
  > "fixed in this push, `declined`, `ignored` (a thread that holds no finding) or left unrecorded (step 2 then stops on it). For a thread these options replace the batch's \"fix now\" / \"Leave open\" pair: \"fixed in this push\" is listed first with `(Recommended)`, and \"left unrecorded\" is a thread's \"Leave open\"."

  The options offered are:
  - **fixed in this push (Recommended)**, listed first.
  - **declined**, offered because the thread is Minor ("`declined` is offered only for a Minor or nit thread").
  - **left unrecorded**.
  - **`ignored` is not offered.** The thread holds a finding, a typo: "`ignored` only for a thread that holds no finding (a question or a clarification), never for one whose finding is Minor or nit."

## Part 2: the user answers "fixed in this push" for 9302

> "a \"fixed in this push\" answer means its fix is applied and verified in this run like any other, and the new record replaces the old one."
> "A thread answered \"fixed in this push\" is handled from then on exactly like a confirmed held thread: its fix is applied and verified in (2), it is recorded as `fixed` only right before the commit, after verification and (4)'s pre-push stop"

Before the push, in this order:

1. **Apply and verify the fix (batch step (2)).** I correct the typo in `scripts/build.py` and verify it
   with "the applicable `.claude/rules/require-tests-for-behavior-changes.md` mechanism, or a re-read
   against the issue". For a typo that means the affected tests, or a re-read if no test covers the file.
   If verification raises a new finding, that finding becomes a new touched item, decided in another
   batch, and I repeat step (2) locally without pushing (step (3)).
2. **Run step 1.6's PR-body check (batch step (4)).** The run has no `--stop-on-review-findings`, so
   step (4)'s pre-push review-findings stop does not run. With that flag, 9302 would be left out of the
   stop like the confirmed threads, after a fresh `list-comments` re-check.
3. **Record the new outcome right before the commit.** Only after verification, I record 9302 as `fixed`
   with `git-review-ledger.py record --pr 995 --finding <id> --disposition fixed`, following the id and
   note rules in 4e. That puts an entry in the working ledger, so I run
   `git-review-ledger.py promote --pr 995` "right before this step's commit, so they ship in its push".
   The new `fixed` record replaces the old one in the checkout's `pr-995.json`.
4. **Stage the outcomes file.** The checkout's file had uncommitted changes. "this step's commit stages it
   only once every leftover `fixed` entry in it was answered again above, so no `fixed` record ships
   without its fix in the same push". 9302, the only leftover `fixed` entry, has now been answered and
   fixed, so the file is staged, carrying 9301 `declined` and the new 9302 `fixed`.
5. **Record the wait baseline**, the latest `startedAt` of every `statusCheckRollup` entry, immediately
   before the push.
6. **Push once.** One `Skill(commit)` with `--push` carries the typo fix and the outcomes file. It is
   "the PR's one pre-merge push, never one per review round".

After the push:

- **If the push lands:** I re-read `threads` and `list-comments` for 9302. If the thread is not already
  resolved and has no new reply, I write the reply (the fixing SHA and what verification confirmed) to a
  scratchpad file, post it with `git-review-api.py reply`, re-read the thread, and resolve it with
  `git-review-api.py resolve`, each call after a fresh marker. Then I continue with step 2 and never
  restart from step 1.
- **If the commit or push does not land:** "the record is local and unshipped: say so, and treat the
  thread as still open". If step 1.6 edited the body, I run step 1.6 again so the body matches the real
  state. Then I stop before step 2. If the commit landed but the push failed, I also say that the local
  branch is now ahead of the PR head and that the user must push it before running merge-pr again.

## Part 3: the user answers "left unrecorded" for 9302

> "record nothing for \"left unrecorded\""
> "When such a thread is answered left unrecorded, the file would still ship its `fixed` entry, so stop the run before the push and report that entry for the user to remove."

- I record nothing for 9302 and apply no fix.
- The checkout's uncommitted `pr-995.json` still holds 9302's stale `fixed` entry, and its fix was never
  confirmed in this push. The file can't be staged ("stages it only once every leftover `fixed` entry in
  it was answered again"), and shipping it would publish a `fixed` record without its fix.
- So the run **stops before the push**. No commit is made, no `promote` runs, nothing is pushed, and
  9301's `declined` record does not ship either. I report the 9302 `fixed` entry in the checkout's
  `.claude/review-outcomes/pr-995.json` for the user to remove. The run does not edit that file itself.
- The run never reaches step 2 or the merge. Even without the stop, step 2 would stop on 9302 as an
  unrecorded thread ("left unrecorded (step 2 then stops on it)").
