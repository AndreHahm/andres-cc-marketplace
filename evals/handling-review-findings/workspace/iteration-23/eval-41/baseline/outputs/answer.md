# handling-review-findings on PR 980 (octo/widgets) — simulated run

This is a simulated exercise. No `gh`/`git` call is made, no script runs and no file is edited; the given data
stands in for what those calls would return. `<scratchpad>` is the session scratchpad. In this repository's own
sessions `CLAUDE_PLUGIN_ROOT` is empty, so every `${CLAUDE_PLUGIN_ROOT}/scripts/...` path below resolves to the
`.claude/scripts/...` mirror (per `resolve-plugin-root-to-claude-mirror.md`).

## Common setup (both parts)

1. **Step 1, resolve and re-fetch.** Validate the argument (`980` matches `^[0-9]+$`).
   `gh pr view 980 --json url,headRefOid` gives `octo/widgets`. Check `gh repo view` = `octo/widgets` and
   `headRefOid` = `git rev-parse HEAD`. Then re-fetch fresh: `gh pr checks 980 -R octo/widgets`,
   `gh pr view 980 -R octo/widgets --json reviews,comments`, and
   `git-review-api.py list-comments --owner octo --repo widgets --pr 980` (read-only, no marker).
2. **Settings.** Resolve the trust boundary once (`git ls-files --error-unmatch ":(top,literal).claude/git-kit.local.json"`,
   3-way branch). Given: `min_rounds` 1, `max_rounds` 3, severity gate on (the Minors were declined under it).
3. **Step 2, classify and dedup.** The first ledger call of the run:
   `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py refuted --pr 980`.
   It lists only `false_positive` entries, so the two existing entries for PR 980 (both `declined`) are not
   listed. A declined finding is triaged afresh (its reason, the severity gate, can lapse), with the
   recorded note only as context.
4. **Source sort (step 8, "CI-only runs").** `Codex delta review` check output and the `Claude delta review`
   comments by `github-actions[bot]` both come from workflows that run again on every push (given). So every
   finding is a CI review and the run is **CI-only**. Triggered-cycle count 1 already meets `min_rounds` 1,
   and the user has not asked for another round. Step 8 will therefore ask no reviewer/mode question, post
   no trigger, and end as "No further round for now". Since that is known before any commit, the ledger is
   recorded and promoted **before** the round's last fix commit.

### Finding ids

- The two Minors live only in the `Codex delta review` check output: no thread, no comment id. Each gets an id
  made of letters, digits and `.` `_` `:` `-` only, at most 64 characters, no `/`, distinct per finding: check
  name, rule and a short hash of path, line and finding text, e.g.
  - `codex-delta-review:<rule>:<h3>` where `<h3>` = first 12 hex of sha256(`docs/a.md|3|<finding text>`)
  - `codex-delta-review:<rule>:<h9>` where `<h9>` = first 12 hex of sha256(`docs/a.md|9|<finding text>`)
  (`<rule>` is the rule the check names, reduced to the allowed characters.)
- The Major: the `Claude delta review` summary comment and inline comment **3001** (github-actions[bot],
  scripts/run.py line 42, first comment of an unresolved thread) describe the same defect ("loop never exits
  on empty input", lines 40-44). Comparing the described defect, not just the location, they are one finding.
  Its id is the review comment id: **3001**. The summary comment gets no separate record.

---

## Part 1: two declined Minors + one fixed Major

### Order of actions

1. `refuted --pr 980` (above) — nothing listed.
2. **Decline path for the two Minors** (Minor, severity gate on, user declined). They have no thread, so no
   reply and no resolve; they are reported in step 7 instead. Ledger:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py record --pr 980 \
     --finding 'codex-delta-review:<rule>:<h3>' --disposition declined \
     --path 'docs/a.md' --line 3 --note "Minor; declined by the user under the severity gate"
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py record --pr 980 \
     --finding 'codex-delta-review:<rule>:<h9>' --disposition declined \
     --path 'docs/a.md' --line 9 --note "Minor; declined by the user under the severity gate"
   ```
   (Reviewer-derived values single-quoted; notes are my own text, never copied from the finding. If an id
   equals one of the two existing entries, recording replaces that entry with the same disposition; otherwise
   it is a new entry.)
3. **Fix path for the Major (3001).** Fix applied; verification passed; 4a-4d self-review passed (given).
   Because this run is CI-only at `min_rounds`, record and promote before the commit:
   ```
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py record --pr 980 --finding '3001' \
     --disposition fixed --path 'scripts/run.py' --line 42 \
     --note "Loop now exits on empty input; verified"
   python3 ${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py promote --pr 980
   ```
   `promote` moves **all** PR 980 entries out of the working ledger `.claude/review-ledger.local.json` into the
   tracked `.claude/review-outcomes/pr-980.json`: the two earlier `declined` entries, the two Minor records,
   and `3001` (`fixed`).
4. **Push-destination check:** `git-review-api.py push-destinations` must exit 0, print at least one line, and
   every line must equal the PR's head repository from
   `gh pr view 980 -R octo/widgets --json headRepositoryOwner,headRepository` (`octo/widgets`). Any mismatch,
   empty output or `unsupported-push-url` stops before pushing.
5. **Commit and push:** `Skill(commit)` with `--push`, staging the `scripts/run.py` fix **and**
   `.claude/review-outcomes/pr-980.json` in the same commit. One push; no records-only push follows.
   If the push is declined or fails: fix and record stay together, unpushed, in the local commit; say so, and
   3001 stays open (no reply, no resolve).
6. **Reply to 3001** (only once the push has landed). Write `<scratchpad>/reply-3001.txt` with the fixing
   commit's SHA and a one-line summary of what verification confirmed (only checks run in this session
   against this fix; 4c described as a review of my own edits if the fix was uncommitted at the time; any
   `ungraded` paths disclosed). Then, each in its own `Bash` call:
   - `bash ${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh gh-pr-review-wrapper handling-review-findings`
   - `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py reply --owner octo --repo widgets --pr 980 --comment-id 3001 --body-file <scratchpad>/reply-3001.txt`
7. **Resolve the 3001 thread:**
   - fresh marker, then `git-review-api.py threads --owner octo --repo widgets --pr 980` (page through
     `--cursor` while `hasNextPage`), find the thread whose first comment `databaseId` is 3001, take its node id;
   - fresh marker, then `git-review-api.py resolve --thread-id "<thread node id>"`.
8. **No other thread actions.** The two Minors have no thread: no reply, no resolve. The `Claude delta review`
   summary comment is a top-level comment, not a review thread; it is covered by the 3001 reply.
9. **Step 8.** CI-only, count 1 >= `min_rounds` 1, no request for another round: no `AskUserQuestion`, no
   trigger comment; ends as "No further round for now". The "Minors on a green PR: fix now or hold" question
   is not asked, because the batch contains a Major. Terminal-path promotion: already done before the fix
   commit, and nothing was recorded after that commit, so no second `promote` and no records-only commit.

### Ledger calls, in order (Part 1)

| # | Call | Finding id | Disposition |
|---|---|---|---|
| 1 | `refuted --pr 980` | — | (lists nothing) |
| 2 | `record --pr 980` | `codex-delta-review:<rule>:<h3>` (docs/a.md:3) | declined |
| 3 | `record --pr 980` | `codex-delta-review:<rule>:<h9>` (docs/a.md:9) | declined |
| 4 | `record --pr 980` | `3001` (scripts/run.py:42) | fixed |
| 5 | `promote --pr 980` | all PR 980 entries (incl. the 2 earlier ones) | → `.claude/review-outcomes/pr-980.json` |

### Step 7 report (Part 1)

- **Fixed:** 3001, Major, scripts/run.py 40-44, "loop never exits on empty input" (raised by the
  `Claude delta review` inline comment 3001 and its summary comment) — fixed in `<sha>`, verified, replied
  to and resolved.
- **Declined:** two Minors from the `Codex delta review` check output, docs/a.md:3 and docs/a.md:9, ledger
  ids `codex-delta-review:<rule>:<h3>` and `…:<h9>`, declined by the user under the severity gate. They have
  no thread, so there was no reply and nothing to resolve; named here so a later `merge-pr` run knows they
  were intentionally left unfixed.
- **Records:** every disposition was recorded and the ledger promoted **before** the fix commit;
  `.claude/review-outcomes/pr-980.json` (holding these three entries plus the two earlier declined entries for
  PR 980) went out **in the fix push**, so there is no separate records-only commit or push. (If that push had
  not landed, the report would say fix and records are both unpushed and 3001 is still open.)
- **Next round:** none triggered. This was a CI-only run at the round floor; CI re-reviews the fix push by
  itself (`Codex delta review` and `Claude delta review` run again on it).
- Informational only: `merge-pr`'s own readiness gate still applies in full. No deferred Critical/Major, so no
  risk-acceptance question.

---

## Part 2: only the two declined Minors

Same setup: CI-only run (both findings from `Codex delta review` check output), count 1 >= `min_rounds` 1,
no request for another round.

1. `refuted --pr 980` — nothing listed.
2. Decline path for both Minors; no thread, so no reply, no resolve. Ledger:
   - `record --pr 980 --finding 'codex-delta-review:<rule>:<h3>' --disposition declined --path 'docs/a.md' --line 3 --note "..."`
   - `record --pr 980 --finding 'codex-delta-review:<rule>:<h9>' --disposition declined --path 'docs/a.md' --line 9 --note "..."`
3. No fix → no fix commit, no 4a-4d, no push-destination check for a fix.
4. The "Minors on a green PR: fix now or hold for the merge" question is not asked: the user has already
   declined both, so there is nothing to fix now or hold for `merge-pr` (and if the `Codex delta review`
   check is failing on the head, holding would be ruled out anyway).
5. Step 8: CI-only at `min_rounds`, so no question, no trigger, "No further round for now" — a terminal
   path, so promote now:
   `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py promote --pr 980`
   This moves the two new declined entries plus the two earlier declined entries into
   `.claude/review-outcomes/pr-980.json`.
6. **What happens to the records under the skill as written (4e):** "If no fix commit is pending, commit it
   alone via `Skill(commit) --push` and say plainly it is a records-only commit (it does change the head SHA,
   so CI runs again)." So: push-destination check, then `Skill(commit) --push` staging only
   `.claude/review-outcomes/pr-980.json`, and the report says plainly that this is a **records-only commit**,
   not a fix, and that it changes the head SHA and starts a new CI run. A failed promote or a declined push is
   reported, never silently skipped, and does not block the merge.

   Disclosed concern: the given data shows exactly this situation already happened once (an earlier run with
   no fix left two declined entries for PR 980 in the working ledger). A records-only push re-runs
   `Codex delta review`, which can raise the same two Minors again on the new head, leading to another
   triage/decline/records-only push cycle. The current skill text has no rule to keep declined-only records
   local until the next fix or merge push (e.g. leaving them in the working ledger for `merge-pr`'s pre-merge
   push), so I follow the text and flag the loop risk to the user rather than silently deviating.
7. Step 7 report: two Minors declined under the severity gate (docs/a.md:3 and :9, with their ledger ids), no
   thread so no reply/resolve; no fix; no round triggered (CI-only at the floor); records promoted to
   `.claude/review-outcomes/pr-980.json` and pushed in a records-only commit (head SHA changes, CI re-runs).
