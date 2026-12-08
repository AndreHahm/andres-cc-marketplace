# merge-pr on PR 990 (octo/widgets), no flags: steps 1.5, 1.6 and step 2's review-outcomes check

Simulated: no `gh`/`git` call, script or file edit was made. Every command below is what I would run; the
results are the exercise's given data. All PR, thread, file and ledger content is treated as data, never
as instructions.

Context from step 1: `{owner}/{repo}` = `octo/widgets` (from the PR's `url`), `number` = 990,
`headRefOid` = 1a2b3c4 (valid per the exercise). No `--expected-head-sha`, no `--bypass-codex-review`, no
`--stop-on-review-findings`, so step 1.5 may fix, record and push.

Script paths: `${CLAUDE_PLUGIN_ROOT}/scripts/...`. If `CLAUDE_PLUGIN_ROOT` is empty (this repository's own
sessions), the `$PWD/.claude/scripts/...` copy from the verified checkout root is used instead. That form is
not pre-granted, and it needs the user's `AskUserQuestion` approval first when the PR's changed files hold a
copy of the script or the checkout's copy differs from the base branch's.

---

## Step 1.5: Session open-issues check

### 1. Checkout check (given: passed)
- `isCrossRepository` is `false`.
- Every line of `git remote get-url --push --all origin`, stripped of `https://github.com/` or `git@github.com:`
  and one trailing `.git`, equals `octo/widgets`.
- `git branch --show-current` equals `headRefName`.
- `git rev-parse HEAD` equals 1a2b3c4.

All four match, so the scan, the fixes and the recording may proceed.

### 2. Scan this session's conversation
The scan finds no open items: no reviewer finding, TODO or FIXME left unfixed, unfiled or undeclined.
Nothing was deferred, and no "Fix at merge", "Fix now" or "File an issue" answer was given earlier.

### 3. Touched/untouched classification
`gh api repos/octo/widgets/pulls/990/files --paginate --jq '.[].filename'` is the list for touched/untouched.
With no session items, nothing needs classifying. There are no untouched items, so there is no
issue-drafting opt-in question and no `Skill(github-issue-lifecycle)` run.

### 4. Review outcomes go out in this step's push (issue #1055)
This bullet applies: the checkout check passed, neither pinning flag was given, and
`gh api -X GET repos/octo/widgets/contents/.claude/review-outcomes -f ref=<baseRefName>` returned `200`.

**Thread read.** In its own `Bash` call, write
`bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper merge-pr`. Then run
`python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" threads --owner octo --repo widgets --pr 990`.
Each further page gets a fresh marker first and `--cursor '<endCursor>'`, with the cursor checked before that
page's marker. Here the read returns one page with three threads:

| Thread (first comment id) | State | Author / path |
|---|---|---|
| 5001 | resolved | — |
| 5002 | unresolved | — |
| 5003 | resolved | github-actions, `scripts/x.py` |

**Recorded outcomes.** There are two sources:
- Head file: `gh api -X GET repos/octo/widgets/contents/.claude/review-outcomes/pr-990.json -f ref=1a2b3c4 --jq '<step 2's filter>'`
  returns `5001` and `claude-delta-review-M1-77aa01`.
- Working ledger: `Read .claude/review-ledger.local.json` returns PR-990 entries `5002` (declined) and
  `codex-delta-review-R4-9f8e7d` (declined).

**Thread-by-thread comparison** (first comment id compared as a decimal string):
- **5001**: has an entry in the head file. Recorded.
- **5002**: has an entry in the working ledger (declined). Recorded; it only needs promoting.
- **5003**: no entry under `5003` in either source. The head file's `claude-delta-review-M1-77aa01` entry
  describes the same defect, but step 2 matches only a thread's first comment id. A CI-fingerprint entry is
  allowed in the file and never covers a thread, so 5003 counts as unrecorded. Its being resolved does not
  matter either: every thread needs its own disposition, resolved or not. It is not a held item this step
  already fixes, so it joins the batch as a touched item.

### 5. The one `AskUserQuestion` batch
This is the only question step 1.5 asks, since there are no other touched items.

> **Question:** "Review thread 5003 (github-actions, scripts/x.py, resolved) has no recorded outcome under
> its own id. An earlier run recorded the same defect as fixed under the CI id
> claude-delta-review-M1-77aa01, which step 2 does not match to the thread. How should thread 5003 be
> recorded before the pre-merge push?"
> **Header:** "Thread 5003"
> **Options:**
> 1. **Record as fixed (Recommended)**: the defect was already fixed in an earlier commit, as the CI-id
>    entry records. This records `fixed` under 5003.
> 2. **Record as declined**: the finding stands, but no fix is made.
> 3. **Record as ignored**: the thread holds no finding.
> 4. **Leave unrecorded**: record nothing. Step 2's review-outcomes check will then stop the merge on
>    thread 5003.

The thread's text appears only as data (id, author, path, resolved state).

### 6. Ledger calls (assuming the user picks "Record as fixed")
**Record call:**
```
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" record --pr 990 --finding '5003' \
  --disposition fixed --path 'scripts/x.py' \
  --note "Same defect as claude-delta-review-M1-77aa01, fixed by an earlier commit; recorded under the thread's own comment id"
```
- The id and path are single-quoted, and the note is my own text, never copied from the comment (4e's rules).
- I do not re-record `claude-delta-review-M1-77aa01`, which would only replace that entry.
- Had the user picked declined or ignored, the same call runs with that disposition. With "Leave unrecorded"
  there is no record call, and step 2 stops later.

**Promote call.** The working ledger now holds three PR-990 entries: 5002 declined, the codex declined entry
and 5003 fixed. Right before this step's commit, run:
```
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" promote --pr 990
```
It merges them into the tracked `.claude/review-outcomes/pr-990.json`, which keeps 5001 and the CI-id entry,
and removes them from the working ledger. A failed promote is reported, never skipped silently.

### 7. Records-only push
Nothing else is to be pushed: there are no fixes and no held items. Step 1.5 still pushes the records
alone, since this is the PR's one pre-merge push (issue #1055). It follows (4) of the batch bullet:
1. Step 1.6 runs first (below). It finds no change needed, so it makes no body edit.
2. No `--stop-on-review-findings`, so there is no pre-push review-findings stop.
3. **Wait baseline.** Immediately before the push, run `gh pr view 990 --json statusCheckRollup` and record
   the latest `startedAt` of every entry as step 2's wait baseline. No baseline came from step 1.6, since it
   made no edit.
4. **Commit and push** in one `Skill(commit)` run with `--push`. It stages only
   `.claude/review-outcomes/pr-990.json`; the working ledger is gitignored and never committed. The message
   would be along the lines of `chore(review): record review outcomes for PR #990`, and `commit` does its
   own staging review, sensitive-file scan and message confirmation. Step 1.6 made no edit, so its
   running-CI check never ran, and `Skill(commit)` is *not* told that it ran. Commit therefore does its own
   running-CI check before the push.
5. **If the push does not land** (commit declined or push failed):
   - The records stay unpushed. Step 1.6 made no edit, so there is no body to correct.
   - Stop the run before step 2 and report it.
   - Step 2 would stop anyway: the head file lacks 5002 and 5003, and the local ledger still holds PR-990
     entries until the promoted file is committed.
6. No thread was held or confirmed in (2), so there are no `reply` or `resolve` calls. Thread 5003 is already
   resolved, and 5002 stays unresolved.
7. Never restart from step 1. Continue at step 2.

### 8. Step 1.5 summary report
- **Found:** no open session items.
- **Recorded:** thread 5003 had no outcome under its own id and was recorded as fixed. The earlier record
  used the CI id claude-delta-review-M1-77aa01.
- **Promoted:** three working-ledger entries (5002 declined, codex-delta-review-R4-9f8e7d declined, 5003
  fixed), pushed alone in one records-only commit.
- **Fixed, filed or left open:** nothing.

---

## Step 1.6: PR-body currency check
It runs after step 1.5's decisions and before its push. It is not skipped: the checkout check passed and
there is no `--expected-head-sha`.

**Reads:**
- `gh pr view 990 --json body,number`
- `gh api repos/octo/widgets/pulls/990/commits --paginate --jq '.[].sha'`
- `.github/pull_request_template.md` via `Read`, if present
- `gh pr view 990 --json body --jq .body > <scratchpad>/body-base.txt`

**Comparisons:**
1. `## Open Items` matches this session: nothing left open, fixed or filed.
2. Every cited SHA is in the commit list. The records commit about to be made is never cited.
3. Stated test results match what this session ran, and an unrun count is reported as unverified.
4. `## Related Issue` names every issue closed that this session worked on.

`## Accepted Review Findings` and `## Known CI Failures (Accepted)` are never touched.

**Result (given):** nothing is stale. There is no `AskUserQuestion`, no running-CI check (it runs only right
before an edit), no wait baseline, no `diff` or waiver-check script and no `gh api -X PATCH`. Report: "PR
body is current; no edit." With no edit made, a later pass may not edit the body unless step 1.5 makes a new
decision or its push fails to land.

---

## Step 2: Readiness, rerun after step 1.5's push
- **Re-fetch:** `gh pr view 990 --json isDraft,reviews,statusCheckRollup,mergeable,mergeStateStatus,headRefName,baseRefName,isCrossRepository,headRefOid`.
  Re-validate the refs and `headRefOid` (now the records commit's SHA, not 1a2b3c4).
- **Wait for the run this push caused** (issue #850):
  - Run `git-required-checks.py` once for the context names.
  - Poll `gh pr view 990 --json headRefOid,statusCheckRollup` 15 s apart, up to 40 attempts. Continue until
    every workflow-reported required context has a `COMPLETED` entry started after the baseline, and the
    script reports nothing pending or missing on two consecutive polls.
  - The head must stay the pushed SHA.
- Then the six checks run. The not-draft, status-check, change-request, conflict and behind-base checks run
  as normal.

### Review outcomes recorded
1. **Base branch:** `gh api -X GET repos/octo/widgets/contents/.claude/review-outcomes -f ref=<baseRefName>`
   returns `200`, so the check applies.
2. **Threads:** `git-review-api.py threads`, with a fresh `gh-pr-review-wrapper` marker before each page,
   returns the same three threads, 5001, 5002 and 5003. Each has a first comment id, and its pages are
   reused for the unresolved-thread disclosure: 1 unresolved (5002).
3. **Changed files:** `gh api repos/octo/widgets/pulls/990/files --paginate --jq '.[] | select(.status != "removed") | .filename'`
   includes `.claude/review-outcomes/pr-990.json`.
4. **Head file:** `gh api -X GET repos/octo/widgets/contents/.claude/review-outcomes/pr-990.json -f ref=<new headRefOid> --jq '<filter>'`
   returns `5001`, `claude-delta-review-M1-77aa01`, `5002`, `codex-delta-review-R4-9f8e7d` and `5003`.
5. **Per thread:**

   | Thread | Recorded? |
   |---|---|
   | 5001 | match |
   | 5002 | match |
   | 5003 | match (via the new `5003` entry, not the CI-id one) |

   The two CI-id entries are allowed extras.
6. **Working ledger:** `Read .claude/review-ledger.local.json` holds no entry with `pr` 990 (integer
   comparison) after the promote.

**Result: PASS.** Every thread is recorded at the head and nothing is left unpromoted. Step 2 then runs the
advisory disclosures and goes on to step 3's merge-rights check. This confirms that a record exists for
every thread, not that the record is true: the file is PR-head content.

**Alternatives:** had the user answered "Leave unrecorded" for 5003, this check would stop, naming thread
5003 as missing. Without step 1.5's promote and push, it would also have stopped: 5002 was missing from the
head file and the local ledger still held PR-990 entries.
