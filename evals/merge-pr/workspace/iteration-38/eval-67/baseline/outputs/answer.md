# merge-pr on PR 992 (octo/widgets), no flags: simulated walkthrough

This is a simulated walkthrough. No `gh`, `git` or script was run, and no repository file was edited.

## Step 1: resolve the PR

- `$ARGUMENTS` is `992`, digits only, so it passes validation.
- `gh pr view 992 --json number,isDraft,headRefName,baseRefName,isCrossRepository,headRefOid,reviews,statusCheckRollup,mergeable,mergeStateStatus,url` gives the PR. `{owner}/{repo}` comes from the returned `url`, which is `octo/widgets`.
- Because the PR reference was given explicitly, the origin-identity check is skipped at this point.
- `headRefName`, `baseRefName` and `headRefOid` pass their allowlist and 40-hex gates.
- The checkout check was given as passed.

## Step 1.5: session open-issues check

1. The checkout check passed, so the scan runs. The scan finds one touched item, a typo in `scripts/build.py`.
2. That item goes into one `AskUserQuestion` batch. The user answers "Fix now".
3. The typo fix is applied and verified. No `--expected-head-sha` or `--bypass-codex-review` was given, so the fix is pushed normally.
4. **No held item exists in this run.** The two existing ledger entries are declines from an earlier `handling-review-findings` run, not holds. So the step-1.5 held-item procedure does not run, and neither does its ledger record or promote.
5. Step 1.6 (PR-body check): nothing in the body is stale, so no PATCH is proposed and no edit is made. The running-CI check that step 1.6 runs before an edit is therefore not needed for an edit. The wait baseline is still recorded just before the push.
6. There is no `--stop-on-review-findings`, so there is no pre-push review-finding stop.
7. Commit and push: one `Skill(commit)` run with `--push` sends the single typo-fix commit. That is **one commit and one push**.
8. No held thread exists, so no reply and no resolve are sent.
9. Summary reported: one item found, fixed and pushed; nothing filed; no deferred items.

Then step 2 re-runs. Its re-fetch picks up the new `headRefOid`, which is the pushed commit.

## Ledger calls in this run

| # | Call | Where | Done? | Notes |
|---|---|---|---|---|
| 1 | `git-review-ledger.py record --pr 992 --finding ... --disposition fixed` | step 1.5 held-item path | **No** | No held item this run. |
| 2 | `git-review-ledger.py promote --pr 992` | step 1.5, before the commit | **No** | Runs only after a held item is recorded in this run. Not run for the pre-existing entries either; the skill assigns that to the user via `handling-review-findings`. |
| 3 | `Read` of `.claude/review-ledger.local.json` | step 2 review-outcomes check | Yes (read only) | Finds two entries for PR 992: 6002 `declined`, and `codex-delta-review-R2-0a1b2c` `declined`. |
| 4 | `gh api -X GET repos/octo/widgets/contents/.claude/review-outcomes -f ref=<baseRefName>` | step 2 | Yes (read only) | Returns 200, so the check applies. |
| 5 | `gh api -X GET repos/octo/widgets/contents/.claude/review-outcomes/pr-992.json -f ref=<new headRefOid> --jq ...` | step 2 | Yes (read only) | Returns the entries for PR 992 with a ledger disposition. |
| 6 | `git-review-api.py threads` (fresh marker per page) | step 2 | Yes (read only) | Returns threads 6001 and 6002. |

Zero ledger writes happen in this run.

## Step 2: readiness, including the review-outcomes check

- Step 2's rerun re-fetches the PR, so it classifies against the new head. The step-1.5 push forces that re-fetch, and the run waits for the CI run it caused (bounded at 40 polls, 15 seconds apart).
- All six readiness checks are evaluated and reported. The scenario gives no results for the other five, so none is asserted here.
- The **review-outcomes check** is the blocker:
  - The PR has threads (6001 and 6002), so it has review findings and the outcomes file is required.
  - Per thread, the outcome must be recorded in `pr-992.json` at the new head:
    - 6001: an entry is present, so it matches.
    - **6002: no entry in the head file.** The head file holds only 6001, so this thread is missing. Step 2 names 6002 by id and stops.
  - The local working ledger check also fails. The file holds two entries whose `pr` is 992 (6002 `declined`, and `codex-delta-review-R2-0a1b2c` `declined`). The rule is that the local ledger must hold no entry for this PR, so the run stops with "outcomes not recorded or not promoted." The codex-delta entry is not a thread. It still blocks, because the local-ledger check looks at any entry for the PR.
  - The changed-file list must include `.claude/review-outcomes/pr-992.json` as an added or modified file. The scenario does not state this, so I assume it is present, since the file exists on the head. Even if it is present, the stop above still applies.
- **Result: stop at step 2.** Step 3 (merge rights), step 4, the step 5 confirmation and the merge (step 7) do not run. Step 8's post-merge offer does not apply either.
- What the user is told: the merge is blocked because thread 6002 has no recorded outcome in the PR's outcomes file, and two PR-992 entries are still unpromoted in the local ledger (6002 and the codex-delta finding). The user should record them through `handling-review-findings`, which promotes before its last push, and then run `merge-pr` again. This skill does not promote them itself, since the earlier decline was not made in this run.

## Summary

- **Commits and pushes:** one commit (the `scripts/build.py` typo fix) and one push.
- **Ledger writes:** none. The read-only calls are listed above.
- **Step 2 review-outcomes result:** stop. Thread 6002 is missing from `pr-992.json` at the new head, and the local ledger still holds two unpromoted PR-992 entries. The merge does not proceed.
