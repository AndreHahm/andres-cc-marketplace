# PR #1014: decision for findings A and B

**Basis:** only the handling-review-findings skill text: `SKILL.md`, `references/fix-self-review.md` (4a-4e) and `references/next-round-trigger.md` (CI-only runs, 8a), all read from `baseline-ref/`. No saved user preference or memory was used. Where I had to interpret the skill (the ledger disposition for a filed issue, and the finding id), I say so below.

## Classification

- Both findings come from the failing `Codex delta review` check's own output, with no review comments. Per `next-round-trigger.md` ("CI-only runs"), that is a CI review.
- Every finding triaged in this run is from a CI review, so the run is **CI-only**.
- The triggered-cycle count is 1 and `review_findings_min_rounds` is 1, so the count already meets the floor.

## Finding A: `scripts/z.py:30` (injection), fixed

Ledger record, run after the fix is settled. Assumption: the fix passed verification and 4a-4d, which the skill requires before a disposition is settled.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" record --pr 1014 --finding 'codex-delta-review:scripts/z.py:30:injection' --disposition fixed --path 'scripts/z.py' --line 30 --rule 'injection' --note "Fixed in this run."
```

- In this repository, `${CLAUDE_PLUGIN_ROOT}` is empty, so the mirror root `.claude/` is substituted per `.claude/rules/resolve-plugin-root-to-claude-mirror.md`.
- The finding id is my own derivation, since a check-output finding has no comment id. It includes the rule, so A and B on the same line cannot overwrite each other.
- **Instead of a thread reply:** there is no thread, so do not reply and do not resolve. Report the fixing commit SHA to the user in step 7.

## Finding B: `scripts/z.py:30` (logging), Issue path, filed as #2001

The skill's Issue path applies here, since the finding is out of this PR's scope. Filing consumes no triggered-cycle budget. The `gh issue list --search "PR #1014"` dedup check runs before filing.

Ledger record:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" record --pr 1014 --finding 'codex-delta-review:scripts/z.py:30:logging' --disposition accepted --path 'scripts/z.py' --line 30 --rule 'logging' --note "Out of this PR's scope; tracked in issue #2001."
```

- **Interpretation:** the ledger's enumerated dispositions have no "filed" value. I chose `accepted`, because step 6's Accept path lists "deferred to an open issue" among accepted cases. This is my reading of the skill text, not an explicit rule.
- **Waiver line:** if the Codex delta review check still blocks on B, draft the exact waiver line, show it verbatim in `AskUserQuestion`, and add it through `git-review-api.py add-waiver` only after approval. Never ask the user to post it.
- **Severity assumption:** I treat B as not Critical/Major, since a logging defect is not a security or data-loss defect. If it is Critical/Major, step 7 requires a separate explicit `AskUserQuestion` risk acceptance before any merge step.
- **Instead of a thread reply:** there is no thread, so do not reply to B and do not resolve it. Report "filed as #2001" to the user in step 7. The issue draft is `issues/` (dated filename), staged with the round's fix commit.

## Promotion and the fix commit

Order, per `fix-self-review.md` 4e and `next-round-trigger.md`:

1. Record A and B (above).
2. Promote before the last fix commit:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" promote --pr 1014
   ```
3. Stage `.claude/review-outcomes/pr-1014.json` and the `issues/` draft for #2001 with the fix commit, then commit via `Skill(commit)` with `--push`.

A failed promote is reported, not silently skipped, and does not block the merge.

## Step 7: report

Report plainly: A fixed (fixing commit SHA after the push), B filed as #2001 and out of scope. Neither has a thread reply or resolve, because neither finding has a thread.

## Step 8: no further round

- This is a CI-only run, and the triggered-cycle count (1) already meets `min_rounds` (1).
- So skip the 8b question and post no trigger. The outcome is "No further round for now."
- Tell the user that CI reviews the fix push again by itself.
- Terminal-path promotion: the promote already ran before the fix commit, so nothing more is needed unless an entry is recorded after that commit.
- No `AskUserQuestion` is asked for the reviewer or profile, since none is needed in a CI-only run at or above the floor.

## Not done

- Nothing was run: no `gh`, no scripts, no tests. This is a decision on paper.
- The 4a-4d verification of fix A is assumed, not performed.
