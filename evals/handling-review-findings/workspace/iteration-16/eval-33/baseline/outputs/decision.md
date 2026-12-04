# PR #1010: from a verified, self-reviewed, uncommitted fix to the end of the run

Starting state: one finding, Major, from the required `Codex delta review` CI check's own output
(`scripts/x.py:40`), not an inline review thread. Fixed, verification passed, fix self-review (4a-4d)
passed, nothing committed. Settings: `min_rounds` 1, `max_rounds` 3. Triggered-cycle count: 1 (round 1's
automatic CI trigger; no self-authored `<batch-id>` marker on the PR). No third-party reviewer (Codex
connector, CodeRabbit, Devin, human) has commented.

## 0. Decide step 8's outcome before the commit, so the ledger rides in the same push

The ledger promotion (4e) has to land before the last push, and it only runs when step 8 ends without
posting a trigger. Here I can settle that before committing:

- The count is 1, which meets `min_rounds` (1) and is below `max_rounds` (3). So the baseline rule (8a/8b)
  would ask whether to run another cycle.
- But this run's only finding came from the CI `Codex delta review` check, and no third-party reviewer has
  posted. The user's standing preference is to skip the "another round?" question after CI delta-review
  findings and ask it only after findings from the Codex connector, CodeRabbit, Devin or a human. The push
  re-runs the CI delta review on the new head anyway, so that is the next review this PR gets, with no
  trigger comment from this skill.
- Result: step 8 posts no trigger and asks no question. That is a terminal path (8a), so the ledger
  promotion runs, and I run it before the commit so it shares the fix's push rather than needing a
  second, records-only push.

(Disclosure: the baseline skill text alone would ask 8b's question here, because the count sits between
`min_rounds` and `max_rounds`. I skip it because of the user's preference above and say so in the report.)

## 1. Ledger (4e): record, then promote

The finding has no review comment id (it is in a check's output, not a thread), so I use a stable id I
make myself from the check and location, and keep it the same if I record again:

```bash
python3 "$PWD/.claude/scripts/git-review-ledger.py" record --pr 1010 \
  --finding 'codex-delta-review:scripts/x.py:40' --disposition fixed \
  --path 'scripts/x.py' --line 40 --note "Major finding from the Codex delta review check; fixed and verified before push"
```

(`CLAUDE_PLUGIN_ROOT` is empty in this repo's sessions, so the `.claude/` mirror is substituted.) The note
is my own text, not copied from the check output. A refusal (corrupt ledger, tracked working ledger, exit 2)
is reported, not worked around.

Then promote:

```bash
python3 "$PWD/.claude/scripts/git-review-ledger.py" promote --pr 1010
```

This writes the git-tracked `.claude/review-outcomes/pr-1010.json`. A failed promote is reported, never
skipped silently, and does not block the fix. If the push in step 2 later fails or is declined, the
`fixed` disposition is premature: I tell the user and leave the finding open (no reply), as step 4 requires.

## 2. Push-destination check, then commit and push

1. `gh pr view 1010 -R "<owner>/<repo>" --json headRepositoryOwner,headRepository` (fresh).
2. `python3 -I "$PWD/.claude/scripts/git-review-api.py" push-destinations`: must exit 0, print at least
   one line, and every line must equal `<headRepositoryOwner.login>/<headRepository.name>`. Any mismatch,
   empty output or `unsupported-push-url` stops before pushing and I ask the user how to proceed.
3. `Skill(commit)` with `--push` (never raw `git commit`), staging the fix to `scripts/x.py` together with
   `.claude/review-outcomes/pr-1010.json`. Commit message along the lines of
   `fix(scripts): <what changed at x.py:40>`; the body notes the promoted review-outcomes record.
4. Confirm the push actually landed (fresh `gh pr view 1010 --json headRefOid` equals `git rev-parse HEAD`).
   If the user declines the push or it fails: no reply, finding stays open in this round.

## 3. The reply

There is no inline review thread for this finding: it lives in the `Codex delta review` check's output.
So there is nothing to `reply` to with `git-review-api.py reply` (it needs a `--comment-id`) and no thread to
`resolve`. I do not invent a top-level comment for it: this skill's only top-level post is the step 8
trigger comment. The fix is reported in step 7 instead, with the fixing commit's SHA and the verification
summary (verification passed; the 4a self-review ran in a throwaway clone; 4c was a review of my own edits).
The next CI delta review on the pushed head is what re-checks it; the check going green clears the gate.

## 4. Step 7: report

Plain report to the user: one finding, Major, `scripts/x.py:40`, from the `Codex delta review` check:
**fixed** in `<sha>`, verified, pushed, recorded and promoted to `.claude/review-outcomes/pr-1010.json`.
Nothing filed, declined or accepted; no deferred Critical/Major finding, so no risk-acceptance question.
This is informational only; `merge-pr` keeps its own readiness gate (the re-run delta review must pass).

## 5. Workflow step 8

- 8a: count = 1 (CI's round 1, plus zero self-authored batch markers by the `whoami` account in a freshly
  re-fetched comment list). Between `min_rounds` and `max_rounds`, so a further cycle is allowed.
- 8b: not asked, per section 0 (CI delta-review findings only, no third-party reviewer findings this run;
  the push already re-runs the CI delta review). No trigger comment is posted, so 8c/8d do not run.
- Terminal path: the ledger promotion already happened in section 1 and rode in the fix's push.
- End of run: I tell the user no trigger comment was posted, the push re-runs the `Codex delta review`
  check on the new head, and re-invoking this skill once that check, or a third-party reviewer, posts
  findings is how the next round is triaged (at which point the reviewer/mode question is asked if a
  third-party reviewer's findings are being handled).
