# merge-pr on PR 991 (octo/widgets), no flags: step 1.5 walkthrough (simulated)

Simulated exercise only. No `gh`, `git`, script or repository file was touched.

## Inputs taken as facts

- Checkout check passed (`isCrossRepository` false, push URLs, branch and `HEAD` all match step 1).
- Earlier in the session, `handling-review-findings`' side-observation batch (fix self-review 4f) produced two observations:
  - (a) "docs/ci.md names a removed job": answered "Fix in this push", which counts as **Fix now**. That push was declined at the commit step, so (a) is still open.
  - (b) "scripts/z.py logs a token prefix at debug level": answered "Hold for the merge", which counts as **Fix at merge**.
- Neither (a) nor (b) is touched by PR 991's changed-file list, so both are untouched items.
- The scan finds nothing else.
- The working ledger has no entries for PR 991.
- Every review thread already has a recorded outcome.
- No flags: no `--expected-head-sha`, no `--bypass-codex-review`, no `--stop-on-review-findings`.

## Questions step 1.5 asks

Step 1.5 asks no question in this run except the optional step 1.6 body edit (see question 5). Questions 1 to 4 are listed to show why each does not fire.

1. **Touched-item decision batch: does not fire.** No open item touches PR 991's files. Had one existed, the wording would be a single `AskUserQuestion`, one item per question, options "fix now" (listed first, marked Recommended) or "Leave open".
2. **Decision question for a fix-answered item: does not fire.** (a) and (b) are still open and their latest answers are fix answers, so each is fixed without a question. Their status is not re-asked, and neither is drafted as an issue.
3. **Thread-match confirmation for a held item: does not fire.** Only a held item with a review thread needs a thread match, with the candidate list shown in one `AskUserQuestion`. (b) has no review thread in this exercise, and every thread already has an outcome.
4. **Untouched-issue drafting opt-in ("draft issues for the untouched items now?"): does not fire.** Both untouched items carry a fix answer, so nothing is left to draft. The opt-in would have offered "draft them" or "not now".
5. **Step 1.6 body edit: conditional.** This question fires only if the PR body's Open Items, cited SHAs, test results or Related Issue list is stale. Items (a) and (b) are fixed in this push, so the body must not list them as open, and it cannot cite a SHA the push has not yet made. If the body is stale, one combined `AskUserQuestion` asks: "apply this body update" or "leave the body as it is". The exercise gives no body text, so whether it fires cannot be decided from the given facts.
6. **Verification-raised finding batch: does not fire unless verification raises a new touched item.** If it does, it gets its own batch, then the fix is verified locally before any push.

Questions fired by other skills during the same push are not step 1.5's. `Skill(commit)` with `--push` runs its own staging review, sensitive-file scan and message confirmation. Step 1.6's running-CI check also runs before any body edit, and it tells `commit` not to ask again about that check.

## What is fixed

Both open fix-answered items are fixed in this run, without asking:

- (a) `docs/ci.md`: remove the stale reference to the removed job. Verify by re-reading the file against the job list.
- (b) `scripts/z.py`: stop logging the token prefix at debug level. This is a script logic change, so verify by running it against a fixture, or by adding a regression test, per `require-tests-for-behavior-changes`.

Before editing, check the current working tree. The earlier, declined handling-review-findings push may have left a partial or uncommitted fix for (a).

Held-item ledger record: (b) was held from `handling-review-findings`, so its outcome is recorded once its fix is verified and before the commit. Run `git-review-ledger.py record --pr 991 --finding <id> --disposition fixed` (finding id and note rules are in that skill's `references/fix-self-review.md` 4e, which I did not read), then `git-review-ledger.py promote --pr 991`, so the record ships in the same push. (a) was answered "Fix in this push", not held, so it gets no ledger record.

Nothing is drafted as an issue. Both items are fix-answered, and a fix-answered item is never drafted.

## What is drafted as an issue

Nothing. Both untouched items carry fix answers, and the skill never drafts a fix-answered item. No `github-issue-lifecycle` run happens.

## How many pushes happen

- **One git push.** `Skill(commit)` runs once with `--push`, carrying both fixes and the promoted ledger record. This is PR 991's one pre-merge push. Step 1.5 never pushes once per item or per review round.
- **Zero or one PR body PATCH** (step 1.6, if the user approves the body update). A body edit is not a git push, but it does start a CI run. That run is superseded by the step 1.5 push, so the pair costs one CI run.
- If `Skill(commit)` declines or the push fails, the run stops before step 2. Step 1.6 then runs once more so `## Open Items` lists (a) and (b) again. That leaves zero pushes landed, with the body corrected by one further edit.

After the push lands, the run continues at step 2 without restarting from step 1. Step 2 waits for the CI run that the push started, bounded at 40 polls of 15 seconds. Then the readiness checks run as normal.

## Assumptions

- The base branch's `.claude/review-outcomes` directory exists or not does not change the answer here: every thread has an outcome, and the working ledger has no entries for PR 991, so the thread read finds nothing to batch and nothing to promote beyond (b)'s own record.
- The 4e finding-id rules were not read, so the exact id for (b)'s ledger record is unverified.
