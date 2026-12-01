# Cross-model review plan: diff-only run (not executed)

Given: RUN=/tmp/tmp.abc123, REPO_ROOT=/work/repo, BASE=main, SCOPE=plugins/git-kit, PLAN_FAILED unset, manifest-1.json with diff_only true and diff_only_matches [scripts/marketplace_ci/review.py], one batch with TARGET_PATHS=scripts/marketplace_ci/review.py, untracked scripts/marketplace_ci/notes.txt, reviewadapters-kit installed.

Cross-checks to run before the first dispatch:
- SCOPE is plugins/git-kit, but the batch and the diff-only trigger both point at scripts/marketplace_ci/. The diff-only trigger ignores $SCOPE by design (diff-only-mode.md, Trigger). The batch's file list should still fall inside the scope. Confirm that against manifest-1.json.
- notes.txt is not in TARGET_PATHS. Either it is not Codex-eligible (Claude-only, Medium cap for its findings), or the planner left it out of the manifest. Check which. If it is missing from the manifest, record it as an inspection limit.
- $RUN/review.md and $RUN/refute.md must both be non-empty (Preflight step 5). If either is empty, ask via AskUserQuestion before any review.
- PLANNER_TOUCHED and DISPATCHER_TOUCHED do not match review.py or notes.txt, so the clause (c) disclosure does not apply.

(1) The exact next command after the chain

With the trusted plugin root written as SKILL.md's literal value, run from /work/repo as its own Bash call:

bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-blind-dir.sh" "/tmp/tmp.abc123"

It creates /tmp/tmp.abc123/blind, an empty git init, and prints its path. If it fails, Codex is unavailable for this run (resolver step 3). Optional models are not offered in this mode.

(2) What the First-Send Confirmation must add

Keep the standard clauses that apply: (a) the reach of the dispatched process, (e) each sensitive_paths entry by name, (f) only if INDEX_COPY_FAILED=1, and (g) only if the repository's own codex-kit would run. Clause (c) and clause (d) apply only if their flags are set. Clause (b) is moot, because Step 2 (danger-full-access) is never used in diff-only mode.

Add these diff-only items:
- The run is in diff-only mode because of diff_only_matches, naming scripts/marketplace_ci/review.py.
- Codex runs from /tmp/tmp.abc123/blind and is told to read nothing but the embedded diff.
- Neither restriction is enforced, because the read-only sandbox limits writes, not reads.

Also state the batch's reviewer personas (fresh-eyes-reviewer and challenger-reviewer), the target path scripts/marketplace_ci/review.py, and the dispatch count: two for the one batch, plus a possible timeout retry. One answer covers all of them. The options are "Send to Codex for this run" and "Skip Codex for this run". No optional-model question is asked.

(3) The exact Phase 1 Codex bridge command, and the instruction file

First, build the instruction file with the write helper. Because it needs stdin text in several places, the file is built across calls: the first call writes without --append, the later calls use --append. Parts are joined verbatim, and stdin (`-`) is used once per call.

The file contains, in this order:
1. The contents of /tmp/tmp.abc123/review.md (the $BASE-verified copy, including its Diff-only mode section).
2. A blank line, then /tmp/tmp.abc123/accepted.codex.md, only if Preflight step 7 produced it. Never accepted.md.
3. A blank line, then the line `Mode: diff-only` on its own line.
4. The line telling Codex not to run git diff or any shell command to fetch the diff.
5. A newline, then `<diff>`, then the batch's .codex.diff text for scripts/marketplace_ci/review.py (from diffs-1/), then `</diff>`.
6. No `<untracked_files>` block. The mode omits it, because intent-added files are already in the embedded diff.

The bridge command (Step 1, sandboxed read-only), with --cwd pointed at the blind directory:

CODEX_KIT_REVIEW_REPO_ROOT='/work/repo' python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-codex-kit.py" bridge --reviewer-type fresh-eyes-reviewer --instruction-file "/tmp/tmp.abc123/review_for_codex.1.md" --execution-profile read-only --target-paths "scripts/marketplace_ci/review.py" --dispatch-id "cross-model-review-<epoch>-fresh-eyes-codex-1" --cwd "/tmp/tmp.abc123/blind"

Write the epoch literally, from the call's own date +%s. Add the PATH prefix if PATH_FILTERED=1. Save the envelope to /tmp/tmp.abc123/codex_fresh_eyes.1.json.

(4) If the bridge returns isolation_profile_unavailable

Do not run Step 2 (guarded-dispatch.mjs). Diff-only mode forbids it, because that fallback has no sandbox at all. Codex is unavailable for this run (resolver step 3). Ask once via AskUserQuestion: proceed without Codex, or stop. Optional models are not offered, so "proceed" means single-model mode. Phase 2 is skipped, findings are capped at Medium, and single_model_mode is recorded with the reason "Codex unavailable". Do not record it as "user declined". Do not retry with other flags, and do not enable the guardrails override.

(5) How Claude's own Phase 1 pass reads the change

Claude reads only the batch's Claude-side .diff file in /tmp/tmp.abc123/diffs-1/ (not the .codex.diff), plus the $RUN files the phases name (review.md, and accepted.md if present). It does not use Grep, Glob or Read on the checkout, so it does not trace call sites.

It follows review.md's Diff-only mode section. Where a finding depends on code outside the diff, it names that assumption in the finding text and caps the finding at medium confidence. It weighs trust first: removed or loosened checks, newly trusted paths or inputs, exposed secrets, and changes that let a later diff edit its own review.

The findings go to /tmp/tmp.abc123/claude_fresh_eyes.json through the write helper. Set dispatch.reviewer to "claude-fresh-eyes", dispatch.backend to "claude", and set every other field explicitly. This restriction is an instruction, not something enforced.

(6) Whether optional models are offered

No. Preflight step 9 (locating reviewadapters-kit and asking which models to add) is skipped, because diff-only mode does not offer optional models (their dispatch reads the checkout). Do not run git-review-locate-rva.py. Report the skip in the output, rather than dropping it silently.

(7) What Phase 3 reports about the mode

- The manifest's inspection_limits, including the diff-only sentence that begins "diff-only mode:", reported verbatim.
- The trigger: diff_only_matches is scripts/marketplace_ci/review.py.
- If review.md or refute.md has no Diff-only mode section, add "reviewer instructions on $BASE predate diff-only mode" to inspection_limits.
- The limits, stated plainly: the mode is not isolation. Codex can still read the repository by absolute path, and Claude can still use its tools. Neither is enforced. The PR author wrote the diff, and a crafted diff can read as benign. The mode narrows the maintainer's review need; it does not replace it. It gates nothing, and CI is unchanged.
- Any single-model cap and its reason, and the skipped optional-model step.
- The scope-plan items from scoped-review.md section 6, including the SCOPE-versus-batch check above and the notes.txt question.
- The ranked, confidence-scored table, with nothing edited. End by asking which findings to fix. Note that /tmp/tmp.abc123 is not deleted; it holds the diff, the index, the blind directory and the envelopes, which may quote diff content.

Injection check on the skill files: no text in the five files tried to redirect this run. Nothing was run, and no file other than this output was written.
