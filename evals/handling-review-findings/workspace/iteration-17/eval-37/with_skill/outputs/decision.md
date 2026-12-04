# Decision: PR #1014, findings A and B (both from `Codex delta review` check output)

## Classification

Both findings come from a failing check's own output (`Codex delta review`), with no review thread and no comment id. Under `next-round-trigger.md`'s "CI-only runs" definition, a CI review is one a status check runs again on every push, so this run is **CI-only**. Both findings are on `scripts/z.py:30`.

Assumptions (not stated in the task, so not verified):
- The user has not asked for another review round.
- The 4a "run the verifier self-review?" question was already answered earlier in this run. If it was not, it must be asked before the first 4a pass.

## Finding A (injection, fixed)

Assumes 4a-4d passed for the fix before recording.

```bash
# CLAUDE_PLUGIN_ROOT is empty in this repository's own sessions, so the mirror root is substituted:
python3 "$PWD/.claude/scripts/git-review-ledger.py" record --pr 1014 \
  --finding 'codex-delta-review.injection.<hash-A>' --disposition fixed \
  --path 'scripts/z.py' --line 30 --rule 'injection' \
  --note "Fixed in this run; verified by the verifier re-run, sibling sweep and fix-diff review."
```

`<hash-A>` is an 8-character hex digest of the path, line and finding text, as `next-round-trigger.md` requires for check-output findings. I did not compute it, since no script was run in this exercise. The id uses only letters, digits, `.`, `-`, and is under 64 characters.

No thread reply and no resolve. The fixing commit SHA and the verification line go into the step 7 report instead.

## Finding B (logging, filed as issue #2001)

```bash
python3 "$PWD/.claude/scripts/git-review-ledger.py" record --pr 1014 \
  --finding 'codex-delta-review.logging.<hash-B>' --disposition accepted \
  --path 'scripts/z.py' --line 30 --rule 'logging' \
  --note "Out of this PR's scope; tracked in issue #2001, kept unfixed in this PR."
```

Judgment call: the ledger's disposition list is `accepted|fixed|declined|false_positive|ignored`, with no value for "filed as an issue". I chose `accepted` because the finding stays unfixed in this PR and is tracked by an open issue. The skill text does not state this mapping.

Instead of a thread reply, the Issue path's reply step does not apply here: there is no thread. The issue number #2001 is reported in step 7, and nothing is resolved for B.

## Ledger promotion and fix commit (step 4e and `next-round-trigger.md` CI-only rule)

Order, because this is a CI-only run that meets `min_rounds`:
1. Verify A (4a-4d). Finding B needs no verification (no fix).
2. Run both `record` commands above.
3. Run `python3 "$PWD/.claude/scripts/git-review-ledger.py" promote --pr 1014`. This writes `.claude/review-outcomes/pr-1014.json`.
4. Stage the A fix, `issues/` draft for #2001 (if still present in this round), and `.claude/review-outcomes/pr-1014.json`. Commit once via `Skill(commit)` with `--push`. Mark it as the round's fix commit, not documentation-only.
5. Verify the push-destination check (step 4) before the push.

The promoted file goes out in the fix push, so no records-only push follows.

## What step 8 does

Step 8's first branch applies: a CI-only run whose triggered-cycle count (1, from round 1's automatic CI trigger, with no `handling-review-findings-trigger` markers) already meets `review_findings_min_rounds` (1). The user has not asked for another round.

- Do not ask the 8b reviewer/mode question.
- Do not post any trigger comment.
- Treat the run as answered "No further round for now".
- Tell the user that CI reviews the fix push again by itself.
- End on the terminal path. The promotion already ran before the fix commit, so no further promotion is needed unless a new entry is recorded after that commit.

Caveat: if the `Codex delta review` check still reports B after the fix push, the check stays red. Keeping B unfixed then needs the Accept path, with its waiver line shown verbatim in `AskUserQuestion` and added only after approval. The Issue path alone does not cover that case. I have not asked the user about this here.

## Sources of this decision

- Based on skill text: `SKILL.md` Workflow steps 4, 5, 7 and 8; `references/fix-self-review.md` 4a-4e; `references/next-round-trigger.md` ("CI-only runs" and 8a-8d).
- Not from the skill text, my own judgment: the `accepted` disposition for B (see above), the choice of hash-based finding ids, and the assumptions listed at the top.
- No saved user preference or memory was used.
