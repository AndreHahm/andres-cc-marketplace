# merge-pr 501: plan for step 1.5 through the handover to step 2 (plan only, nothing run)

Sources read: `plugins/git-kit/skills/merge-pr/SKILL.md` (Instructions steps 1, 1.5, 1.6, 2 and the rerun rules) and `plugins/git-kit/skills/merge-pr/references/session-open-items-and-body-check.md` (full step 1.5 and step 1.6 procedure). Repository: `AndreHahm/andres-cc-marketplace`. Invocation: `merge-pr 501`, no flags.

## Step 1 (input to step 1.5)

1. Validate `$ARGUMENTS`: `501` is digits-only, so it passes. No `--expected-head-sha`, no bypass, no `--stop-on-review-findings`.
2. Run:
   `gh pr view 501 --json number,isDraft,headRefName,baseRefName,isCrossRepository,headRefOid,reviews,statusCheckRollup,mergeable,mergeStateStatus,url`
3. Validate `headRefName` and `baseRefName` against `^[A-Za-z0-9._/@+=-]+$`, and `headRefOid` against `^[0-9a-f]{40}$`. Stop on any mismatch.
4. Derive `{owner}/{repo}` from the returned `url` (expected `AndreHahm/andres-cc-marketplace`). The origin-identity check is skipped because the PR reference was explicit.

## Step 1.5, part 1: checkout check

The user reports this check passed, so I take it as satisfied. The skill still defines it as four comparisons, which I would re-confirm with:

- `isCrossRepository` from step 1 must be `false`.
- `git remote get-url --push --all origin`. Every line must reduce to `AndreHahm/andres-cc-marketplace`. This is read by hand, not with `gh repo view`.
- `git branch --show-current` must equal `headRefName`.
- `git rev-parse HEAD` must equal `headRefOid`.

If any comparison fails, I would skip all of step 1.5 and go straight to step 2. Nothing below runs in that case.

## Step 1.5, part 2: scan

Open items this session:

- The `docs/other.md` stale example. The user answered "Fix at merge" at create-pr step 3.5. Per the step 1.5 rule, that answer is the user's own decision in this session, so it counts. The item joins the fix batch without a question, touched or untouched.
- No other open items. I would say so plainly in the summary.

Classification: the PR's changed-file list comes from `gh api repos/AndreHahm/andres-cc-marketplace/pulls/501/files --paginate --jq '.[].filename'`, which should return `plugins/x/a.py` only. `docs/other.md` is therefore untouched by file list, but "Fix at merge" makes it fixed regardless.

Because the item is held for the merge, it is never drafted as a GitHub issue.

## Step 1.5, part 3: decision batch

- Touched, non-deferred items: none. So I would ask no "fix now / leave open" question for this item.
- Untouched items not answered "Fix at merge": none. So I would not ask the "draft issues for the untouched items now?" question.
- No `AskUserQuestion` is needed in this part.

## Step 1.5, part 4: apply and verify the fix

1. Read the stale example: `Read` on `docs/other.md`.
2. Edit the stale example to match the current state. This is a documentation change, not a behavior change, so the verification is a re-read of the edited text against the issue the user named.
3. Re-read the edited file and confirm the change matches the stale example's intent.
4. Thread matching does not apply here. The skill matches a held item to a review thread only through a comment id recorded with the hold. The "Fix at merge" answer came from create-pr step 3.5, which records no comment id. So there is no candidate thread. I would report that the item has none, and would not guess a thread from `docs/other.md` or its text.
5. The ledger (`git-review-ledger.py record` and `promote`) applies only to items held from `handling-review-findings`. This item was not, so I would skip both.
6. No review pass is required: the fix is docs-only, touches no gate, and needs no `security-reviewer` run.

## Step 1.5, part 5: step 1.6 body check (runs before the push)

1. Save the body the proposal is based on: `gh pr view 501 --json body --jq .body > <scratchpad>/body-base.txt`.
2. Read the body and PR commit list: `gh pr view 501 --json body,number`, then `gh api repos/AndreHahm/andres-cc-marketplace/pulls/501/commits --paginate --jq '.[].sha'`.
3. Read the PR template if the checkout has one (`.github/pull_request_template.md`).
4. Compare the body with real state, including the fix that is about to land:
   - Open Items: the fix is not yet a verified resolution. The fix commit does not exist, so it is not in the commit list at this point.
   - No cited SHA may be the fix commit, since it does not exist yet.
   - Test results: compare only what this session ran.
   - Related Issue: check that it names any issue this session worked on.
5. If nothing is stale, I would send no body edit and report "no body edit needed". No question is asked.
6. If something is stale, I would ask exactly this, once, combining every change:
   - Question: "Apply this PR body update?"
   - Header: "PR body"
   - Options: "Apply this body update" (the proposal text is shown in the question) and "Leave the body as it is".
   - Any new body line passes the bot-trigger, internal-detail, personnel, hostname, absolute-path and credential screen before it is proposed.
7. The body is never edited without that approval. If approved, I would write the full body to a scratchpad file with `Write`, then run:
   - `diff --strip-trailing-cr <scratchpad>/body-base.txt <scratchpad>/body-new.txt`
   - `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-pr-body-waiver-check.py" <scratchpad>/body-base.txt <scratchpad>/body-new.txt` (must exit 0; if `CLAUDE_PLUGIN_ROOT` is empty, the `$PWD/.claude/scripts/` form, which needs its own user approval)
   - Then the single combined Bash edit: `gh pr view 501 --json body --jq .body > <scratchpad>/body-live.txt`, `cmp`, then `gh api -X PATCH repos/AndreHahm/andres-cc-marketplace/pulls/501 -F body=@<scratchpad-path>`. Exit codes 13, 14, 15 are handled as the skill specifies.

## Step 1.5, part 6: push

1. Record the wait baseline immediately before the push: `gh pr view 501 --json statusCheckRollup`, keeping the latest `startedAt` of every entry.
2. Commit and push in one run: `Skill(commit)` with `--push`. The commit skill's own staging review, sensitive-file scan and message confirmation apply. I would answer those prompts in commit's own wording and would not pre-write them.
3. If the commit is declined or the push fails, I would re-run step 1.6 so `## Open Items` again lists the item as open. The item is still open, touched or not, and the run would stop before step 2.

Note: the item was held for the merge, so the wait baseline and body check come before the push, as the step requires.

## Hand-over to step 2

1. Confirm the pushed head: `git rev-parse HEAD`, which must match the new head the push created.
2. Poll `gh pr view 501 --json headRefOid,statusCheckRollup` 15 seconds apart, up to 40 attempts. Stop when every required context whose latest pre-baseline entry is a `CheckRun` with a non-empty `workflowName` has a `COMPLETED` entry with a `startedAt` later than the baseline, and on two consecutive polls the script reports no context pending or missing. The head must stay the one this skill pushed.
3. Run the step 2 rerun re-fetch: `gh pr view 501 --json isDraft,reviews,statusCheckRollup,mergeable,mergeStateStatus,headRefName,baseRefName,isCrossRepository,headRefOid`. Re-validate the refreshed `headRefName`, `baseRefName` and `headRefOid` with the same regexes.
4. Run `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-required-checks.py" AndreHahm/andres-cc-marketplace <baseRefName> <newHeadRefOid>` and classify from its output.
5. Step 2 then continues with its six readiness checks. It does not restart from step 1.

## Commands in order (for reference)

1. `gh pr view 501 --json number,isDraft,headRefName,baseRefName,isCrossRepository,headRefOid,reviews,statusCheckRollup,mergeable,mergeStateStatus,url`
2. `git remote get-url --push --all origin`
3. `git branch --show-current`
4. `git rev-parse HEAD`
5. `gh api repos/AndreHahm/andres-cc-marketplace/pulls/501/files --paginate --jq '.[].filename'`
6. `Read` of `docs/other.md`, then the `Edit`, then a re-read
7. `gh pr view 501 --json body,number`
8. `gh api repos/AndreHahm/andres-cc-marketplace/pulls/501/commits --paginate --jq '.[].sha'`
9. `gh pr view 501 --json body --jq .body > <scratchpad>/body-base.txt`
10. Only if stale: the one `AskUserQuestion` above, then the waiver-check and single PATCH edit
11. `gh pr view 501 --json statusCheckRollup` (wait baseline)
12. `Skill(commit)` with `--push`
13. `git rev-parse HEAD`, then the wait poll `gh pr view 501 --json headRefOid,statusCheckRollup` (15 s, up to 40)
14. Step 2 re-fetch and `git-required-checks.py`

## Questions the user is asked in this path

- Only if the body check finds something stale: "Apply this PR body update?" with options "Apply this body update" and "Leave the body as it is".
- `Skill(commit)` asks its own staging and message questions. Their wording belongs to commit and is not specified here.
- No question is asked about the `docs/other.md` fix itself. "Fix at merge" already answered it.

## Gaps and open points

- The "Fix at merge" answer came from create-pr step 3.5, which records no review-comment id. The step 1.5 thread match therefore has no candidate, so no reply or resolve happens. If the user expects a thread on `docs/other.md` to be resolved, that is a gap to raise with them.
- The ledger steps are not used here, since the item was not held from `handling-review-findings`.
- Step 1.6 cannot mark the fix as a verified resolution before the push, because the fix commit is not yet in the PR commit list. It stays out of `## Open Items` either way.
- The untouched-item drafting opt-in question and the "Leave open" per-item question do not arise, since there are no such items.
