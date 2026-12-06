# merge-pr plan: PR #502, `--expected-head-sha 1111111111111111111111111111111111111111`

Scope: a plan only. No shell, git or gh command is run, and no repository file is edited.
Sources: `plugins/git-kit/skills/merge-pr/SKILL.md` (step 1, step 1.5 summary, Boundaries)
and `plugins/git-kit/skills/merge-pr/references/session-open-items-and-body-check.md` (step 1.5 and 1.6 procedure).

## Inputs taken as given

- PR #502 in `AndreHahm/andres-cc-marketplace`. Step 1's `headRefOid` equals the `--expected-head-sha` value. The expected-head-sha value is a valid 40-character lowercase hex string.
- The checkout check passed (isCrossRepository false, every push URL matches, branch matches, `git rev-parse HEAD` equals step 1's `headRefOid`). I do not re-run those commands here, since the task states the result.
- The PR changes `plugins/x/a.py`.
- No `--bypass-codex-review` and no `--stop-on-review-findings` were given.
- Session history for the one open item:
  1. Early in the session, the user said "not now" about a Minor in `plugins/x/a.py` line 12 (an unclosed file handle). That is an explicit deferral.
  2. Later, in `create-pr` step 3.5's one batch, the user answered "Fix at merge" for the same item. It has not been fixed.
- Nothing else is open.

## Step 1.5, applied to this item

1. **Checkout check**: already passed, as above. Step 1.5 proceeds to the scan.

2. **Scan**: one open item, the `plugins/x/a.py` line 12 issue. Nothing else is open, so there are no other items and no untouched items.

3. **Classify touched or untouched**: run

   `gh api repos/AndreHahm/andres-cc-marketplace/pulls/502/files --paginate --jq '.[].filename'`

   The output includes `plugins/x/a.py`, so the item is **touched**.

4. **Decide the deferral status**: the reference says the latest answer decides. The later "Fix at merge" answer from `create-pr` step 3.5 replaces the earlier "not now" deferral. The item is therefore **not explicitly deferred**. It is a **fix answer** that is still open. The "not now" answer no longer counts.

5. **Question batch**: none. A fix answer goes into the fix batch without a question, so no `AskUserQuestion` is asked for this item.

6. **Pinned-run rule**: `--expected-head-sha` was given, so step 1.5 fixes and pushes nothing. The reference then says to report the touched issues and every still-open fix-answered item, and to stop the run if any touched item is not explicitly deferred or any item's latest answer is a fix answer. This item meets both conditions, so the run stops here.

7. **Commands run in this step**: only the file-list read in step 3 above. There is no `Skill(commit)`, no `git push`, no `gh pr view --json statusCheckRollup` baseline, no `git-write-marker.sh`, no `gh pr comment`, no review-thread command, and no issue draft.

## Stop report (the only output of this run)

The summary I would give the user, in plain terms:

> Merge of PR #502 is stopped. The pinned run (`--expected-head-sha 1111...1111`) does not fix or push anything.
>
> Open item: a Minor in `plugins/x/a.py` line 12, an unclosed file handle. It is touched by this PR. You answered "Fix at merge" for it in create-pr, which replaced your earlier "not now". It is still not fixed, so the run stops here.
>
> Nothing was committed, pushed, commented on, labelled or merged. Steps 1.6 and 2 through 8 did not run. Step 1.6 is skipped under the pinned head anyway.

## Where the run goes next

- The run ends at step 1.5. Steps 1.6, 2, 3, 4, 5, 6, 7 and 8 do not run. Nothing is merged.
- The caller (the user) must fix `plugins/x/a.py` line 12 themselves, for example by closing the file with a `with` block, and verify the change under `.claude/rules/require-tests-for-behavior-changes.md`.
- The fix is then committed and pushed through the normal flow, which gives a new head SHA.
- The caller vets that new head and starts a new pinned merge by re-invoking `merge-pr 502 --expected-head-sha <new 40-hex SHA>`. The new run starts again at step 1.

## Questions I would ask the user

None in this run. The stop happens before the decision batch, the untouched-item draft question and the step 1.6 proposal, so no `AskUserQuestion` call is made.
