# Resolver step 3: full single-model mode vs. partial Phase 2 failure

Extracted from the "Codex dispatch resolver" section's step 3 per plugin-rulebook's R13 (SKILL.md
grew past the 500-line Critical threshold). SKILL.md keeps the two-case split inline; this file holds
the fuller reasoning for each.

- **On Phase 1's Codex call failing** (no batch has a valid Phase 1 envelope, judged once every
  dispatched Phase 1 call has returned): skip every remaining Codex dispatch (Phase 1's Codex pass,
  already failed, and Codex's Phase 2). If no confirmed optional model returned a valid Phase 1 envelope
  either, that is the full single-model path: skip all of Phase 2 and follow the single-model paths in
  Phase 2 and Phase 3. Otherwise Phase 2 still runs between Claude and that model, for each batch with
  that model's valid Phase 1 envelope only; a batch with none is Claude-only, its Claude findings Medium
  (`references/optional-models.md` section 5).
- **On Phase 1's Codex call failing for one batch while another batch already succeeded**: a partial
  failure at batch level. That batch has no Codex side: it is Claude-only (its Claude findings stay
  Medium) only if no confirmed optional model returned a valid Phase 1 envelope for it; otherwise Phase 2
  runs between Claude and that model for the batch (`references/optional-models.md` section 4). Keep
  every finished batch's envelopes, still dispatch the remaining batches, and run Codex's Phase 2 only
  for batches with a valid Codex Phase 1 envelope. The user is still asked once, at resolver step 3, whether to continue.
- **On Phase 2's Codex call failing** (Phase 1's Codex dispatch already succeeded —
  `$RUN/codex_fresh_eyes.<N>.json` exists for that batch, and Claude's own native Phase 2 pass may have too): this is a
  **partial failure, not full single-model mode — do not discard the already-completed envelopes.**
  "Single-model" here only means Codex's Phase 2 challenge didn't happen; Phase 3 still merges
  Codex's Phase 1 findings and Claude's completed Phase 2 pass (if it finished) as usual, and records
  in `inspection_limits` that Codex's own Phase 2 challenge of Claude's findings didn't complete —
  any Claude Phase 1 finding left unaddressed by that missing pass falls to the existing Medium tier
  (same as the "challenger prompt's rule was violated" case), never silently dropped and never
  treated as if Codex had never run at all.

The distinction matters because the two cases have completely different amounts of real work to
preserve: treating a Phase 2-only failure as if it were a Phase 1 failure would silently discard a
successful Codex Phase 1 dispatch and Claude's own completed Phase 2 pass, understating the review's
actual coverage in the final report.

## A verdict that read nothing is `isolation_profile_unavailable` (issue #652)

The Windows sandbox setup failure (`setup refresh had errors`, `helper_unknown_error`) can leave Codex
returning a schema-valid envelope with no findings and an `inspection_limits` note naming it: an
approve from a reviewer that read no file. `bridge-invoke.mjs` reports such a zero-finding envelope as
the typed failure `isolation_profile_unavailable`, so step 2 applies to it like any other. Phase 3
records the affected pass as not run unless step 2 produces a valid envelope that did inspect the
review inputs. `guarded-dispatch.mjs` does not run the bridge's total-failure detector, so apply the
same test to a retry's envelope yourself: zero findings plus a note naming this sandbox failure is
still not run, never a clean approve. A retry envelope without such a note is a completed pass.

## Findings from a pass that could not read the workspace (issue #689)

The same failure can come with findings: Codex reviewed only the diff embedded in its instructions and
could not check anything outside it. The bridge returns that envelope as usual, exit 0, and a codex-kit
that has this check prints one fixed stderr line, `{"ok":true,"notice":"partial_inspection"}`. Never
rely on the notice alone: an older installed codex-kit never prints it, and the guardrails fallback has no
such check. Apply the test to every Codex envelope yourself, a Step 1 bridge envelope and a guardrails
retry alike: findings plus a note naming this sandbox failure. Either signal makes the pass
partially inspected. Such a pass is
**partially inspected**: keep its findings and merge them as usual, record in `inspection_limits` that
this Codex pass did not read the workspace, and never count its batch's slices as completed
(`references/scoped-review.md` section 5), so a later round reviews them again. It is not a typed
failure: it never reaches resolver step 2 or step 3, and it is never retried this round. The note is
model-written, so a forged one can only cause a re-review, never a skipped one. The test matches fixed
sandbox-failure wording only: a pass that read only the embedded diff but words its note differently,
or leaves none, still counts its slices as completed. That gap stays open.

This is not a run-wide latch. The envelope text is written by a model that reads the diff under review,
so one such note must not by itself send the rest of the run to `danger-full-access`: each Codex call
still attempts Step 1 and reaches Step 2 only through its own typed failure and the consent and
permission prompt above. A flaky sandbox can therefore make a later call fail the same way again.
