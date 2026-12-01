# Diff-Only Mode (issue #843)

A change to review-dispatch-critical code (in this marketplace, CI's Tier 1: the code `Codex delta
review` dispatches reviewers with) is refused by CI's automated review, and only the maintainer's
attested bypass lets it merge. Diff-only mode gives such a change an automated local review before the
PR opens or before the bypass is attested. It informs the maintainer's review; it gates nothing, and
CI is unchanged.

## Trigger

The planner sets `diff_only: true` in the manifest when a changed file (untracked included, whatever
`$SCOPE` says) is listed in the tracked settings' `cross_model_review_diff_only_files` or matches a
`cross_model_review_diff_only_patterns` regular expression (Python `re.search`). `diff_only_matches`
names those files. Only the settings on `$BASE` count, never the working tree or the local file, so the
diff under review cannot remove its own trigger. A repository whose base has no such keys never enters
the mode. The planner fails closed: when the settings file exists on `$BASE` but cannot be read or
parsed, or a diff-only key holds anything but a list of valid entries, it exits 2 (Planner failure
below) instead of leaving the mode off.

In this marketplace the files list equals `TIER1_FILES` in `scripts/marketplace_ci/trust_boundary.py`,
and the patterns are CI's two added-file refusals (an importable top-level shadow, a shadow under
`scripts/`). The patterns match any changed file, not only an added one, so the mode can trigger more
often than CI refuses; that only costs a stricter review. A test keeps both lists in step with CI
(`tests/marketplace_ci/test_git_review_scope_script.py`). CI's symlink refusals under `scripts/` and at
the top level have no settings entry: a symlink change alone does not trigger the mode.

## Planner failure

The mode is known only from the manifest, so with `PLAN_FAILED=1` it is unknown. Before offering the
unscoped fallback, read `$BASE`'s tracked settings with
`git show "$BASE:plugins/git-kit/git-kit.settings.json"` (ungranted, so it prompts). If they set
`cross_model_review_diff_only_files` or `cross_model_review_diff_only_patterns` to a non-empty list, or
the read fails for any reason other than git reporting that the path does not exist on `$BASE`, do not
offer the unscoped review: stop, and report that the diff-only check could not run. Offer it only when
the file does not exist on `$BASE`, or parses as a JSON object that sets neither key.

## What changes

- **Preflight.** After the chain returns, run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-blind-dir.sh" "$RUN"`
  from `$REPO_ROOT`. It creates `$RUN/blind`, an empty `git init` with no files (`codex exec` refuses a
  working directory outside a git repository), and prints its path. If it fails, Codex is unavailable
  for this run (resolver step 3). Optional models are not offered in this mode: their dispatch reads
  the checkout.
- **First-Send Confirmation.** Add: the run is in diff-only mode because of `diff_only_matches` (name
  them), Codex runs from `$RUN/blind` and is told to read nothing but the embedded diff, and neither is
  enforced, since the read-only sandbox limits writes, not reads.
- **Codex dispatch.** Use Step 1 with `--cwd "$RUN/blind"` instead of `--cwd "$REPO_ROOT"`, with the
  same `--target-paths` (they resolve inside the blind directory and need not exist there), and set
  `CODEX_KIT_REVIEW_REPO_ROOT` to `$RUN/blind` wherever a dispatch would set it to `$REPO_ROOT`: the
  launcher drops it, but a direct `bridge-invoke.mjs` call keeps it and refuses a `--cwd` outside it. Never use
  Step 2: an `isolation_profile_unavailable` failure makes Codex unavailable for this run (resolver
  step 3), because the fallback has no sandbox at all.
- **Instruction files.** In both the Phase 1 and the Phase 2 file, put the line `Mode: diff-only` on
  its own line directly before the line about not running `git diff`, and leave out the
  `<untracked_files>` block: the intent-added files are already in the embedded diff.
- **Claude's own passes.** Read only the batch's `.diff` files in `$RUN/diffs-1/` and the `$RUN` files
  the phases name. No `Grep`, `Glob` or `Read` on the checkout, and follow `$RUN/review.md`'s Diff-only
  mode section as if `Mode: diff-only` were given. This limit is an instruction, not enforced.
- **Phase 3.** The manifest's `inspection_limits` already holds the diff-only sentence; report it. If
  `$RUN/review.md` or `$RUN/refute.md` has no Diff-only mode section (a `$BASE` from before this
  change), add "reviewer instructions on $BASE predate diff-only mode" to `inspection_limits`.

## Limits

- **Not isolation.** Codex can still read the repository by an absolute path, and Claude can still use
  its tools. Both are told not to, and the report says it is not enforced. The PR author also wrote the
  diff text, so reading the diff instead of the files narrows what the reviewer sees; it does not make
  the input trusted.
- **A crafted diff** can still read as benign to a model. The mode narrows the need for the
  maintainer's own review of such a change; it does not replace it.
