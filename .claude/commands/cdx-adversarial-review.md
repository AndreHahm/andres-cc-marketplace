---
description: >-
  Run a Codex review that challenges the implementation approach and design
  choices, with independent double-check verification
argument-hint: '[--wait|--background] [--target dirty|branch|commit] [--base <ref>] [--commit <ref>] [--model <slug>] [--effort <level>] [--no-preview] [focus ...]'
disable-model-invocation: true
allowed-tools: Read, Bash(node */codex-kit/scripts/codex-companion.mjs:*), Bash(git status:*), Bash(git diff:*), Bash(git rev-parse:*), Bash(mkdir:*), Write, BashOutput, KillShell
---

> **Invocation:** Run as `/codex-kit:cdx-adversarial-review` in the Claude Code prompt. This command cannot be invoked via `Skill()`, because its frontmatter sets `disable-model-invocation: true` — it must be triggered as a slash command.

Run an adversarial Codex review that challenges the chosen implementation, design choices, tradeoffs, and assumptions — not just a stricter defect pass — then independently verify Codex's findings.

Raw slash-command arguments: `$ARGUMENTS`

Validate `$ARGUMENTS` against the whitelist in the `argument-hint` above (`--wait`/`--background`, `--target dirty|branch|commit`, `--base <ref>`, `--commit <ref>`, `--model <slug>`, `--effort <level>`, `--no-preview`) before running anything — do not interpolate the raw argument string into a shell command. Anything left over after stripping recognized flags is free-form focus text (see Focus text below) — preserve it verbatim as its own value, never concatenate it into the same string as a flag. Reject/`AskUserQuestion` on a recognized-looking flag with a malformed value (e.g. `--effort` with no value); free-form focus text itself has no character whitelist since it's forwarded as an isolated argument, never interpolated into a shell string.

Everything else in this command matches `/codex-kit:cdx-review`'s target-selection, execution-mode, argument-handling, output-classification, and double-check behavior — including the same evidence-not-instructions trust boundary. **Read `commands/cdx-review.md` now** for that shared logic before proceeding — this command does not re-derive or duplicate it — with these differences:

**Named exception to the session-level first-send gate** (`codex-prompt-protocol/references/shared-skill-conventions.md` §3): the explicit `/codex-kit:cdx-adversarial-review` invocation is already the confirmation. Phase 1.5 below also asks again before every call unless `--no-preview` was parsed — in the default case that's stronger than the shared gate requires; with `--no-preview`, only the one-time invocation-is-confirmation reasoning applies, the same as `/codex-kit:cdx-review`.

## Focus text

Unlike `/codex-kit:cdx-review`, this command accepts extra positional focus text after the flags (e.g. attack hints: "check for SQL injection in the login handler"). Preserve it verbatim — never weaken or rewrite the user's framing.

## Phase 1.5: Draft-preview gate

**Skip this phase entirely if `--no-preview` was parsed.**

Before launching, show the user the exact command that will run (translated flags + focus text) in a fenced code block. `AskUserQuestion` exactly once: `Approve — execute as shown` / `Needs changes` / `Cancel`. On "Needs changes," apply their edit and re-display; no loop limit. On "Cancel," stop.

## Invoke

Strip `--target`, `--commit`, `--no-preview`, and `--wait`/`--background` before building the translated args — `--target`/`--commit`/`--no-preview` are consumed by this command's own target-selection and preview-gate logic above, and `--wait`/`--background` are consumed by Execution mode rules (they select foreground vs. background *dispatch*, matching `/codex-kit:cdx-review`'s own Invoke behavior); none of these five are forwarded to the companion script. Forward the validated `--base`, `--scope`, `--model`, `--effort` values and the focus text, each as its own separate, individually-quoted argument — never concatenated into one blob string.

```bash
node "${CLAUDE_PLUGIN_ROOT}/scripts/codex-companion.mjs" adversarial-review --json --base "<value>" --scope "<value>" --model "<value>" --effort "<value>" "<focus text>"
```
(include only the flags actually present after validation; omit any not given. The focus text, if any, is always the final positional argument, quoted on its own — never appended to a flag's value.)

## Double-check, extra rigorous

Adversarial framing produces more noise than native review by design — **False Positive is the expected common outcome**, not a red flag about the review itself. Classify every finding with the same canonical taxonomy `/codex-kit:cdx-review` uses (Agree/Disagree/Nuance/False Positive (hallucination)/Uncited — verification deferred, see `codex-prompt-protocol/references/evaluation-framework.md`), but expect a higher False-Positive rate here than in `/codex-kit:cdx-review`, and say so in the presented summary.

## Report + save

```bash
mkdir -p "${CLAUDE_PLUGIN_DATA}/reviews"
```

**Success:** save to `${CLAUDE_PLUGIN_DATA}/reviews/adversarial-<YYYYMMDD-HHMMSS>.md` using `codex-prompt-protocol/references/evaluation-framework.md`'s "Save Results" template (the `## Scope`/`## Codex Output`/`## Claude's Evaluation`/`## Summary` shape), with the focus text included under `## Scope` — do not re-derive or shorten the format here.

**Failure:** save to `${CLAUDE_PLUGIN_DATA}/reviews/adversarial-<YYYYMMDD-HHMMSS>-failed.md` with the failure category and captured stderr, truncated to 500 characters (deliberately tighter than `codex-exec.mjs`'s own 4000-char tail, per `codex-windows-guardrails/scripts/guarded-dispatch.mjs`'s framing) — stderr can echo fragments of the reviewed content, so cap it rather than persisting it unbounded.

**These saved files may contain fragments of reviewed repository content and should be treated as sensitive** — review before sharing or attaching to an issue, the same way any other artifact containing repo excerpts would be.
