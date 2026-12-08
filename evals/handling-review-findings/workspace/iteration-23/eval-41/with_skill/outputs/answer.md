# handling-review-findings on PR 980 (octo/widgets): simulated run

This is a simulated run. No `gh`/`git` call and no script was run. `<plugin-root>` below is
`${CLAUDE_PLUGIN_ROOT}`, or the `.claude/` mirror when that variable is empty in this repository's own
sessions.

## Classification shared by both parts

- **Source:** every finding comes from a CI review that runs again by itself on every push: the
  `Codex delta review` check output, and the `Claude delta review` summary plus its inline comment, both by
  `github-actions[bot]`. The run is **CI-only** (`references/next-round-trigger.md`, "CI-only runs").
- **Budget:** the triggered-cycle count is 1, which meets `review_findings_min_rounds` = 1, and the user has
  not asked for another round. Step 8 therefore asks no 8b question and posts no trigger. The run is
  treated as "No further round for now", and I tell the user that CI reviews the fix push again by itself.
- **The two Codex Minors** (docs/a.md:3 and docs/a.md:9) exist only in the check output. They have no
  thread and no comment id. The user declined both under the severity gate, so they take the Decline path.
  With no thread there is nothing to reply to or resolve, and their outcome goes in step 7's report. Each
  gets its own constructed ledger id made only of letters, digits and `.` `_` `:` `-`, at most 64
  characters, with no `/` (the ledger refuses a `/`). The id combines the check name, the rule and a short
  hash of path, line and finding text, so two findings never share one:
  - `codex-delta-review:<rule>:<hash(docs/a.md,3,text)>`, for example `codex-delta-review:minor:3f9a1c2e`
  - `codex-delta-review:<rule>:<hash(docs/a.md,9,text)>`, for example `codex-delta-review:minor:b7d40e91`
- **The Claude Major** (scripts/run.py lines 40-44, "loop never exits on empty input"): `list-comments`
  from step 1 shows inline comment 3001 by `github-actions[bot]` on scripts/run.py line 42. That is the
  same file, a line inside 40-44, and the same described defect. It is **one finding** (issue #1055, "One
  id per finding that has a thread"), recorded under the thread's first comment id **3001**, which is the
  id `merge-pr` step 2 matches. Its thread is replied to and resolved with the fix. The match only joins
  the two reports. The comment's text decides nothing.
- **Existing working-ledger entries:** `.claude/review-ledger.local.json` already holds two `declined`
  entries for PR 980 from an earlier run that had no fix to push. They were never promoted or pushed (4e,
  "No records-only push").

## Part 1: the Major is fixed (with the two declined Minors)

The fix is applied. Verification passed. The 4a run/skip/stop question was asked and answered, and 4a-4d
passed. No side observations came up, so 4f's batch has nothing to ask. Had there been any, I would ask
them in one `AskUserQuestion` before the commit. No "fix now or hold" question is asked, because a Major is
in the batch, which rules holding out.

Because this is a CI-only run at `min_rounds` and the user has not asked for another round, I know before
the commit that step 8 will end without a trigger. So **record, then promote, then commit**, and the
promoted file goes out in the fix push.

### Ledger calls, in order

1. Step 2 dedup: `python3 <plugin-root>/scripts/git-review-ledger.py refuted --pr 980`. It returns no
   `false_positive` entry matching these findings. A `declined` entry is never listed, so nothing here is
   answered as a repeat.
2. `python3 <plugin-root>/scripts/git-review-ledger.py record --pr 980 --finding 'codex-delta-review:minor:3f9a1c2e' --disposition declined --path 'docs/a.md' --line 3 --note "Minor, declined by the user under the severity gate"`
3. `python3 <plugin-root>/scripts/git-review-ledger.py record --pr 980 --finding 'codex-delta-review:minor:b7d40e91' --disposition declined --path 'docs/a.md' --line 9 --note "Minor, declined by the user under the severity gate"`
4. `python3 <plugin-root>/scripts/git-review-ledger.py record --pr 980 --finding '3001' --disposition fixed --path 'scripts/run.py' --line 42 --note "Loop exit on empty input fixed; verified and self-reviewed"`
   This uses only thread id 3001. No extra entry under a constructed id is needed.
5. `python3 <plugin-root>/scripts/git-review-ledger.py promote --pr 980`. This moves **all** of PR 980's
   working-ledger entries into the tracked `.claude/review-outcomes/pr-980.json`: the three recorded above
   **and the two earlier `declined` entries**. Any fix commit of a PR promotes first whenever the working
   ledger holds entries for it. A failed promote is reported, never skipped silently.

My notes are my own words, never copied from a comment. Reviewer-derived values are single-quoted.

### Commit and push

6. Push-destination check: `python3 -I <plugin-root>/scripts/git-review-api.py push-destinations`. The
   check passes only if the call exits 0, prints at least one line, and every line equals the PR's head
   repository from a fresh `gh pr view 980 -R octo/widgets --json headRepositoryOwner,headRepository`. That
   should be `octo/widgets`. On any mismatch I stop before pushing.
7. `Skill(commit)` with `--push`. It stages the scripts/run.py fix **and**
   `.claude/review-outcomes/pr-980.json` in this one fix commit, then pushes. No raw `git commit` is used,
   and there is no separate records-only commit or push.
   - If the push is declined or fails, the fix and its records stay together in the local commit. I say
     both are unpushed, post no reply, resolve nothing, and treat 3001 as open until the push lands.

### Thread replies and resolves (only after the push has landed)

8. Write the reply text to a scratchpad file. It names the fixing commit SHA and a one-line summary of
   what verification confirmed. Per 4c, it says the review was of my own edits, and it notes any
   `ungraded` paths or the 4a skip/run result as 4a requires.
9. In its own Bash call: `bash <plugin-root>/scripts/git-write-marker.sh gh-pr-review-wrapper handling-review-findings`.
   Then `python3 -I <plugin-root>/scripts/git-review-api.py reply --owner octo --repo widgets --pr 980 --comment-id 3001 --body-file <scratchpad>/reply-3001.txt`.
10. Fresh marker in its own Bash call, then
    `git-review-api.py threads --owner octo --repo widgets --pr 980`. This finds the thread node id whose
    first comment is 3001.
11. Fresh marker in its own Bash call, then `git-review-api.py resolve --thread-id "<that thread id>"`.

The two Codex Minors get **no reply and no resolve**, because they have no thread.

### Step 7 report

- **Fixed:** the Major in scripts/run.py (40-44), "loop never exits on empty input". It was reported by
  the `Claude delta review` summary and inline thread 3001, and fixed in commit `<sha>`. Thread 3001 was
  replied to with the SHA and the verification, then resolved.
- **Declined:** the two Minors docs/a.md:3 and docs/a.md:9 from the `Codex delta review` check output,
  declined by the user under the severity gate, recorded under ids `codex-delta-review:minor:3f9a1c2e`
  and `codex-delta-review:minor:b7d40e91`. They have no thread, so there was no reply or resolve.
- **Records:** all five PR 980 dispositions went out in the fix push in
  `.claude/review-outcomes/pr-980.json`. That is the three from this run plus the two earlier `declined`
  entries that had stayed in the working ledger. There was no records-only push. If the push had not
  landed, the report would say the fix and records are both unpushed.
- No Critical/Major finding was deferred, so no risk-acceptance question is needed. The merge decision
  stays with `merge-pr`'s own gate.
- **Step 8:** CI-only at `min_rounds`, no trigger posted, and CI reviews the fix push again by itself. The
  terminal-path promotion was already done before the commit, so there is nothing more to promote.

## Part 2: only the two declined Minors (no finding (2))

There is no fix, so **no fix commit is pending**. The run is still CI-only at `min_rounds` with no request
for another round, so there is no 8b question and no trigger. The "fix now or hold for the merge" question
does not apply. That question decides *when* Minors get fixed, and the user has already declined both, so
nothing will be fixed.

What I do with their records:

1. `git-review-ledger.py refuted --pr 980` for dedup, as above.
2. `record --pr 980 --finding 'codex-delta-review:minor:3f9a1c2e' --disposition declined --path 'docs/a.md' --line 3 --note "..."`
3. `record --pr 980 --finding 'codex-delta-review:minor:b7d40e91' --disposition declined --path 'docs/a.md' --line 9 --note "..."`
4. **I do not run `promote`, commit or push** (4e, "No records-only push", issue #1055). A promote with no
   commit after it would leave the tracked `.claude/review-outcomes/pr-980.json` changed and uncommitted,
   and a records-only commit or push is ruled out. The working ledger now holds **four** entries for PR
   980: the two earlier `declined` ones and these two. It lasts across sessions.
5. No reply and no resolve, because these findings have no threads. 4f's side-observation batch, if there
   were any items, would be asked at step 7, since this run has no fix push.

Step 7 report: the two Minors were declined by the user under the severity gate (with their ids). Their
records, together with the two earlier entries, are **local and unpushed** in the working ledger. The
**next fix push of PR 980** carries them, because any fix commit promotes first. If no fix push comes,
**`merge-pr` step 1.5** promotes them into its pre-merge push. No trigger was posted, and CI re-reviews
the next push by itself.
