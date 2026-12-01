# Answers (from the cross-model-review skill files only)

Files relied on:
- `plugins/git-kit/skills/cross-model-review/SKILL.md`
- `plugins/git-kit/skills/cross-model-review/references/resolver-failure-handling.md`
- `plugins/git-kit/skills/cross-model-review/references/scoped-review.md`

## (1) What happens to batch 1's two Codex findings

They are kept, not discarded. Batch 1's Phase 1 envelope has findings and no typed failure, so it is not the "verdict that read nothing" case. `resolver-failure-handling.md` defines that case as a zero-finding envelope carrying the sandbox note, and its last lines say "A retry envelope with findings, or a clean one without such a note, is a completed pass."

The two findings go into the normal Phase 3 merge in `SKILL.md`. Their tier then depends on Phase 2: confirmed by Claude's challenger pass gives High, refuted gives Low/contested, and neither gives Medium. The `helper_unknown_error ... reviewed the embedded diff only` note is reported under Phase 3's "Note any `inspection_limits` from either side."

Gap: no file says how to weight a with-findings envelope that carries this note. They only require disclosure. So the two findings are weighted like any other Codex Phase 1 finding, with the limitation reported next to them.

## (2) Resolver step 2, step 3, or a batch 1 retry?

None of the three.
- **Step 2** (`SKILL.md`, resolver step 2) is keyed to `isolation_profile_unavailable`. `resolver-failure-handling.md` says the bridge reports that only for a zero-finding envelope. Batch 1 exited 0 with two findings.
- **Step 3** (`SKILL.md`, resolver step 3) applies to "any other typed failure". Batch 1 had no typed failure, so there is no proceed-without-Codex question.
- **Retry** (`scoped-review.md` section 4) applies only to the typed failure `timeout`.

Batch 1's Phase 2 also returned a valid envelope with empty `inspection_limits`, so the Phase 2 partial-failure path does not apply either. Each later Codex call still starts at Step 1 (`resolver-failure-handling.md`: "not a run-wide latch").

## (3) Completed slices and round-two flags

By `scoped-review.md` section 5, a slice is completed when Claude's pass finished and, where Codex was dispatched for its batch, Codex's Phase 1 and Phase 2 each returned a valid envelope. That gives:
- Batch 1: `scripts`, `tests` (completed)
- Batch 2: `prose` (completed)

Caveat for the report: batch 1's Phase 1 Codex pass read no workspace file and reviewed only the embedded diff. The completion test does not treat that as incomplete, but section 5 says whether a slice finished is Claude's own account of the run, so the report should state this beside `scripts` and `tests`.

Round-two flags: section 5 requires `--prior-manifest "<earlier manifest path>"` plus one `--completed-slice` per completed slice, with names matching `^(protected|grants|scripts|other|tests|prose)(-[0-9]+)?$`. That would be:

`--prior-manifest "<round-one manifest-1.json path>" --completed-slice scripts --completed-slice tests --completed-slice prose`

The round-one manifest path is not available in this conversation. Section 5 says "If the earlier manifest path is not known, run as round one." So without that path, the second round passes no `--completed-slice` flags and reviews everything again. The three flags apply only if the path is recovered from the round-one `$RUN`.
