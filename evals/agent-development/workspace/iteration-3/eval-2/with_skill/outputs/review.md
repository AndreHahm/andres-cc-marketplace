# Review: `doc-checker` agent

Reviewed against the `agent-development` skill (SKILL.md frontmatter rules, `references/tool-scoping.md`,
and `references/validation.md` Phase 4: Tool Scoping).

## Summary

The agent's job is read-only: "Read the docs and report accuracy issues." Its `tools` list still grants
`Write` and `Bash`. That is the main problem. The description also does not follow the required format.
`name`, `model` and `color` are valid.

| Field | Verdict | Note |
|-------|---------|------|
| `name: doc-checker` | OK | Lowercase and hyphenated, 11 characters (range 3 to 64), not generic |
| `description` | Issue (Major) | One fragment, no "Use this agent when ...", no triggers |
| `tools` | Issue (Critical) | `Write` and `Bash` are over-privileged for a reviewer |
| `model: inherit` | OK | The recommended default |
| `color: blue` | OK | Valid value; blue fits analysis/review work |
| Body | Issue (Minor) | No process steps and no output format |

## Issues

### 1. Over-privileged tools: `Write` and `Bash` (Critical)

`tools: ["Read", "Grep", "Glob", "Write", "Bash"]`

- The body says the agent reads docs and reports issues. Nothing in it writes a file or runs a command.
- The skill says read-only reviewer and analysis agents must not receive `Bash`, `Write` or `Edit`. The
  Phase 4 matching table lists "Read-only analysis" and "Code review" as Read, Grep, Glob, and says to
  deny Write, Edit and Bash.
- `Bash` is not a read-only tool even when it is only used for `cat`, `grep` or `ls`. It can run any
  command, so it is a full write and execute capability.
- `Write` lets the agent overwrite the docs it is supposed to review. A reviewer returns findings to its
  caller and does not need to save them itself.
- If this is a plugin agent, `hooks:` and `permissionMode` are not honored. The `tools` list is then the
  only control on what the agent can do, so it has to be narrow.

Fix:

```yaml
tools: ["Read", "Grep", "Glob"]
```

If a real need for `Bash` appears later (for example, a link checker CLI), grant bare `Bash`, not
`Bash(cmd:*)` (agent `tools` has no scoping syntax, and that form is an R6 violation). Then restrict it in
the body to that one command, and write down why it is needed.

### 2. Description is too weak to trigger delegation (Major)

`description: reviews documentation for accuracy`

- It does not start with "Use this agent when ...". The required format is two or three sentences:
  `Use this agent when [condition]. Typical triggers include [A], [B], and [C].`, plus an optional scope
  sentence.
- It names no triggers and no scope, so the parent has little to match a request against. It also does
  not say when not to use the agent.
- It is a lowercase fragment, not a sentence.

Suggested fix:

```yaml
description: Use this agent when documentation needs a read-only accuracy check against the code or facts it describes. Typical triggers include "review these docs for accuracy", "is the README still correct", and proactively after documentation files change. It reports issues only and never edits files.
```

### 3. Thin system prompt (Minor)

The body is one sentence followed by `## When to invoke`. That section is present and has two scenarios,
which is within the 2 to 5 range. Missing:

- Process steps: which docs to read, what to compare them against (source code, config, other docs),
  and how to check each claim.
- An output format, for example one finding per issue with file, line, the claim, what is actually
  true, and severity.
- Edge cases, such as docs with no matching source, or claims that cannot be checked.

The `## When to invoke` bullets are short. They could name the proactive trigger ("after a PR changes
files under `docs/` or a README") and the reactive one ("the user asks whether the docs are still
accurate").

## Validator expectation

`scripts/validate-agent.sh` was not run, because the agent text exists only inline and the task allowed
writing to this one file only. Reading the script's checks, it would report:

- 0 errors and 1 warning: the description does not start with "Use this agent when...".
- Hints about missing process steps and a missing output format.

The validator would **not** flag the `Write`/`Bash` grant. Its read-only check only fires when the
description itself says "read-only", "review-only" or "analysis-only", and this description says none of
those. A clean validator run is therefore not evidence that the tool scoping is correct. Adding "never
edits files" or "read-only" to the description, as suggested above, makes the validator catch a future
regression.

## Corrected frontmatter

```yaml
---
name: doc-checker
description: Use this agent when documentation needs a read-only accuracy check against the code or facts it describes. Typical triggers include "review these docs for accuracy", "is the README still correct", and proactively after documentation files change. It reports issues only and never edits files.
tools: ["Read", "Grep", "Glob"]
model: inherit
color: blue
---
```

Before finalizing the edited file, run `scripts/validate-agent.sh` on it and run `plugin-rulebook` on the
final state.
