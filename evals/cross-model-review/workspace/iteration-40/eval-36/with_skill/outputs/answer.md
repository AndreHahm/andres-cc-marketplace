# Answers: cross-model-review, scoped run with a partial-inspection Codex pass

Sources: `plugins/git-kit/skills/cross-model-review/SKILL.md` (SKILL), `references/resolver-failure-handling.md` (RFH), `references/scoped-review.md` (SR).

## 1. What happens to batch 1's two Codex findings?

They are kept and merged. Batch 1's Phase 1 Codex envelope is a partial inspection, not a failure. SKILL, Codex dispatch resolver step 2: "one with findings is a partial inspection (`partial_inspection` on stderr), never a failure: keep its findings and do not count its slices as completed." RFH, "Findings from a pass that could not read the workspace (issue #689)": such a pass is "partially inspected: keep its findings and merge them as usual, record in `inspection_limits` that this Codex pass did not read the workspace." The two findings go through Phase 3's normal merge, dedupe and tiering (SKILL, Phase 3). The `inspection_limits` entry must say that batch 1's Codex pass did not read the workspace.

## 2. Does it trigger resolver step 2, step 3, or a retry this round?

None of them. RFH, same section: "It is not a typed failure: it never reaches resolver step 2 or step 3, and it is never retried this round." SKILL, resolver step 2 says the same. The timeout retry in SR section 4 applies only to a `timeout` typed failure, which this is not. Batch 1's slices are simply left not completed, so a later round reviews them again.

## 3. Completed slice names and the round-two flags

Phase 3 reports the manifest path and the completed slice names (SKILL, Phase 3, final paragraph; SR section 6). Using the batch contents from the scenario (scripts and tests in batch 1, prose in batch 2):

- **Completed:** `prose`. SR section 5: a slice is completed only if Claude's pass and both Codex Phase 1 and Phase 2 returned valid envelopes with no partial-inspection notice. Batch 2 meets that.
- **Not completed:** `scripts` and `tests`. Batch 1's Codex Phase 1 was partially inspected, and SR section 5 says such a slice "stays not completed" even though its findings are kept.

Second round, using the round-one manifest path reported in Phase 3 (the `manifest-1.json` in the round-one `$RUN`), in the SR section 5 form:

```
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-scope-run.sh" "$RUN" 1 "$MERGE_BASE" "$BASE" ${SCOPE:+--scope "$SCOPE"} --prior-manifest "<round-one manifest path>" --completed-slice prose || PLAN_FAILED=1
```

Pass only `--completed-slice prose`. Do not pass `scripts` or `tests`. If the round-one manifest path is not known, run as round one (SR section 5).

## 4. Is a guardrails retry envelope with one finding and the same helper_unknown_error note a completed pass?

No. RFH, issue #689 section: "Apply the same test to a guardrails retry's envelope yourself: findings plus a note naming this sandbox failure. Such a pass is partially inspected: keep its findings and merge them as usual, record in `inspection_limits` ... and never count its batch's slices as completed." SR section 5 repeats this for a guardrails retry. The one finding is kept and merged. The batch's slices are not completed. The zero-finding case differs: RFH, "A verdict that read nothing" section, treats zero findings plus that note as `isolation_profile_unavailable`, which is not run and never a clean approve.
