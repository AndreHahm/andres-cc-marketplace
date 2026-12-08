# merge-pr on PR 992 (octo/widgets), no flags: simulated walkthrough

This is a simulated walkthrough. No `gh`/`git` call, script or repository edit was run.

## Step 1: resolve the PR

- `gh pr view 992 --json number,isDraft,headRefName,baseRefName,isCrossRepository,headRefOid,reviews,statusCheckRollup,mergeable,mergeStateStatus,url` (the PR-reference argument is digits-only, so it is valid).
- `{owner}/{repo}` comes from the returned `url` (octo/widgets), not from `gh repo view`.
- `headRefName`, `baseRefName` and `headRefOid` are validated against their patterns before any use.
- Checkout check passed, so step 1.5 may scan. Step 2 is not run yet.

## Step 1.5: session open-issues check

1. **Checkout identity.** The checkout check passed (`isCrossRepository` false, push URLs match octo/widgets, branch matches, `git rev-parse HEAD` equals `headRefOid`).
2. **Scan.** One touched item: a typo in `scripts/build.py`. It is touched because the path is in the paginated `gh api repos/octo/widgets/pulls/992/files --paginate --jq '.[].filename'` list. No deferred items.
3. **Review outcomes (this step's push).** The outcomes check applies: no `--expected-head-sha` or `--bypass-codex-review`, and `.claude/review-outcomes` exists on the base branch (200).
   - Run the thread read: `git-review-api.py threads` for PR 992, every page, with a fresh `gh-pr-review-wrapper` marker written right before the call. It returns two threads, first comment ids 6001 and 6002.
   - Compare each id against the outcomes available to this step:
     - 6001 has an entry in the head's `.claude/review-outcomes/pr-992.json`.
     - 6002 has an entry in the working ledger (`.claude/review-ledger.local.json`, read with `Read`), disposition `declined`.
   - Neither thread lacks an outcome, so neither joins the decision batch.
4. **Decision batch.** One `AskUserQuestion` call for the typo, with "Fix now" (recommended) and "Leave open". The user answers "Fix now".
5. **Fix and verify locally.** The typo in `scripts/build.py` is corrected and verified (re-read against the issue or the required test mechanism). Verification raises no new finding, so there is no second batch and no second local pass. Nothing is pushed yet.
6. **Step 1.6 (body check).** The body's Open Items, cited SHAs, test results and Related Issue list all match the real state. No change is needed, so there is no `AskUserQuestion`, no `gh api -X PATCH`, and no running-CI check (that check runs only right before a body edit).
7. **Pre-push stop.** Not applicable, since `--stop-on-review-findings` was not given.
8. **Promote the ledger.** Run `git-review-ledger.py promote --pr 992` right before the commit. Both working-ledger entries for PR 992 (thread 6002 declined, and `codex-delta-review-R2-0a1b2c` declined) move into `.claude/review-outcomes/pr-992.json` so they ship in this push. This is the only ledger write this step makes.
9. **Wait baseline.** Immediately before the push, record the latest `startedAt` of every `statusCheckRollup` entry with `gh pr view 992 --json statusCheckRollup`.
10. **Commit and push.** One `Skill(commit)` run with `--push`. It carries the typo fix and the updated `.claude/review-outcomes/pr-992.json`. The working ledger is local and is not staged.

## Ledger calls, in order

| # | Call | When | Purpose |
|---|---|---|---|
| 1 | `git-write-marker.sh gh-pr-review-wrapper merge-pr` then `git-review-api.py threads` (PR 992) | Before the commit, in the outcomes check | Read the thread ids (6001, 6002) |
| 2 | `Read` of `.claude/review-ledger.local.json` | Same step | Find working-ledger entries for PR 992 (6002, codex-delta) |
| 3 | `git-review-ledger.py promote --pr 992` | After the fix is verified and step 1.6 is done, right before the commit | Promote both working-ledger entries into the head outcomes file |

No `git-review-ledger.py record` call is made. Every thread already has a recorded outcome, and the typo is not a held handling-review-findings item, so it has no ledger entry to record.

## Commit and push

- **One commit, one push.** A single `Skill(commit)` run with `--push` makes one commit containing the typo fix and the promoted outcomes file, then pushes it. No second push happens in this invocation, since step 1.6 made no body edit.
- The `Skill(commit)` run also does its own staging review, sensitive-file scan and message confirmation.
- The push starts a CI run, so step 2 waits for it (bounded, 40 polls 15 seconds apart) before classifying. Step 2 then re-fetches fresh data, because step 1.5 made a fix-driven push.

## Step 2: review-outcomes check after the push

The check runs on the re-fetched head (the new `headRefOid`) and passes:

1. **Applies.** `.claude/review-outcomes` exists on the base branch (200), and the PR has threads (2), so the check is not a no-op.
2. **File in the PR's changed files.** `.claude/review-outcomes/pr-992.json` is in the PR's changed-file list as added or modified, because this PR writes it (the head already holds an entry for 6001, and this push adds one for 6002 and the codex-delta entry).
3. **Entries for every thread.** The head file, read at the new `headRefOid` with the step 2 `--jq` filter (entries with `pr` 992 and a valid disposition), returns:
   - thread 6001: matched (already recorded before this run);
   - thread 6002: matched (its `declined` entry was promoted in this push).
   Both are compared as decimal strings. Caveat: the scenario gives no disposition for the 6001 entry; this check passes only if that disposition is one of `accepted`, `fixed`, `declined`, `false_positive` or `ignored`.
4. **No unpromoted local entry.** The working ledger holds no remaining entry with `pr` equal to 992. This assumes `promote` clears the entries it moves. The skill text treats an unpromoted entry as the stop condition, which implies promotion removes it. I did not read the script to confirm this.
5. **Result: pass.** No thread id is missing, so there is no stop. The codex-delta entry is a non-thread finding id and is allowed in the file, so it does not affect the result.

Step 2 then continues with its other five required checks, and the advisory disclosures are reported at step 5.
