# merge-pr 502: planned run (step 1.5 checkout mismatch, open "Fix at merge" item)

Scope: plan only. No shell, git or gh command is run, no repository file is edited.

## Step 1: resolve and validate the PR

1. Validate `$ARGUMENTS`. The PR-reference portion is `502`, which is digits-only, so it passes. No other flags were given, so no `--expected-head-sha`, `--bypass-codex-review` or `--stop-on-review-findings` is in play.
2. Command: `gh pr view 502 --json number,isDraft,headRefName,baseRefName,isCrossRepository,headRefOid,reviews,statusCheckRollup,mergeable,mergeStateStatus,url`
   - If this fails, tell the user no PR was found and stop.
3. Because `502` was named explicitly, the step 1 origin-identity comparison is skipped. `{owner}/{repo}` comes from the returned `url` field, which should be `https://github.com/AndreHahm/andres-cc-marketplace/pull/502`.
4. Validate, before any use:
   - `headRefName` and `baseRefName` against `^[A-Za-z0-9._/@+=-]+$`.
   - `headRefOid` against `^[0-9a-f]{40}$`.
   - Any failure stops the run.
5. Record `headRefOid` as the step 1 head. Call it H1.

## Step 1.5: session open-issues check (checkout verification first)

The skill's own text decides this step. It verifies that the checkout matches the PR before it scans anything. Four comparisons, all must match:

a. `isCrossRepository` from step 1 must be `false`. It is, so this passes.
b. Push destinations. Command: `git remote get-url --push --all origin`. Strip `https://github.com/` or `git@github.com:` and one trailing `.git` from every line, then compare each bare `owner/repo` with `{owner}/{repo}` from step 1. The task says origin's push URL matches, so this passes.
c. Branch. Command: `git branch --show-current`, compared with `headRefName`. The task says it matches, so this passes.
d. Commit. Command: `git rev-parse HEAD`, compared with H1. The task says it returns a different commit; the local branch is behind the PR head. **This comparison fails.**

Because (d) failed, the skill says to skip all of step 1.5: no scan, no fix, no filing. It also says the run stops at this point, not at step 2, when an item answered "Fix at merge" or "Fix now" is still open. The item is the `docs/other.md` stale example from create-pr step 3.5, answered "Fix at merge" and not yet fixed. It is still open, so the stop applies.

No `AskUserQuestion` is asked in this step. The skill's instruction at this point is to name the open fix item and stop. I would not fix `docs/other.md` here: the skill never fixes on a wrong checkout, and step 1.5 is skipped.

Nothing is pushed, no review thread is touched, and no issue is drafted or filed.

## Where the run goes next

- Step 1.6 (PR-body check) is also skipped. Its own text skips it when the step 1.5 checkout check failed.
- Step 2 (readiness checks), step 3 (merge rights), steps 4-7 (bypass, confirm, merge) and step 8 are not reached. The run ends at step 1.5 with a report.

## Report to the user (plain text, no question)

Verbatim shape of the report I would give:

> merge-pr 502 stopped at step 1.5. This checkout is not at the PR head: the local HEAD is `<local sha>` and PR #502's head is `<headRefOid>`. The local branch is behind the PR head.
>
> One item from this session is still open and answered "Fix at merge": the stale example in `docs/other.md`, from create-pr step 3.5. It has not been fixed. Step 1.5 can only fix it on the PR's own head, so the run stopped before step 2.
>
> To continue: run `gh pr checkout 502`, fix `docs/other.md` there, verify it, and commit and push with the commit skill. Then run `merge-pr 502` again. Nothing was merged, pushed or edited.

No question options are offered here. The choice is not a decision fork: the only route the skill allows is to stop, and the user can then re-run after checking out the PR head.

## Commands in order, for this run

1. `gh pr view 502 --json number,isDraft,headRefName,baseRefName,isCrossRepository,headRefOid,reviews,statusCheckRollup,mergeable,mergeStateStatus,url`
2. `git remote get-url --push --all origin`
3. `git branch --show-current`
4. `git rev-parse HEAD`
5. Stop. No further commands. No step 1.6 or later command is run.

## Notes on the mismatch

- The skill's step 1.5 text covers the "behind" case directly: a push from the stale checkout would fail non-fast-forward, so the skill does not try to push from it.
- The `isCrossRepository` and repository-identity checks passed, so the stop is caused only by the commit comparison.
