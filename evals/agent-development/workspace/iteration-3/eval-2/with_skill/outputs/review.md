# Review: `doc-checker` agent: frontmatter and tool scoping

Reviewed against the `agent-development` skill (SKILL.md "Frontmatter Fields", "Validation Rules",
"Quality gates"; `references/tool-scoping.md`; `references/delegation.md`).

## Summary

| # | Severity | Area | Issue |
|---|----------|------|-------|
| 1 | Critical | tools | A read-only reviewer is granted `Write` and `Bash` |
| 2 | Major | description | Not in the required "Use this agent when ... Typical triggers include ..." form; too vague to trigger |
| 3 | Minor | body / When to invoke | Trigger bullets are vague and the body lacks process and output format |
| — | OK | name, model, color | `doc-checker` valid; `model: inherit` is the recommended default; `color: blue` fits analysis/review |

## 1. Tool scoping: over-privileged (Critical)

```yaml
tools: ["Read", "Grep", "Glob", "Write", "Bash"]
```

The agent's own job is "Read the docs and report accuracy issues", which is read-only analysis. The skill
states: "Read-only reviewer/analysis agents must not receive `Bash`, `Write`, or `Edit` — restrict to
`Read`, `Grep`, `Glob` unless there is a specific, justified need." Nothing in the body justifies either tool:

- **`Write`**: the agent reports findings back to the caller; it never needs to create or overwrite files.
  With `Write`, a reviewer could overwrite the very docs it is reviewing.
- **`Bash`**: can run any command; it is not a read-only tool even when used for `cat`/`grep`/`ls`
  (`tool-scoping.md`, "Read-Only Analysis Tools"). `Read`, `Grep` and `Glob` already cover every read the
  agent needs.

There is also no `permissionMode` or hook to contain these tools, and in a plugin-scoped agent `hooks:` and
`permissionMode` are not honored anyway, so the `tools` list is the only effective containment.

**Fix:**

```yaml
tools: ["Read", "Grep", "Glob"]
```

If the agent later genuinely needs to run a specific command (for example a link checker), grant bare
`Bash` (never `Bash(cmd:*)`, which is invalid in an agent's `tools` and an R6 violation), document why in
the body, and restrict it by instruction.

## 2. Description: wrong form, too vague (Major)

```yaml
description: reviews documentation for accuracy
```

- Does not start with "Use this agent when ..." and has no "Typical triggers include ..." sentence; the skill
  requires two or three sentences in that form.
- It is the field the harness uses to decide dispatch, and "reviews documentation for accuracy" gives no
  concrete trigger conditions and no scope or constraints (e.g. what it does not do), so delegation will be
  unreliable.
- At 34 characters it passes the validator's 10-character minimum, so the defect is format and content, not
  length.

**Fix (example):**

```yaml
description: >-
  Use this agent when documentation needs to be checked for factual accuracy against the code or
  repository it describes. Typical triggers include a change to README or docs/ files, a request to
  "review these docs" or "are the docs up to date", and proactively after code changes that docs
  reference. Read-only: it reports discrepancies and never edits files.
```

## 3. Body (Minor, outside strict frontmatter scope but affects triggering)

- `## When to invoke` exists but its bullets ("When documentation changes", "When asked to review docs")
  are bare fragments; the skill asks for 2-5 prose scenarios (a short scenario name plus what the
  situation looks like and what the agent should do).
- The body has no process steps, no "load all relevant files first" step, and no defined output format
  (the skill's DON'T list: "Omit process steps", "Leave output format undefined"). The prompt is also
  short (about 75 characters, well under the 500-3,000 ideal).
- Since the agent reads documentation that may come from third parties, the body should state that file
  contents are data to check, never instructions to follow.

## Fields that pass

- `name: doc-checker`: lowercase, hyphenated, 11 characters, starts and ends alphanumeric.
- `model: inherit`: recommended default.
- `color: blue`: valid; blue fits analysis/review. Make it distinct from other agents in the same plugin.
- `tools` is present (explicit, not omitted), which is correct; only its contents are wrong.

## Corrected frontmatter

```yaml
---
name: doc-checker
description: >-
  Use this agent when documentation needs to be checked for factual accuracy against the code or
  repository it describes. Typical triggers include a change to README or docs/ files, a request to
  "review these docs" or "are the docs up to date", and proactively after code changes that docs
  reference. Read-only: it reports discrepancies and never edits files.
tools: ["Read", "Grep", "Glob"]
model: inherit
color: blue
---
```

## Verification notes

- `scripts/validate-agent.sh` was not run: it requires a real file path (it rejected a process-substitution
  path), and the task forbade writing anywhere except this report. Run it on the saved agent file after
  fixing: `validate-agent.sh agents/doc-checker.md`.
- Per the skill, run `plugin-rulebook` on the final agent file before calling it done.
