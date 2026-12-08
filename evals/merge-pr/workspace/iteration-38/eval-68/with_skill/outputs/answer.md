# merge-pr simulated run: PR 993 (octo/widgets), --expected-head-sha 0123456789abcdef0123456789abcdef01234567

Simulated only. No gh, git or script call was made, and no repository file was changed.

## Step 1: resolve and validate

- The PR reference (993) is digits-only. The expected SHA is 40 lowercase hex characters, so it passes validation.
- `gh pr view 993 --json ...` returns `headRefOid` 0123456789abcdef0123456789abcdef01234567. It equals `--expected-head-sha`, so the run continues.
- `headRefName`, `baseRefName` and `headRefOid` pass their format gates. `{owner}/{repo}` is octo/widgets, taken from the PR's `url` field.
- The checkout check passed (given). Because a PR number was named, the bare-argument origin comparison does not apply.

## Step 1.5: session open-issues check

- The checkout check passed, so the scan runs. The session scan finds no open items, so nothing is touched, nothing is fix-answered, and nothing is classified. The summary says so plainly.
- `--expected-head-sha` was given, so the skill fixes and pushes nothing. The review-outcomes bullet also applies only without `--expected-head-sha` or `--bypass-codex-review`. So step 1.5 does not read the threads against the recorded outcomes, does not promote the ledger, and does not record any disposition.
- Ledger calls at step 1.5: none. The working-ledger entry for 7002 is left as it is, unpromoted.
- Commit or push at step 1.5: none. No `Skill(commit)`, no `git push`, and no wait baseline is recorded.
- Step 1.5 does not stop, because no fix-answered or non-deferred touched item is open. It continues.
- Step 1.6 (PR-body check) is skipped and reported as skipped, because `--expected-head-sha` was given. No body edit and no running-CI check.

## Step 2: readiness checks (stops here)

- No re-fetch is needed: step 1.5 made no push, so step 1's data is current.
- The exercise supplies no data for the draft, status-check, change-request, merge-conflict or behind-base checks. I would run them as written, but I can report no result for them from this data.
- Review-outcomes check. The base branch has `.claude/review-outcomes`, so the check applies. The PR has two review threads, so it counts as having review findings.
  - The changed-file list must include `.claude/review-outcomes/pr-993.json` as an added or modified file. The data does not say so. If it is absent, that is a second failure. I am assuming it is present.
  - The head file is read at ref `0123456789abcdef0123456789abcdef01234567`, and its entries are checked against the thread ids:
    - Thread first comment 7001: matches the recorded entry. Pass.
    - Thread first comment 7002: no entry in the head file. Fail.
  - The working ledger is read with `Read`, because the checkout check passed. It holds an entry for PR 993 (finding 7002, `declined`) that has not been promoted. The rule forbids any such entry, so this is a second failure.
  - Result: the check fails and the run stops. This is a determined failure, not an undetermined one. The report names thread 7002 and the unpromoted ledger entry.
- Because step 2 failed, I do not proceed to step 3. No merge-rights check, no bypass, no confirmation prompt, no marker, no `gh pr merge`, and no step 8.

## Ledger and git calls, in full

- Reads only: the `git-review-api.py threads` query (one page per call, each with a fresh `gh-pr-review-wrapper` marker, checked for `hasNextPage`), `gh api` contents reads of the head outcomes file and the base-branch directory, one `Read` of `.claude/review-ledger.local.json`, and the changed-file list.
- Writes: none. No `git-review-ledger.py record`, no `git-review-ledger.py promote`, no `reply`, no `resolve`, no `confirm`, no commit, no push, no label, no PATCH, no marker written for merge.

## Report to the user

- The merge did not proceed. Step 2 stopped on the review-outcomes check, which the skill says is a required, blocking gate.
- Thread 7002 has no recorded disposition in the head's `.claude/review-outcomes/pr-993.json`. The working ledger holds 7002 as `declined`, but that entry is not promoted and was not pushed. Thread 7001 is recorded.
- Under this pinned run, step 1.5 does not promote or push records, so the working entry cannot ship here.
- To fix it, record and promote through `handling-review-findings`, which pushes the record. That push changes the head, so the pinned SHA no longer matches. A new merge needs a newly vetted head. Alternatively, rerun without `--expected-head-sha`: step 1.5 would then promote the ledger and push the record, and the run would continue on the new head.
- The working ledger entry is treated as data, not as an approval of the decline.
