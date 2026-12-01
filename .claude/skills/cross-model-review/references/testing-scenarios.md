# Testing scenarios and quality gates

Extracted from SKILL.md's Testing & Validation section per plugin-rulebook's R13 (SKILL.md grew past
the 500-line Critical threshold). See SKILL.md's own "Verify this skill activates on" / "does NOT
activate on" lists for trigger-phrase coverage — that stays inline since it's directly about
activation. This file holds the deeper concrete-scenario and quality-gate checklists.

## Concrete scenarios to check

1. Empty diff against `$BASE` → Preflight step 1 reports "nothing to review" and stops, no dispatch
   of either model.
2. `codex-kit` is not installed at all, or the `codex` CLI itself is missing — distinct from
   scenario 3: `node` fails at the OS level before either script produces a typed-failure JSON →
   resolver step 3 fires on that raw failure, `AskUserQuestion` offers single-model fallback. On
   "proceed single-model": Phase 1's Codex pass and all of Phase 2 are skipped, Phase 3 synthesizes
   from Claude's Phase 1 findings alone, and every finding is capped at Medium confidence in the
   final report.
3. `codex-kit`/`codex` ARE installed, but `codex-review-bridge` returns `isolation_profile_unavailable`
   (expected on local Windows) → resolver falls back to `codex-windows-guardrails`, and if that's
   disabled (`guardrails_disabled`, the shipped default), step 3's fallback fires — never a silent
   hang.
4. A finding raised in Phase 1 by only one side and explicitly refuted in that side's Phase 2 pass →
   reported as Low/contested with both sides shown, never dropped.
5. `prompts/review.md`/`prompts/refute.md` don't yet exist on `$BASE` (this skill's own first,
   not-yet-merged run) → Preflight step 5 asks via `AskUserQuestion` before using the working-tree copy
   at `${CLAUDE_PLUGIN_ROOT}/skills/cross-model-review/prompts/...`; anything but an explicit yes stops
   the review. On yes it falls back via the write helper (`@plugin:review`/`@plugin:refute`) and records
   it in `inspection_limits`, never silently.
6. The diff itself modifies a file under `plugins/codex-kit/**/scripts/**`, **including when `$SCOPE`
   is set to exclude that path from the review** → Preflight step 6 still finds it (it checks the
   unscoped `$MERGE_BASE` diff, independent of `$SCOPE`), the First-Send Confirmation discloses it,
   and Phase 3's `inspection_limits` records that the dispatcher itself wasn't trust-boundary-verified
   against `$BASE`.
7. Claude's Phase 1 pass reports a finding on a file Preflight step 2 excluded from `--target-paths`
   (deleted, or an invalid-charset path) → that finding is dropped from what's sent to Codex's Phase 2
   challenger pass, never triggering the bridge's whole-envelope rejection; it still appears in the
   final report as a Medium-confidence, single-sided finding with the exclusion noted in
   `inspection_limits`.
8. `prompts/review.md`/`refute.md` don't exist on `$BASE` yet (scenario 5) → the chained Bash
   invocation's `git show || true` doesn't abort; step 6 and the closing `echo` still run, and the
   write-helper fallback runs afterward using the echoed `$RUN` value.
9. Every changed file is a deletion or an invalid-charset path (Preflight step 2's eligible list is
   empty) → single-model mode is entered proactively, before any dispatch attempt, with
   `inspection_limits` recording "zero Codex-eligible paths" rather than "Codex unavailable."
10. The First-Send Confirmation is answered "Skip Codex for this run" → no Codex dispatch is ever
    attempted, and `inspection_limits` records "user declined to send to Codex". With no confirmed
    optional model, single-model mode is entered immediately; when a confirmed optional model returns a
    valid Phase 1 envelope, Phase 2 runs between Claude and that model instead (as scenario 45 does for
    an unavailable Codex).
11. Codex's Phase 2 dispatch returns an envelope with `dispatch.reviewer: "challenger-reviewer"`
    (exactly the `--reviewer-type` it was invoked with, per `refute.md`'s corrected instruction) →
    the bridge's `semanticallyValidate` accepts it; a hand-picked alternate name like
    `"codex-challenger"` would instead fail every Codex-side Phase 2 dispatch outright.
12. The diff modifies `codex-windows-guardrails/assets/dangerous-command-instructions.txt` or its
    `assets/settings.json` → Preflight step 6's `(scripts|assets)` alternation still catches it, same
    disclosure and `inspection_limits` treatment as a `scripts/` change.
13. The branch under review also modifies `prompts/review.md` → Phase 2's Codex challenger pass still
    receives the *trusted*, `$BASE`-materialized `$RUN/review.md` content (prepended to the assembled
    instruction file), never resolving `prompts/review.md` itself against the live working tree.
14. Phase 1's Codex dispatch succeeds but Phase 2's Codex dispatch times out → Phase 3 still merges
    Codex's completed Phase 1 findings and Claude's completed Phase 2 pass; only Codex's own Phase 2
    challenge is recorded as missing in `inspection_limits` — Codex's Phase 1 findings are never
    discarded as if Codex had never run.
15. A Claude finding has an eligible primary `location` but an excluded path in its `components`
    array → still dropped from the Codex challenge payload, same as a finding excluded on `location`
    alone.
16. The working tree has uncommitted (staged or unstaged) changes on top of the last commit → the
    canonical diff includes them, since it's built from `$MERGE_BASE` as a single ref, not the
    committed-only two-dot `$BASE...HEAD` form.
17. The change set consists entirely of a brand-new, never-`git add`ed file → `git add -N -- "${SCOPE:-.}"`
    intent-adds it before the diff is built, so it appears in `git diff` output as a full addition
    instead of the run reporting "nothing to review."
18. A changed path is a symlink whose target resolves outside `$REPO_ROOT` → Preflight step 2 excludes
    it from `--target-paths` (via `realpath`) before any dispatch attempt, rather than relying on the
    dispatcher's own containment check to drop the resulting citation after the fact (per issues
    #236/#111, that check now only drops the one affected finding/citation, not the whole envelope —
    Preflight exclusion is still preferred since it also stops the symlink's content from being sent
    to Codex at all, not just its citation from surviving); Claude's own native review still covers it.
19. `codex-kit` is genuinely not installed (single-model mode) → Claude's native pass still produces
    a correctly-shaped envelope using `review.md`'s self-contained field summary, the contract in every
    case (git-kit doesn't bundle `envelope-schema.md`, and the checkout's copy is never read).
20. The review scope includes an untracked file → after this run finishes, `git status` on the real
    repository still shows it as `??`, exactly as before the run — no lingering intent-to-add entry,
    since `git add -N` ran against a throwaway `GIT_INDEX_FILE`, never `.git/index`.
21. A symlink resolves to a path in a sibling directory whose name happens to start with the repo
    root's own name as a substring (e.g. repo at `/path/repo`, symlink target `/path/repo-sibling/f`)
    → still excluded from `--target-paths`, since the containment check requires an exact match or a
    `/`-separator boundary, not a bare string prefix.
22. `prompts/review.md`/`refute.md` don't exist on `$BASE` yet, so `REVIEW_UNVERIFIED`/
    `REFUTE_UNVERIFIED` gets set → the First-Send Confirmation discloses this *before* the first real
    Codex dispatch, not only in Phase 3's final `inspection_limits` after Codex has already run
    against the unverified instructions.
23. This skill is invoked twice in the same Claude Code session, reviewing two different diffs → the
    First-Send Confirmation fires again on the second invocation's first real Codex dispatch — the
    "once per session" framing never suppresses it for a later, separate invocation.
24. Live-verified against this skill's own PR diff (177 files): `[ -n "$SCOPE" ]` (a `test`/`[`
    invocation) runs without a permission gap, matching the added `Bash(test:*)` grant — confirmed
    by direct precedent in sibling skills `codex-verify`/`codex-rescue`, which already grant
    `Bash(test:*)` for the identical bracket-test pattern.
25. The review scope includes a genuinely untracked file → Codex's own dispatch, told to re-run the
    canonical diff command in its own subprocess, would not see it (no inherited `GIT_INDEX_FILE`) →
    `$UNTRACKED_FILES` is captured before the throwaway-index switch and appended explicitly to both
    Phase 1 and Phase 2's Codex-facing instructions, naming each path so Codex reads it directly.
26. Live-verified via a full, real two-phase run (both Codex dispatches, both Claude native passes)
    against this skill's own PR diff: `$SCOPE` set to a pathspec resolving only to a deleted tracked
    file → `git add -N -- "${SCOPE:-.}"` fails (`fatal: pathspec ... did not match any files`) but
    the chain's failure tolerance absorbs it, the chain continues, and `git diff "$MERGE_BASE" -- "$SCOPE"` still
    correctly shows the deletion. Unanimous finding: raised independently by Codex and Claude in
    Phase 1, confirmed by both again in Phase 2, with no refutation from either side.
27. Live-verified, issue #78: on a real Windows machine, instructing Codex to run `git diff` itself
    (the pre-fix design) failed 100% of the time with `isolation_profile_unavailable`
    (`CreateProcessAsUserW` / Windows error 1920) for a diff large enough to produce substantial
    output — while a small-output command (`git status`, `git diff --stat`) from the same dispatch
    succeeded via a different internal tool path, proving the failure was about anticipated output
    size, not the sandbox profile. Embedding the diff content directly (this skill's current design)
    resolved it: the identical dispatch, same repo, same machine, succeeded cleanly through
    `codex-review-bridge`'s sandboxed Step 1 with a real, substantive finding returned — confirming
    the fix works via the actual resolver Step 1 path, not a special-cased workaround.

Scenarios 28-36 cover the scoped review (issue #541, `scoped-review.md`). They are checked by
reading the skill against each case; 28 and 29 are also exercised by `scripts/preflight_fixtures_test.py`.

28. A diff within the byte budget, no exclusions configured, Claude plus Codex only → the planner runs,
    the files reviewed are the same set as before, one dispatch batch (one Phase 1 and one Phase 2
    Codex dispatch), and no folder question is asked.
29. The planner exits 2 (`PLAN_FAILED=1`) → the Preflight chain still reaches its closing echo; the
    skill asks via `AskUserQuestion` whether to review unscoped or stop, never treats it as a pass,
    and records "review scope planner unavailable" if unscoped is chosen.
30. A diff over the budget, so `dropped_slices` is non-empty → the folder question is built from
    `candidate_dirs` (multi-select, at most 4 options per question and 4 questions per call); the picks
    go to a second planner run as `--exclude-dir` with a **new** output path; Phase 3 lists each
    dropped slice and says it must be read, not skimmed.
31. A diff of 250 KB split into slices of at most 80 KB, batched by `max_slice_bytes` → one Codex
    dispatch pair per batch, each with its own `--target-paths`, dispatch id suffix `-<N>` and
    envelope files; a Claude Phase 1 finding is cross-examined only in the batch that contains its
    `location`, and stays Medium if no batch does.
32. A batch's Codex dispatch returns the typed failure `timeout` → the user is asked once whether to
    retry that batch with `CODEX_KIT_REVIEW_TIMEOUT_MS=480000`; on yes, one retry; on no or a second
    failure, the batch is unfinished, its slices are not completed, and the report says so. A
    non-timeout typed failure follows the resolver's step 3 and keeps envelopes of finished batches.
33. Round two in the same conversation → `--prior-manifest` points at the earlier manifest and each
    completed slice is passed as `--completed-slice`; a slice whose batch timed out is not passed and
    is reviewed again; files unchanged since a completed slice are skipped; with no earlier manifest
    path known, the run is treated as round one.
34. The diff changes `plugins/git-kit/scripts/git-review-scope.py` or this skill's own files →
    `PLANNER_TOUCHED=1` is disclosed at the First-Send Confirmation and in `inspection_limits`, and
    those files are never excluded by config, a folder pick or a lockfile rule.
35. A PR adds a `.gitattributes` `-diff` rule for a file it also changes → because the canonical diff
    uses `--text --no-ext-diff --no-textconv`, reviewers see the real change, not "Binary files
    differ". A changed path with an unusual character (outside the charset) has `codex_eligible: false`:
    its diff is in the slice's `.diff` file for Claude, absent from the `.codex.diff` file and from Codex's
    target paths, and the exclusion is disclosed.
36. The diff changes anything under `plugins/git-kit/scripts/` or `skills/cross-model-review/`, or a
    `git-`/`git_` file in `.claude/scripts/` (also in a different letter case, or as an untracked file;
    another plugin's mirrored script, such as `plib_*.py`, does not count) → `PLANNER_TOUCHED=1`, the chain stops at the top of
    the Inputs block before any working-tree script runs (no scratch directory, no index copy, no planner),
    and the user is asked; only an explicit yes re-runs the whole chain with `PLANNER_APPROVED=1`.
    The manifest is cross-checked against the real changed-file list: a changed path in none of `files`,
    `excluded` or `dropped_slices` is `PLAN_FAILED`. Folder picks offer only names matching
    `^[A-Za-z0-9_][A-Za-z0-9._-]*/$` (no leading dash). The First-Send Confirmation lists every batch's paths and the dispatch count.
37. On local Windows, Phase 1's Codex pass returns exit 0 with no findings, a verdict of `approve`, and
    `inspection_limits` of `Failed to create unified exec process: helper_unknown_error: setup refresh
    had errors` (issue #652) → the bridge reports it as `isolation_profile_unavailable`, never an
    approve; resolver step 2 applies under the existing consent and permission prompt, and if guardrails
    are disabled, step 3 fires. Phase 3 lists that pass as not run unless the guardrails retry returns
    a valid envelope that did inspect the inputs: the dispatcher does not run the bridge's detector, so
    a retry envelope with zero findings and a note naming the same failure is still not run, while one
    without such a note is a completed pass (one with findings and the note is scenario 53). A later Codex call still
    attempts Step 1 itself: one model-written note never sends the rest of the run to
    `danger-full-access`.
38. In a session that used `EnterWorktree`, the chained Preflight call, a write-helper heredoc whose text
    names git, a JSON heredoc, or a helper call containing a shell variable is refused by the
    worktree-isolation check (issues #723, #866) → a helper call typed directly carries only single-quoted
    literal values (plugin root from SKILL.md's "trusted root" sentence); the
    Inputs block and steps 1-6 go verbatim into `<scratchpad>/preflight.sh` (only `BASE`/`SCOPE`/`PLANNER_APPROVED`
    filled in, never text from the diff, a run file or Codex output; `BASE`/`SCOPE` only as single-quoted
    assignments before the Inputs block, and a value with a single quote, a newline or a leading `-`
    stops the run with a question instead), the user is shown the script, and it
    runs as one `/bin/bash <scratchpad>/preflight.sh` call from the worktree cwd; stdin text comes from a
    scratchpad file (`- < '<file>'`); every later call that needs the throwaway index (manifest
    cross-check, folder-pick planner re-run, fallback name list) sets `GIT_INDEX_FILE` as a prefix
    assignment on its own command, and a Codex dispatch or timeout retry does the same with its
    `CODEX_KIT_REVIEW_*` variables, never in a separate `export` call. With `PATH_FILTERED=1`, a call
    refused for its `PATH` prefix (issue #923) goes into `<scratchpad>/path-call.sh` as exactly two lines,
    `export PATH='<FILTERED_PATH>'` and that one call without the prefix, is shown to the user and runs as
    one `/bin/bash <scratchpad>/path-call.sh` call; the run never drops the filter on its own. `Write` touches only the scratchpad, never the repository or `$RUN`, is
    approved per call, never session-wide, and every `$RUN` file is still written by the helper. No
    scratchpad, or a call still refused in that form, stops the run with a report. A session that did not
    use `EnterWorktree` never uses `Write`.
39. Accepted findings (issue #808): `.claude/accepted-review-findings.local.md` holds
    `- <axis> <path>:<line> @<fingerprint> – refuted` → Preflight step 7 writes `$RUN/accepted.md` (JSON
    data, no reason text, no rule with spaces), both Phase 1 passes get it after `review.md`, and Phase 3's
    `match` marks the finding `waived (refuted)` even when the line moved; it stays in the table, ranked
    after the unwaived ones. A malformed line is listed in `inspection_limits` as `not applied:`; a
    missing list writes nothing and changes nothing else. The helper's parser, fingerprint and match key
    are pinned to CI's by `tests/marketplace_ci/test_git_review_accepted_findings.py` (16 tests).
40. Sensitive names and the dispatcher's origin (issue #697): an untracked, non-ignored `deploy-credentials.txt`
    → `codex_eligible: false`, absent from every `.codex.diff`, `--target-paths` and `<untracked_files>`
    block, and named in First-Send clause (e); Claude's own pass still reads it. With no installed codex-kit
    in an ordinary repository that ships `plugins/codex-kit/.../bridge-invoke.mjs` → that file never runs and
    the run goes single-model; in this marketplace's own repository it runs only after clause (g) and a
    permission prompt. An empty plugin root stops the chain before any helper runs.
    A PATH entry inside the checkout or another worktree of it → dropped before any program runs, and `PATH_FILTERED=1` makes each
    later Bash call begin with `export PATH='<value>'`; nothing left on PATH → the chain stops. A file that
    replaced a folder → `codex_eligible: false`. Accepted findings with a sensitive name or
    value, and every tracked issue → in Claude's `accepted.md` only, never in `accepted.codex.md`; a Claude finding that
    repeats a tracked issue's text is not embedded for Codex, and no embedded finding keeps its tracked mark.
41. The locator exits 3 (no installed reviewadapters-kit, or every candidate refused) → no optional
    model is offered, the reasons are mentioned in one line, and the run is Claude and Codex exactly as
    before; nothing searches further or runs a copy inside the checkout (`references/optional-models.md`
    section 1; the locator's own cases are in `tests/marketplace_ci/test_git_review_locate_rva.py`).
42. The locator succeeds and the user picks three models → the skill says at most two may be picked and
    asks again; it never trims the list itself. No pick → Claude and Codex only.
43. A picked vendor's dry run returns `vendor_not_allowed` (or `cli_unavailable`) → that vendor is
    dropped for the run with its category in `inspection_limits`; the allow-list, inputs and vendor setup
    are never edited to make it pass, and the other picked vendor still goes on.
44. A dry run returns `secret_paths_unconfirmed` (it gives only a count) → every batch is dry-run, the
    vendor stays addable, its egress question names every path of the flagged batch with the batch and
    the dispatcher's count (never narrowed by reading reviewadapters-kit's own text), and `--secret-paths-confirmed` is
    passed only after a yes and only for those batches, in Phase 1 and Phase 2.
45. Two vendors pass the dry run → one `AskUserQuestion` call with one question per vendor, each quoting
    that dry run's `recipient`, `model` and `reach`, the batches' target paths, the dispatch count, and
    the same `DISPATCHER_TOUCHED`/`REVIEW_UNVERIFIED`/`REFUTE_UNVERIFIED`/`INDEX_COPY_FAILED` and
    `sensitive_paths` disclosures as Codex's confirmation, and that Phase 2 sends the other reviewers' findings, before that vendor's first real dispatch. A declined vendor is never
    dispatched and is recorded as "user declined to send to <V>". Every real dispatch passes the
    dry run's model as `--model`.
46. An optional model's Phase 1 dispatch fails for one batch → that vendor is skipped for that batch
    only; every other envelope is kept and Phase 2 runs for the remaining models.
47. Codex is unavailable but one optional model returned a valid Phase 1 envelope → resolver step 3
    asks whether to continue without Codex; on yes, Phase 2 runs between Claude and that model and the
    run is not single-model mode.
48. Phase 3 with three or four models → a finding raised independently by two models, or raised by one
    and confirmed by another, is High; any refutation makes it Low/contested; anything else is Medium.
    Each challenger received every other model's findings for its batch, grouped by reviewer.
49. `PLANNER_TOUCHED=1` (the diff changes the review scripts, the locator among them) → no optional
    model is offered, even after the user approved running the working-tree scripts, and the reason is
    in `inspection_limits`.
50. The locator is run again immediately before a vendor's first real dispatch, or its first Phase 2 one, and now fails, or prints
    a different `dispatcher`, `node` or `identity` → a failure drops that vendor; a change drops every optional
    vendor still to dispatch, each with the reason; the earlier result is never used for a dispatch.
51. An optional model runs on a diff with `deploy-credentials.txt` (in `sensitive_paths`) → that file is in no
    vendor diff, paths file or untracked entry, and the egress question names it as not sent; a Claude or Codex
    finding that names or quotes it, or an unchanged `.env`, or holds a credential-shaped value, is left out of the
    vendor's challenger file; every dry run and dispatch starts with the `/usr/bin/env -u NODE_OPTIONS ...` prefix; the vendor gets no accepted-findings
    file; the locator runs under the literal plugin root, and the dispatcher under the `node` path it printed.
52. A diff that changes a file in `$BASE`'s `cross_model_review_diff_only_files` (or matching a
    `cross_model_review_diff_only_patterns` entry), even outside `$SCOPE` → the manifest has `diff_only: true`;
    `git-review-blind-dir.sh` makes `$RUN/blind`; the First-Send Confirmation names the matched files and says the
    limit is not enforced; Codex runs Step 1 only, with `--cwd "$RUN/blind"`; both instruction files carry
    `Mode: diff-only` and no `<untracked_files>` block; no optional model is offered; Claude reads only `$RUN`
    files; the report carries the planner's diff-only sentence (`references/diff-only-mode.md`, issue #843).
53. On local Windows, a batch's Codex Phase 1 pass returns exit 0 with findings and an `inspection_limits` note
    naming `helper_unknown_error: setup refresh had errors` (issue #689) → the bridge prints
    `{"ok":true,"notice":"partial_inspection"}` on stderr; the findings are kept and merged as usual, the
    report records the pass as not having read the workspace, resolver steps 2 and 3 do not fire, and the
    batch's slices are not completed, so a second round does not pass them as `--completed-slice`. The same
    holds for a guardrails retry envelope with findings and that note, and for a Step 1 envelope from an older
    codex-kit that prints no notice: Claude's own note test decides.

## Quality gates

- [ ] No file in `sensitive_paths` is embedded, listed as untracked or passed as a target for Codex
      or an optional model, in the planned run and the unscoped fallback alike
- [ ] `allowed-tools` never grants a path relative to the working directory, and no command gives
      `${CLAUDE_PLUGIN_ROOT}` a default

- [ ] Preflight step 5 always sources reviewer instructions from `$BASE` via `git show`, never
      directly from `${CLAUDE_PLUGIN_ROOT}/skills/cross-model-review/...` on the happy path — the
      working-tree copy is a disclosed fallback only, not the default
- [ ] The First-Send Confirmation always fires before the *first* real Codex dispatch **of this
      invocation** — never suppressed because an earlier, separate invocation in the same session
      already asked — and always discloses the possible `danger-full-access` outcome, any Preflight
      step 6 dispatcher-trust gap, and any Preflight step 5 `REVIEW_UNVERIFIED`/`REFUTE_UNVERIFIED`
      state, not just the sandboxed-vs-not distinction
- [ ] A Codex pass whose limits name the Windows sandbox setup failure is never reported as an approve,
      and one such pass never switches the rest of the run to Step 2 on its own
- [ ] Every finding given to a Phase 2 challenger pass is explicitly confirmed or refuted — never
      silently unaddressed, and never left in an undefined third state
- [ ] A `severity: critical` finding is never dropped regardless of its confidence tier
- [ ] No code is edited before Phase 3's closing `AskUserQuestion` is answered
- [ ] Single-model mode always skips Phase 1's Codex pass and all of Phase 2 — never dispatches Codex
      after the user chose to proceed single-model
- [ ] No optional model is ever dispatched without its own per-vendor egress confirmation in this
      invocation, and never from a reviewadapters-kit path the locator did not print
- [ ] A run with no optional model picked behaves exactly as a Claude + Codex run
- [ ] A Codex-bound instruction file never embeds diff text for a file Preflight step 2 excluded from
      `--target-paths` — a batch's `.codex.diff` files are used for every Codex-facing embed (or
      `$RUN/codex_unscoped.diff` in the planner-unavailable fallback, `scoped-review.md` section 7),
      the `.diff` files only for Claude's own native pass
- [ ] Neither Phase 1 nor Phase 2's Codex-bound instruction file ever tells Codex to run `git diff`
      (or any other command expected to produce large output) itself — the diff content is always
      embedded directly, computed by this skill's own Bash/Read steps beforehand (issue #78)
- [ ] The other model's findings are always closing-tag-neutralized before being embedded in
      `challenger_instructions_for_codex.md` — never written verbatim
- [ ] Preflight step 6's dispatcher-trust check always uses the unscoped `$MERGE_BASE` diff — never
      Preflight step 2's `$SCOPE`-filtered changed-file list
- [ ] The canonical diff is always built from `$MERGE_BASE` (a single ref) — never the two-dot
      `$BASE...HEAD` form, which would silently exclude staged and unstaged working-tree changes
- [ ] A Claude Phase 1 finding on an excluded path is always dropped before assembling the Codex
      challenge payload — never sent verbatim and never silently kept out of the final report
- [ ] A finding both models raised in Phase 1 but a Phase 2 pass later explicitly refuted is always
      reported at Low/contested — Phase 1 agreement alone never keeps it at High once refuted
- [ ] Reviewing the local diff before flipping an existing draft PR to ready is never routed to
      `collaborating-on-a-pr` — the "already-open PR" exclusion applies only to posting a GitHub
      review or reading the PR's remote state, not to this skill's own documented local-diff purpose
- [ ] Preflight step 5's `git show` calls always carry `|| true` — an expected first-run failure
      never aborts the chained invocation before step 6 or the closing `echo`
- [ ] Preflight step 6's dispatcher-trust grep is always run with `-E` — never plain `grep`, which
      silently fails to match the extended-regex pattern
- [ ] A dispatch is never attempted when Preflight step 2's eligible-files list is empty — single-model
      mode is entered proactively instead
- [ ] "Skip Codex for this run" at the First-Send Confirmation never attempts or waits on a Codex
      dispatch; it enters single-model mode only when no optional model returned a valid Phase 1 envelope
- [ ] Codex's `dispatch.reviewer` always echoes the exact `--reviewer-type` value it was dispatched
      with — `refute.md` never asserts a substituted name like `codex-challenger`
- [ ] Preflight step 6's trust check always covers `assets/` as well as `scripts/` under
      `plugins/codex-kit/` — never `scripts/`-only
- [ ] Phase 2's Codex-bound instruction file always includes `$RUN/review.md`'s trusted content, not
      just `$RUN/refute.md` — `refute.md`'s cross-reference to `prompts/review.md` is never left to
      resolve against the live working tree
- [ ] A Phase 2 failure after Phase 1's Codex dispatch already succeeded is always treated as a
      partial failure — Codex's completed Phase 1 findings and any completed Claude Phase 2 pass are
      never discarded as if full single-model mode had been active from the start
- [ ] The excluded-path filter before Codex's Phase 2 challenge always checks both a finding's
      `location` and every entry in its `components` array — never `location` alone
- [ ] `plugin.json` and the marketplace entry's `version` are bumped together whenever a release-worthy
      change (like a new skill) ships, so `claude plugin update` doesn't treat it as unchanged
- [ ] `git add -N` always runs before the canonical `DIFF` command and the planner's per-slice diffs, never after — an
      untracked file added post-diff still won't appear in that run's output
- [ ] `git merge-base` and `realpath` are declared in `allowed-tools`, and `git add -N` is run only
      through `git-review-intent-add.sh` (declared) — never invoked without a matching grant
- [ ] Preflight step 2's symlink-containment check always resolves `$REPO_ROOT` inline via
      `git rev-parse --show-toplevel`, never the `$REPO_ROOT` variable — step 4 hasn't assigned it yet
      at that point in the sequence
- [ ] review.md's self-contained field summary is always the envelope contract; codex-kit's `envelope-schema.md` is never read from the repository under review, so Claude's native pass is never left without a field
      contract to follow, whether or not codex-kit is installed
- [ ] `git add -N` always runs against a throwaway `GIT_INDEX_FILE` (`git-review-intent-add.sh` sets
      it to `<run-dir>/index` itself) — the real `.git/index` is never
      touched, and a `git status` on the real repo after the run shows every previously-untracked
      file exactly as it did before
- [ ] The symlink-containment check always requires an exact match or a `/`-separator boundary —
      never a bare string-prefix comparison that a sibling directory's name could satisfy
- [ ] The First-Send Confirmation's disclosure always includes Preflight step 5's
      `REVIEW_UNVERIFIED`/`REFUTE_UNVERIFIED` state when set — never deferred to Phase 3's
      `inspection_limits` as the first place the user learns about it
- [ ] The First-Send Confirmation always re-fires on a new invocation of this skill, even within the
      same Claude Code session — "once per session" never suppresses it across separate reviews
- [ ] `allowed-tools` always grants `Bash(test:*)` — the Inputs section's `[ -n "$SCOPE" ]` bracket
      test is a `test` invocation, matching the same pattern already granted in sibling skills
      `codex-verify`/`codex-rescue`
- [ ] `$UNTRACKED_FILES` is always captured before `GIT_INDEX_FILE` switches to the throwaway index
      — capturing it after would see the empty throwaway index and report everything as untracked
- [ ] Both Phase 1 and Phase 2's Codex-facing instruction assembly append `$UNTRACKED_FILES` when
      non-empty — Codex's own subprocess re-running the diff command never sees intent-added files
      on its own
- [ ] The stated scenario count in SKILL.md's pointer to this file always matches this file's actual
      count — never left stale after a scenario is added or removed
- [ ] The intent-add step never aborts the chained Preflight invocation before `git diff` runs (a
      `$SCOPE` resolving only to a deletion passes), and any other helper failure sets
      `$INTENT_ADD_REFUSED`, which stops the review at Preflight step 1, never as "nothing to review"
- [ ] The review scope planner is always run through the fixed-shape wrapper named by `allowed-tools`'s exact `bash ${CLAUDE_PLUGIN_ROOT}/scripts/git-review-scope-run.sh` grant, spelled out literally in Preflight step 1, never through an array, and always resolved from the installed plugin root through `${CLAUDE_PLUGIN_ROOT}` (this marketplace's own sessions write the `.claude/` mirror root instead, a form deliberately left ungranted so it prompts), never from the `plugins/` folder of the repository under review; the wrapper accepts no `--repo`, `--output` or `--diff-dir`
- [ ] The throwaway index is seeded only through `git-review-copy-index.sh` (one file to `$RUN/index`, no overwrite), never through a bare `cp` or a `Bash(cp:*)` grant
- [ ] Every file the model authors or assembles is written through `git-review-write-run-file.sh` (one file directly under `$RUN`, parts only from `$RUN` or the two fixed prompts); the only other writes are Preflight's own `git show`/`git diff` redirects and an optional model's `"$NODE" "$RVA"` stdout redirects (`<V>_fresh_eyes.<N>.json`, `<V>_challenger.<N>.json`), all to fixed `$RUN` names; `allowed-tools` has no `Write` entry. The one exception, only in an `EnterWorktree` session after an isolation-check refusal, is `Write` to the session's scratchpad directory for the Preflight script or the helper's stdin text, never into the repository or `$RUN`; in that session every call that needs `GIT_INDEX_FILE` or a `CODEX_KIT_REVIEW_*` variable sets it as a prefix assignment on its own command
- [ ] An `<untracked_files>` block always ends with the untrusted-data sentence, and Phase 2's closing boundary names those files' contents too
- [ ] A failed planner never leaves the run without a defined path: section 7 of `scoped-review.md` builds the unscoped group from the safe-charset changed names
- [ ] A planner failure is never treated as a pass; the user chooses unscoped or stop
- [ ] Packing that yields more batches than the batch limit (`2 * floor(budget_bytes / max_slice_bytes) + 1`) never dispatches without first asking the separate batch-limit `AskUserQuestion` (review all batches, review only up to the limit, or stop), before and in addition to the First-Send Confirmation; a limited run lists the later batches' slices and files in the Phase 3 report as unreviewed and must-be-read, and never passes them as completed
- [ ] `--completed-slice` is passed only for slices whose Claude pass and dispatched Codex passes all finished, never for a batch whose Codex pass was only partially inspected (the `partial_inspection` notice, or findings plus the sandbox-failure note on any Codex envelope)
- [ ] A dropped slice is always listed in the report and marked as needing a direct read
- [ ] The diff text never enters context in full during Preflight step 1; it goes to `$RUN/full.diff`
- [ ] Every diff command uses `--no-renames --text --no-ext-diff --no-textconv --ignore-submodules=none`
- [ ] A path from the manifest is never typed into a command; slice diffs come from files the planner wrote

## Run history

Moved here from SKILL.md's Testing & Validation section, which keeps only the latest run.

- **2026-10-13, iteration 10 of this skill's evals:** evals 7-9 (scoped review: one batch
  for a small diff, a batch timeout, round two with an unfinished slice), Quick Workflow, `with_skill`
  only, no baseline: 12/12 assertions. Eval 8 showed `references/scoped-review.md` section 4 did not say
  what follows a successful retry; that sentence was added after the run and has not been re-run. A
  security review after that run found `git diff` has no pathspec-file option, so per-batch diffs come
  from planner-written files (`--diff-dir`), and the planner is skipped with a question when the diff
  changes it; fixtures and planner tests cover both.
- **`iteration-12`:** adds eval 12 (batch limit), same shape: 4/4. Eval 12 covers the batch-limit quality
  gate, not a numbered scenario above, so `evals.json`'s `testing_validation_coverage` stays at 10 of 10
  (it counts the numbered scenarios the evals cover; eval 11 is a variant of scenario 37's case).
- **`iteration-13`:** re-runs eval 12 after the Codex-eligible count fix, same shape: 5/5.
- **2026-11-10, `iteration-14`:** eval 12 after the rebase onto main, Full Pipeline with a baseline arm:
  `with_skill` 5/5, baseline 0/5 (the baseline guessed a batch limit of 3 instead of 7);
  `benchmark.json` is in that folder.
- **2026-11-18, `iteration-15`:** adds evals 13-16 for scenario 38 (issue #723: refused Preflight chain,
  refused instruction-file heredoc with a timeout retry, folder-pick re-run and cross-check, and a normal
  session as negative control), Full Pipeline whose baseline arm read `main`'s pre-#723 text instead of no
  skill: `with_skill` 17/17, baseline 5/17 (+65.8 points). `testing_validation_coverage` moves to 11 of 11.
  Dry runs only. A live `EnterWorktree` check followed on 2026-11-18 (PR #786): a heredoc naming git was
  refused, and the scratchpad script, helper stdin from a file and both prefix-assignment forms passed.
- **2026-11-18, `iteration-16`:** adds eval 17 for the single-quoted `BASE`/`SCOPE` rule (a clean value,
  and a scope containing a single quote and a command substitution), after the CI-parity security review
  flagged the values as written into script text unquoted. Full Pipeline, baseline arm reading the text
  before the fix, both arms `claude-haiku-5-5`: `with_skill` 3/3, baseline 1/3 (+66.7 points). The
  baseline also stopped on the hostile value; it double-quoted the clean one inside the Inputs block.
- **2026-11-24, `iteration-23`:** adds eval 25 for scenario 38's literal-value form (issue #866; ids 19-24
  and iterations 18-22 are left free for a parallel branch). Full Pipeline, baseline arm reading `main`'s text,
  both arms `claude-opus-5-5`: `with_skill` 5/5, baseline 4/5 (+20 points). Weakly discriminating: the prompt
  states the refusal, and the baseline inferred the literal form from SKILL.md's "substitute the concrete
  string" and a loaded repository rule; it missed only the plugin-root `echo`. The stronger evidence is a live
  `EnterWorktree` check the same day in a mirror session: calls with `${CLAUDE_PLUGIN_ROOT:-.claude}`,
  `${CLAUDE_PLUGIN_ROOT}`, `"$RUN"` or `${SCOPE:+...}` were refused, and the literal write-helper, prompt-copy,
  planner and accepted-findings calls ran, as did two Codex dispatches in the pre-PR review. Not run live: an
  installed plugin.
- **2026-11-24, `iteration-24`:** re-runs eval 25 after PR #871's first review round (the quoting the text
  requires was not asserted; `echo` became `printf`). One assertion added and one reworded before the run, same
  prompt and baseline, both arms `claude-opus-5-5`: `with_skill` 6/6, baseline 4/6 (+33.3 points).
- **2026-11-24, `iteration-25`:** adds eval 26 for scenario 40 (issue #697), baseline arm reading `main`'s text,
  one run per arm: `with_skill` 6/6, baseline 0/6. The assertions were written down after the responses and
  graded by the authoring session. `iteration-26` re-runs eval 25, `with_skill` only, after its expected output
  changed (the plugin root no longer comes from a `printf` call): 6/6. The scripts are covered by `tests/marketplace_ci/`. No live Codex
  dispatch through the new launcher, and nothing was run on Windows.
- **2026-11-24, `iteration-27`:** the PATH filter (issue #697) is covered by `preflight_fixtures_test.py` and
  `tests/marketplace_ci/test_git_review_scope_script.py`, run with bash on Linux; eval 27 covers the instructions
  for later calls, one plan-only `with_skill` run, no baseline: 6/6. Not run: zsh, Windows, and a live session
  that follows the `export PATH` instruction.
- **2026-11-24, `iteration-28`:** eval 26 again with its assertions fixed before both responses (PR #879 review),
  baseline arm reading `main`'s text: `with_skill` 6/6, baseline 0/6. New eval 28 (the two briefs, a file that
  replaced a folder, other worktrees), one plan-only `with_skill` run, no baseline: 5/5. Both were graded by the
  authoring session and ran before the fallback's `$RUN/all_changed.names` and the absolute `/bin/bash` were added.
  Evals 5 and 6 got new expected outputs and were not run again.
- **2026-11-24, `iteration-29`:** eval 28 again after the PATH filter began to follow program links (its last
  assertion and expected output changed before the run), one plan-only `with_skill` run, no baseline: 5/5.
- **2026-11-24, `iteration-30`:** eval 28 again after tracked issues left Codex's brief (the printed line in its
  prompt changed before the run), one plan-only `with_skill` run, no baseline: 5/5. It ran before the rule that keeps
  issue text and tracked marks out of the findings embedded for Codex, which no eval covers yet.
- **2026-11-20, `iteration-17` and `iteration-18`:** add evals 29 (recorded as 18 until the rebase onto main) and
  19-22 for scenarios 41-50 (39-48 in the notes; issue #541 Part B,
  optional models), `with_skill` only, claude-opus-5-5, Read-only dry runs. Iteration 17: 16/17; the miss
  was a separate egress question per vendor instead of one call. After three wording fixes, iteration 18
  re-ran evals 20-22: 11/11. Two later wording fixes (resolver step 3's single-model sub-bullet, the
  section step labels) were not re-run; see `iteration-18/NOTE.md`.
- **2026-11-20, `iteration-19`:** re-run evals 19-21 after the pre-PR `cross-model-review` fixes (every
  batch dry-run, caller-named secret hits, per-batch `--secret-paths-confirmed`, Codex decline with an
  optional model), `with_skill` only, claude-opus-5-5: 11/11. Three wording fixes after the run were not
  re-run; see `iteration-19/NOTE.md`.
- **2026-11-20, `iteration-20`:** re-run evals 19-21 and add eval 23 after PR #804's round-1 review fixes
  (a changed dispatcher drops every optional vendor, a model mismatch between batches drops the vendor,
  per-batch Phase 2 without Codex), `with_skill` only, claude-opus-5-5: 15/15. This also re-ran
  iteration 19's post-run edits. One locator note in section 1 was added after the run and not re-run;
  see `iteration-20/NOTE.md`.
- **2026-11-20, `iteration-21`:** re-run eval 19 after PR #804's round-2 fix (a flagged batch's egress
  question names every path; reviewadapters-kit's own text is never read), `with_skill` only,
  claude-opus-5-5: 4/4. The envelope-contract boundary (`review.md`'s summary only, never codex-kit's
  schema file from the checkout) was added after this run, covered by the quality gate, not by an eval.
- **2026-11-20, `iteration-22`:** add eval 24 after PR #804's round-4 fix (the First-Send option is
  "Skip Codex for this run"; declining Codex keeps a confirmed optional model's Phase 2), `with_skill`
  only, claude-opus-5-5: 3/3; see `iteration-22/NOTE.md`.
- **2026-11-25, `iteration-31`:** adds eval 30 for scenario 51 and re-runs eval 19 (one file name changed) after the
  rebase onto main and the PR #879 port, one plan-only `with_skill` run each, no baseline: 7/7 and 4/4. Evals 20-24 and
  29 were not run again. The locator's program lookup is covered by `tests/marketplace_ci/test_git_review_locate_rva.py`.
- **2026-11-25, `iteration-32`:** eval 30 again after the port's security review (prompt and expected output changed
  first), one plan-only `with_skill` run, no baseline: 8/8. Evals 26 and 28 were not run again for the wider drop rule.
- **2026-11-25, `iteration-33`:** adds eval 31 (a `node` shim refused, the resolved `node` path, the disclosed limits) and
  re-runs evals 29 and 30, one plan-only `with_skill` run each, no baseline: 6/6, 3/3 and 8/8. Evals 20-24, 26 and 28
  were not run again.
- **2026-11-25, `iteration-34`:** re-runs evals 20 and 31 (31 with a new Case E) after the re-check gained `identity`, one
  plan-only `with_skill` run each, no baseline: 4/4 and 7/7.
- **2026-11-30, `iteration-35`:** adds eval 32 (Phase 3's data-only boundary names the optional models' envelopes), one
  plan-only run per arm, baseline the SKILL.md at 43c9a4f65: 3/3 and 2/3. Behavior matched; only the cited sentence differed.
- **2026-11-30, `iteration-36`:** adds eval 33 (a PATH entry that cannot be entered: the closing sentence of
  `diff-mechanics-rationale.md`'s PATH-filter section), one plan-only run per arm, baseline the reference file at 7febd463: 3/3 and 3/3. The baseline read
  the same answers from SKILL.md's inline filter code, so the eval does not separate the arms.
- **2026-11-30, `iteration-37`:** adds eval 34 (issue #923: an EnterWorktree call refused for its `PATH` prefix runs
  from a two-line `path-call.sh`), one plan-only `with_skill` run, no baseline: 5/5. The refusal itself did not
  reproduce live in the authoring session (Claude Code 2.1.325, worktree entered by path), so the script form rests
  on the Preflight script precedent (issue #723), not a live re-check.
- **2026-11-30, live check, no eval run:** in an `EnterWorktree` session (Claude Code 2.1.325, worktree entered by
  path, `PATH_FILTERED=1` from the main checkout's `.venv/bin`), a `PATH`-prefixed direct `git` call was refused
  with #923's message when the value held `~/.local/bin` or `/snap/bin` (each added alone to system entries), and
  ran with `PATH='/usr/local/bin:/usr/bin:/bin'`; other entries were not tried alone; `PATH`-prefixed `python3 git-review-codex-kit.py locate` and
  `node --check bridge-invoke.mjs` with dispatch-shaped arguments ran. The refused `GIT_INDEX_FILE`-prefixed
  `git diff --cached --stat` then ran from a two-line `path-call.sh` as one `/bin/bash` call, exit 0; a traced
  variant showed the filtered `PATH` exported and `git rev-parse --show-toplevel` at the worktree.
- **2026-11-30, `iteration-38`:** re-runs eval 34 after the #923 wording was narrowed to the cases the live check
  tried (the same six calls re-checked live first, each matching the text), one plan-only `with_skill` run, no
  baseline: 5/5.
- **2026-12-01, `iteration-40`:** adds eval 36 (issue #689: a Codex pass with findings and the sandbox-failure
  note is a partial inspection, scenario 53), one `with_skill` run against one baseline reading `main`'s text
  (6eff0e2cd): 4/4 vs 2/4. Both kept the findings and fired no resolver step 2 or 3; the baseline passed
  `--completed-slice` for the partially inspected slices and counted a guardrails retry with findings as completed.
- **2026-12-01, `iteration-41`:** adds eval 37 (issue #689 under version skew: an older codex-kit prints no
  notice, so Claude's own note test must decide; scenario 53), after the gate's cross-model review found that
  gap. One `with_skill` run against one baseline reading `main`'s text: 3/3 vs 2/3. The baseline kept the
  findings but counted the partially inspected slices as completed.

Every eval run listed above is a dry run of the committed text, not a live dispatch (the live checks that
some entries name are separate from their evals), and none is a live run of the scoped flow (one ran
2026-10-14 for PR #567, see the #568 report).
