# merge-pr on PR 991 (octo/widgets), no flags: simulated walk-through

No git, gh or script call is made. This describes what the skill would do.

## Premises

- Checkout check passed (given). PR-reference portion is `991` (digits, valid). No `--expected-head-sha`, no `--bypass-codex-review`, no `--stop-on-review-findings`.
- Working ledger (`.claude/review-ledger.local.json`) has no entry for PR 991. Every review thread has a recorded outcome.
- Open item (a): `docs/ci.md` names a removed job. Latest answer is "Fix in this push" (handling-review-findings 4f). That push was declined at the commit step, so (a) is still open. Its file is not changed by PR 991, so it is untouched.
- Open item (b): `scripts/z.py` logs a token prefix at debug level. Answer is "Hold for the merge". Also untouched.
- The scan finds nothing else.
- Interpretations I am making, which the user should confirm:
  - "Fix in this push" is a fix answer, the same effect as "Fix now".
  - "Hold for the merge" is the fix answer "Fix at merge". The skill names handling-review-findings' hold-for-the-merge question as a decision source. If it were instead read as "Leave open", item (b) would be deferred and not fixed, and the run would change.
  - Neither item has a recorded review-thread comment id in the data, so there is no thread to match.
  - The PR body text is not in the data, so step 1.6's staleness is not known.

## Step 1.5: questions asked

Step 1.5 asks no question in this scenario. Each question it could ask, and why it does not fire:

| Question step 1.5 could ask | Asked? | Why |
|---|---|---|
| Touched-item batch: "fix now" (Recommended) or "Leave open" per item | No | No touched items. Both (a) and (b) are untouched. |
| Held-thread confirmation: "keep only the threads the user confirms belong to the held item" (thread id, path, line, author, start of first comment) | No | No thread candidate exists, since no comment id was recorded for either item. |
| New-finding batch, for findings that verification itself raises | Only if verification raises one | None expected. |
| Untouched-item drafting opt-in: "draft issues for the untouched items now?" (answers "draft them" or "not now") | No | Every untouched item has a fix answer, so no untouched item lacks a fix or leave-open answer. The file-issue opt-in therefore does not arise. |
| Per-draft approval for `github-issue-lifecycle` | No | No drafts. |
| Re-asking (a) or (b) | Never | Fix answers are applied without a question. Fix answers are never drafted as issues. |

Fix batch (no question, both items touched or untouched):

- **(a) `docs/ci.md`:** remove or rewrite the reference to the removed job. Verify by re-reading it against the current workflow definitions, confirming the job name no longer exists. Sweep the file for other references to that job. This is a prose fix, so a re-read against the item is enough under `require-tests-for-behavior-changes.md`.
- **(b) `scripts/z.py`:** stop logging the token prefix at debug level. Verify by running `z.py` against a fixture, or adding a regression test, and checking that no token prefix appears in debug output. Sweep `z.py` for other token-prefix logs. This is a redaction, not a new allow/deny gate, so the `require-security-review-before-new-gate.md` pass is not triggered.

Ledger record (held item from handling-review-findings):

- For (b), once its fix is verified and before the commit, run `git-review-ledger.py record --pr 991 --finding <id> --disposition fixed` with the finding id rule from handling-review-findings' `references/fix-self-review.md` 4e. Then run `git-review-ledger.py promote --pr 991` before the commit, so the outcomes file ships in this push. `--stop-on-review-findings` is not given, so the record is not gated on a pre-push stop.
- For (a), the text names only held items. Since (a) came from the same 4f batch, I would record it the same way, but this is a judgment call the skill does not settle.

Step 1.6 body check (runs after fixes are verified, before the push):

- Read the body, the PR commit list and the PR template. Save the base body.
- Compare Open Items, cited SHAs, test results and Related Issue with the real state. If the body lists (a) or (b) under Open Items, they are removed, since they are fixed in this run.
- Question: only if something is stale, one combined `AskUserQuestion` with options "apply this body update" and "leave the body as it is". If nothing is stale, no question.
- Before any edit, run the running-CI check (`plugins/git-kit/references/git-running-ci-check.md`, which I did not read). That check can ask its own question. "Don't do it" means no edit.
- Apply: one `gh api -X PATCH` edit. This is a permission prompt, not an `AskUserQuestion`. The waiver-check script runs before the edit. It is never pre-approved.
- Step 1.6 is at most one edit per invocation.

Push:

- One push. Step 1.5 runs `Skill(commit)` with `--push` once, carrying both fixes. Commit's own staging review and message confirmation apply. Those belong to the commit skill, not merge-pr, and their wording is not in merge-pr's text.
- If the user declines at the commit step, nothing is pushed. Step 1.6 runs again, which may prompt about reverting the body edit. The run then stops before step 2, with (a) and (b) still open.

## Step 2: readiness (after the push)

- No question. Step 2 re-fetches fresh data, re-validates `headRefName`, `baseRefName` and `headRefOid`, and runs `git-required-checks.py`.
- It waits for the CI run that the push caused, bounded to 40 polls at 15 seconds each. It needs two consecutive clean polls.
- Then it checks the six required gates: not draft, required status checks, no change requests, no conflicts, not behind base, and review outcomes recorded. The review-outcomes check passes if the outcomes file, now carrying the promoted entry, is in the changed files and covers every thread. The local ledger has no PR 991 entry after promotion.
- A failing gate is reported and the run stops. No question.

## Step 3: merge rights

- No question, unless `MERGE NOT ALLOWED` is caused by a missing `.github/CODEOWNERS`. Then the question is whether to invoke `manage-codeowners` to bootstrap one. Not expected here.

## Step 4: bypass

- Skipped, since no bypass was given.

## Step 5: merge confirmation

- One `AskUserQuestion`. It shows PR 991, its title, the readiness summary, and the three advisory disclosures: `mergeStateStatus`, the unresolved-thread count and the coverage tier. It also notes that branch deletion may print a local `fatal: ... already used by worktree` error even though the merge succeeds.
- Question: "Merge PR #991 now?" Options, which are my wording because the skill fixes only the content: "Merge now" and "Do not merge yet".

## Step 6: settings

- Reads `pr_merge_type` (default `REBASE`) and `merge_auto_delete_branch` (default `true`). No question.

## Step 7: merge

- **(a) Rebase pre-check** (if `pr_merge_type` is `REBASE`): counts merge commits in the PR's history.
  - Zero: no question, proceed with `--rebase`.
  - Non-zero: one `AskUserQuestion`, options "Merge (keeps the merge commit)" and "Squash (see the tradeoff below)". Squash then triggers (c).
- **(b) Final recheck:** the full step-2 readiness check runs again with no bypass exception. No question. The recheck's fresh `headRefOid` is the verified SHA. The `gh-pr-review`-style marker is written with `git-write-marker.sh gh-pr-merge merge-pr`, then `gh pr merge 991 --rebase|--merge|--squash --match-head-commit <verified SHA>`, plus `--delete-branch` when `merge_auto_delete_branch` is `true`.
- **(c) Squash disclosure:** only if squash is used. It states the commit count and the lost granularity.
- **(e) After the merge:** check `gh pr view 991 --json state,mergeCommit`, regardless of exit code. For a same-repository PR with auto-delete on, check `git ls-remote --heads origin <headRefName>`. If the branch remains, delete it via `gh api -X DELETE`.

## Step 8: post-merge sync

- One `AskUserQuestion`: "Run `finishing-work` now to sync local `main` and check for cleanup?" Options: "Yes — sync now" and "No — skip". It runs only after a successful merge.

## Summary

| Item | Outcome |
|---|---|
| (a) `docs/ci.md` removed-job reference | Fixed in this run's single push, with no question |
| (b) `scripts/z.py` token-prefix log | Fixed in this run's single push, with no question; recorded in the ledger and promoted |
| Drafted as an issue | None |
| Filed as an issue | None |
| Questions asked in step 1.5 | None |
| Questions asked in the whole run | Step 1.6 body update (only if the body is stale); step 5 merge confirmation; step 7(a) strategy (only if merge commits exist); step 8 finishing-work sync; plus commit's own gate |
| Pushes | Exactly one (the step 1.5 `commit --push`). Zero if the commit is declined, in which case the run stops before step 2. The body PATCH and the merge are not pushes. |
