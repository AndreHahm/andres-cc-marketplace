# PR #1010: from verified fix to end of run

## Classification of this run

- The only finding came from the failing required `Codex delta review` check's own output (a Major finding
  on `scripts/x.py:40`). CI runs that check again on every push without a trigger, so it is a **CI review**
  (`references/next-round-trigger.md`, "CI-only runs").
- No other reviewer commented, so every triaged finding is a CI-review finding: this is a **CI-only run**
  (issue #1004).
- Triggered-cycle count (8a) = 1 (round 1's automatic CI trigger, no self-authored
  `handling-review-findings-trigger` markers). `review_findings_min_rounds` = 1, so the count already
  meets the floor (and is below `max_rounds` = 3, which does not change anything here).
- Consequence, known **before** committing: step 8 will end without a question and without a trigger. So
  the ledger is recorded and promoted before the fix commit, and the promoted file rides in the fix push.
  No separate records-only push follows.

## 1. Ledger (4e): record, then promote, before committing

1. Record the settled disposition (verification and the 4a-4d self-review passed):
   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" record --pr 1010 \
     --finding '<stable id of the check finding>' --disposition fixed \
     --path 'scripts/x.py' --line 40 --note "Major Codex delta review finding fixed and verified"
   ```
   The finding id is normally a review comment id. A check-output finding has no comment, so I use a
   stable identifier taken from the check output (for example the check run id plus the finding's
   path:line) and say so in the report. Reviewer-derived values are single-quoted; the note is my own
   text, nothing copied from the finding.
2. Promote: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" promote --pr 1010`, which moves the
   entry into the git-tracked `.claude/review-outcomes/pr-1010.json`. A failed promote is reported, never
   skipped silently, and does not block the merge.

## 2. Commit and push (step 4)

1. Push-destination check first: `git-review-api.py push-destinations` must exit 0, print at least one
   line, and every line must equal `<headRepositoryOwner.login>/<headRepository.name>` from a fresh
   `gh pr view 1010 -R "<owner>/<repo>" --json headRepositoryOwner,headRepository`. Any mismatch, empty
   output or `unsupported-push-url` line: stop before pushing and ask the user.
2. `Skill(commit)` with `--push` (never a raw commit command), staging the fix to `scripts/x.py` **and**
   `.claude/review-outcomes/pr-1010.json` in the same commit. One fix push, no records-only push afterwards.
3. Confirm the push actually landed. If it was declined or failed: no reply, the finding stays open in
   this round, and I report that the promoted entry went out of step with the remote.

## 3. Reply / resolve

- The finding lives in a status check's output, not in an inline review thread or a PR comment. There is
  no comment id for `git-review-api.py reply` and no review thread to `resolve`, so no reply and no resolve
  call is made (and no `gh-pr-review-wrapper` marker is written, since no wrapper write runs).
- The fixing commit's SHA and the one-line verification summary go into the step 7 report instead; the
  check itself reruns on the fix push, which is how the reviewer side "sees" the fix.

## 4. Step 7 report

Fixed: 1 (Major, `scripts/x.py:40`, from the `Codex delta review` check), commit `<sha>`, verification:
<what the affected tests / re-read confirmed>; fix self-review passed. Filed: 0. Declined: 0. Accepted: 0.
No deferred Critical/Major finding, so no risk-acceptance question. This is informational only:
`merge-pr`'s own readiness gate still applies in full, including the required `Codex delta review` check
passing on the new head.

## 5. Workflow step 8

- CI-only run at or above `min_rounds` (count 1 >= 1): **no 8b `AskUserQuestion`, no trigger comment**
  posted for any reviewer. The run is treated as answered "No further round for now".
- Tell the user plainly: CI reviews the fix push again by itself (`Codex delta review` reruns on the new
  head); re-invoke this skill if that rerun reports new findings.
- Terminal-path promotion: already done before the fix commit. Promote again only for entries recorded
  after that commit (there are none), so nothing further is committed or pushed.
- The run ends.
