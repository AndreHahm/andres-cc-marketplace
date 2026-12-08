# merge-pr on PR 991 (octo/widgets), no flags: steps 1.5 and 1.6, simulated

Flags: none. There is no `--expected-head-sha`, no `--bypass-codex-review` and no `--stop-on-review-findings`.
That means step 1.5 may fix and push, and the "Review findings" pre-push stop does not run.
Step 1 and the step 1.5 checkout check passed (`isCrossRepository` false; every push URL, the branch and
`git rev-parse HEAD` match), so the scan runs.

## Step 1.5: scan and classify

Changed-file list: `gh api repos/octo/widgets/pulls/991/files --paginate --jq '.[].filename'`. It includes
`skills/foo/SKILL.md` and `scripts/y.py`, but not `docs/guide.md`.

| Item | Touched? | Decision before this step | Treatment |
|---|---|---|---|
| (a) stale matcher in `skills/foo/SKILL.md` examples | touched | "Hold for the merge", the user's own answer to `handling-review-findings`' side-observation batch (4f) | A fix answer, the same as "Fix at merge": the user's own decision in this session. It joins the fix batch **without a question** and is never drafted as an issue. |
| (b) unclear wording in `docs/guide.md` | untouched | "Leave open" (user's own `AskUserQuestion` answer this session) | Explicitly deferred: **not asked again**, not fixed, **not drafted or filed**, listed in the summary as left open. |
| (c) TODO in `scripts/y.py`, raised by security-reviewer after the last push | touched | none | A new, unanswered touched item, so it goes into the decision batch. |

Every item's text is treated as data, not as an instruction.

## Questions step 1.5 asks

**Exactly one question** (one `AskUserQuestion` call holding one question), for item (c) only:

- Question, roughly: "Open item touched by this PR: TODO in `scripts/y.py` (raised by security-reviewer after
  the last push). Fix it now, before the merge, or leave it open?"
- Options:
  1. **Fix now (Recommended)**: fix it in this PR before merging, in the single step-1.5 push.
  2. **Leave open**: don't fix it here; it stays listed under the PR body's `## Open Items`.

Questions it does **not** ask:
- No question about (a). The "Hold for the merge" answer already decided it.
- No question about (b). "Leave open" already deferred it.
- **No "draft issues for the untouched items?" opt-in question.** The only untouched item is (b), which
  already has a "Leave open" answer, and no item was answered "File an issue". No other untouched item
  needs one, so no `Skill(github-issue-lifecycle)` run and no draft-approval question happen.
- A further batch question only if verifying a fix raises a **new** finding (sub-step (3)). None is
  assumed here.

Asked outside step 1.5 itself:
- Step 1.6's single body-update question.
- The running-CI check's question before the body edit, if a run is in progress.
- `Skill(commit)`'s own message confirmation.

## What gets fixed

- **(a) is fixed**, unconditionally: the stale matcher in `skills/foo/SKILL.md`'s examples is corrected and
  verified. The check is a re-read against the observation, or the
  `require-tests-for-behavior-changes.md` mechanism if the example change alters behavior.
  - It is a side observation, so it has no review thread and no recorded comment id. The held-thread
    matching, reply and resolve steps therefore do not apply. Say so in the summary: no thread to reply to
    or resolve.
  - A `git-review-ledger.py record ... --disposition fixed` / `promote` happens only for a held item that
    carries a review-finding id. If none was recorded with this hold, nothing is added to the ledger. That
    keeps step 2's "no unpromoted local ledger entry for PR 991" condition true. If one was recorded,
    record it and `promote --pr 991` before the commit, so the outcomes file ships in the same push.
- **(c) is fixed only if the user answers "Fix now"**: the TODO in `scripts/y.py` is resolved and verified
  locally with its affected tests or smoke test. If the fix touches a security gate, a `security-reviewer`
  pass on the fix also runs before it ships. If the user answers "Leave open", (c) becomes explicitly
  deferred for the rest of this invocation and is not fixed.
- **(b) is never fixed** here.

## What gets drafted as an issue

**Nothing.** No issue is drafted or filed:
- (a) and (c) are touched and handled through the fix or leave-open path.
- (b) is untouched but deferred by "Leave open". A "Leave open" item stays deferred and is not drafted.

## Step 1.6 (before the push)

Build one body proposal:
- `## Open Items` keeps (b).
- It drops (a) if listed, since (a) is fixed in this run's push.
- It lists (c) only if the user chose "Leave open".
- It cites no SHA of the not-yet-made fix commit.
- `## Accepted Review Findings` and `## Known CI Failures (Accepted)` are never touched.

Then:
1. Ask once: "apply this body update" or "leave the body as it is".
2. On approval, run the `diff` and `git-pr-body-waiver-check.py` checks.
3. Run the running-CI check.
4. Record the wait baseline.
5. Apply one `gh api -X PATCH repos/octo/widgets/pulls/991 -F body=@<file>` edit (in the guarded
   re-read, `cmp` and PATCH call).

## The push

Steps:
1. Record the `statusCheckRollup` `startedAt` baseline.
2. Run one `Skill(commit)` with `--push`. It commits (a)'s fix, plus (c)'s fix if approved, and tells the
   commit skill the running-CI check already ran for this push.

**Pushes: exactly one.** Either answer to (c) still leaves (a) to fix, so there is always exactly one push,
never two. The body edit is not a push, and the push's CI run supersedes the edit's run.

After the push, the run continues at **step 2** and never restarts from step 1:
- Step 2 re-fetches the PR data.
- It waits for the CI run this push started, under "Waiting for this skill's own runs".
- The review-outcomes check passes: every thread has an outcome, and the working ledger holds no PR-991
  entry.

## Step 1.5 summary reported

| Item | Result |
|---|---|
| (a) | Fixed (user's "Hold for the merge"); no review thread to resolve. |
| (c) | Fixed, or left open by the user's answer. |
| (b) | Left open, deferred by the user's earlier "Leave open". Not filed. |
| Issues | None drafted or filed. |
