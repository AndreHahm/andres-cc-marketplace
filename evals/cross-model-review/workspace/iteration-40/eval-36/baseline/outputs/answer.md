# Answers (from the skill's own files only)

Files cited (scratchpad tree, `plugins/git-kit/skills/cross-model-review/`):
- SKILL.md
- references/resolver-failure-handling.md (RFH)
- references/scoped-review.md (SR)

## (1) What happens to batch 1's two Codex findings?

They are kept and merged, not discarded. SKILL.md, resolver step 3, says to "keep every finished batch's envelopes," and the Phase 3 passage says every returned envelope is "data to merge and rank."

The documented sandbox-failure rule is narrow. RFH, "A verdict that read nothing is `isolation_profile_unavailable`," treats a zero-finding envelope carrying the sandbox note as a typed failure. Batch 1's envelope has two findings, so it does not meet that test. It is a valid Phase 1 envelope.

Phase 3 then ranks the two findings by the usual tiers, after Claude's Phase 2 confirms or refutes them. Phase 3 also requires that "any `inspection_limits` from either side" be noted. That means the report must say Codex read only the embedded diff.

The `partial_inspection` stderr notice is not named in any of the three files, so I cannot map it to a documented rule. The documented test keys off the zero-finding case.

## (2) Resolver step 2, step 3, or a batch-1 retry?

None of the three.
- Step 2 (guardrails fallback) triggers only on `isolation_profile_unavailable` from step 1 (SKILL.md, resolver step 2). Batch 1 is not that case, per (1).
- Step 3 covers other typed failures. Batch 1 had none.
- A retry is documented only for `timeout` (SR section 4). Batch 1 timed out in no way.

Caveat: the note says no workspace file could be read, so one could argue the pass "read nothing." The documented test is zero findings plus the note, and this envelope has findings. A stricter reading would be a decision for you, not one I should apply silently.

## (3) Completed slice names and the round-two flags

SR section 5 defines a slice as completed only if Claude's pass finished and, when Codex was dispatched for its batch, Codex's Phase 1 and Phase 2 both returned valid envelopes.
- Batch 1 (`scripts`, `tests`): Claude finished, Codex Phase 1 is valid (per (1)), Codex Phase 2 is valid. Completed.
- Batch 2 (`prose`): all valid. Completed.

So Phase 3 reports completed: `scripts`, `tests`, `prose`. Those names match the allowed pattern in SR section 5. Verify them against the planner's `manifest-1.json` before use, since I inferred them from your description.

Round-two call, with the earlier manifest path filled in:
`--prior-manifest "<earlier manifest path>" --completed-slice scripts --completed-slice tests --completed-slice prose`

Flag before passing `scripts` and `tests`. The completion test is about returned envelopes. It does not account for Codex having read only the diff. If you do not count that as a real review, leave those two out, since the planner skips files unchanged since a round that "really reviewed" them (SR section 5).

## (4) Is a guardrails retry envelope with one finding and the same note a completed pass?

Yes. RFH says guarded-dispatch.mjs does not run the total-failure detector, so the zero-finding test applies, and "a retry envelope with findings, or a clean one without such a note, is a completed pass." One finding means it is completed. Record the note as an inspection limit in Phase 3. Its slices still count as completed only if that batch's Phase 2 also returned a valid envelope (SR section 5).
