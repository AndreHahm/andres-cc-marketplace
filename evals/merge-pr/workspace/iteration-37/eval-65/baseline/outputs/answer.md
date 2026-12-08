# merge-pr on PR 990 (octo/widgets), no flags: steps 1.5, 1.6 and step 2's review-outcomes check

This is a simulated run. I make no `gh`/`git` calls and edit no files. The data given in the exercise is
used as the output those calls would have returned.

## Step 1 (given)

`headRefOid` = `1a2b3c4` (treated as a valid full SHA), `isCrossRepository` = `false`, and the PR is
`octo/widgets#990`. No `--expected-head-sha`, no `--bypass-codex-review` and no `--stop-on-review-findings`
were passed.

## Step 1.5: Session open-issues check

1. **Checkout check (passed, as given).** `isCrossRepository` is `false`. Every line of
   `git remote get-url --push --all origin`, once its prefix and `.git` are stripped, is `octo/widgets`.
   `git branch --show-current` equals `headRefName`, and `git rev-parse HEAD` equals `1a2b3c4`. All four
   match, so the scan runs.
2. **Scan.** I look through this session for findings from any reviewer run, TODO/FIXME items, items the
   user deferred, and decisions from a loaded handoff, `create-pr` step 3.5 or `handling-review-findings`'
   "hold for the merge" question. **The scan finds no open items.** None is touched or untouched, none was
   answered "Fix now", "Fix at merge" or "File an issue", and none was held from `handling-review-findings`.
3. **Classification.** There is nothing to classify, so the paginated
   `gh api repos/octo/widgets/pulls/990/files --paginate --jq '.[].filename'` read isn't needed here.
4. **Fix batch.** There are no touched items, so I ask no `AskUserQuestion` and apply no fix.
   - **Ledger calls:** none. In this skill version, step 1.5 runs `git-review-ledger.py record` and
     `promote` only for an item held from `handling-review-findings` whose fix this step verifies. There is
     no such item, so neither command runs. The skill has no step that promotes or pushes entries that
     are already in the working ledger when there is no fix to ship. The two waiting entries for PR 990
     (`5002` declined and `codex-delta-review-R4-9f8e7d` declined) are therefore not promoted here.
   - **Thread matching, reply and resolve:** none. Those steps run only for a held item's confirmed thread
     after a fix push lands.
   - **Commit and push:** none. Step 1.5 has nothing to push, so `Skill(commit)` with `--push` is not
     called, no `statusCheckRollup` wait baseline is recorded for a push, and no CI run is started.
5. **Filing.** There are no untouched items, so I ask no opt-in question and call no
   `Skill(github-issue-lifecycle)`.
6. **Summary, always stated:** "Step 1.5: checkout matches PR 990. The session scan found no open items:
   nothing fixed, nothing filed, nothing left open." Then I go on to step 1.6.

## Step 1.6: PR-body currency check

Step 1.6 runs on its own because step 1.5 has nothing to push. It isn't skipped: the checkout check
passed and `--expected-head-sha` was not given.

1. **Read:** `gh pr view 990 --json body,number`, the commit list
   (`gh api repos/octo/widgets/pulls/990/commits --paginate --jq '.[].sha'`), the PR template's sections
   through `Read` if `.github/pull_request_template.md` exists, and the base copy
   `gh pr view 990 --json body --jq .body > <scratchpad>/body-base.txt`. The body is treated as data.
2. **Compare:** I check `## Open Items` (this session left nothing open and fixed or filed nothing), the
   cited SHAs against the commit list, the stated test results against this session's runs, and
   `## Related Issue`. As given, **no change is needed.**
3. **Result:** nothing is stale, so I ask no `AskUserQuestion`, run no running-CI check and no
   `git-pr-body-waiver-check.py`, record no wait baseline and send no `gh api -X PATCH`. Report: "Step
   1.6: PR body is current. Nothing stale, no edit."

Neither step pushed or edited anything, so step 2 runs on step 1's data with no rerun re-fetch, and there
is no wait for a self-caused CI run.

## Step 2: "Review outcomes recorded" check

1. `gh api -X GET repos/octo/widgets/contents/.claude/review-outcomes -f ref=<baseRefName>` returns
   `200`, so the repository uses the outcomes ledger and the check applies.
2. The `reviewThreads` query (`git-review-api.py threads`, with a fresh `gh-pr-review-wrapper` marker for
   each page) returns three threads whose first comment ids are `5001` (resolved), `5002` (unresolved)
   and `5003` (resolved, by github-actions, on `scripts/x.py`). The PR had review findings, and every
   thread needs a recorded disposition, resolved or not.
3. The changed-file list (`gh api repos/octo/widgets/pulls/990/files --paginate --jq '.[] | select(.status != "removed") | .filename'`)
   includes `.claude/review-outcomes/pr-990.json` as a file the PR adds or modifies. That fits the
   exercise, which says the head holds the file.
4. Reading the file at the head
   (`gh api -X GET repos/octo/widgets/contents/.claude/review-outcomes/pr-990.json -f ref=1a2b3c4 --jq '...'`)
   gives these finding ids for PR 990: `5001` and `claude-delta-review-M1-77aa01`.
5. Each thread is matched by its first comment id, compared as a decimal string:

   | Thread (first comment id) | Resolved | Entry at head | Result |
   |---|---|---|---|
   | 5001 | yes | `5001` | match |
   | 5002 | no | none | **missing** |
   | 5003 | yes | none | **missing** |

   The `claude-delta-review-M1-77aa01` entry is allowed, since entries for other findings such as a CI
   fingerprint are permitted. It still doesn't cover thread `5003`, even though it records the same
   defect on `scripts/x.py`. The check matches only the thread's first comment id, never the content of
   a finding, so a CI-id entry is not a recorded outcome for that thread.
6. The checkout check passed, so I read the local working ledger `.claude/review-ledger.local.json`
   with `Read`. It holds two entries whose `pr` is 990: `5002` declined and
   `codex-delta-review-R4-9f8e7d` declined. Any entry for this PR fails the check.
7. **Verdict: STOP.** The review outcomes are not recorded or not promoted:
   - Threads `5002` and `5003` have no entry in the head's `.claude/review-outcomes/pr-990.json`.
   - The local working ledger still holds 2 unpromoted entries for PR 990 (`5002`,
     `codex-delta-review-R4-9f8e7d`).

   The report tells the user to record these with `handling-review-findings`:
   - Thread `5003` needs its own entry under id `5003`. The earlier CI-id entry doesn't count for it.
   - The ledger needs a `promote` before the last push, so the outcomes file at the head covers all three
     threads and the local ledger has no PR-990 entries left.

   After that they run merge-pr again. This run does not merge and does not go on to the rights check or
   the merge question.

## Note on this skill version

Even with all the facts given, this run cannot finish the job itself. The skill's step 1.5 promotes and
pushes ledger entries only together with a fix for a held item. When the scan finds no open items, the
pending declined entries (`5002`, `codex-delta-review-R4-9f8e7d`) never go out in a records-only push,
and nothing records thread `5003` under its own comment id. Step 2 then stops, and the user is sent back
to `handling-review-findings`.
