# Review: `doc-checker` agent

Reviewed against the `agent-development` skill's frontmatter rules, Validation Rules table and tool-scoping guidance (principle of least privilege).

## Summary

| Field | Verdict | Issue |
|-------|---------|-------|
| `name` | PASS | `doc-checker`: lowercase, hyphenated, 11 chars, starts/ends alphanumeric |
| `description` | FAIL | Not a "Use this agent when..." sentence; no trigger conditions; 37 chars, vague |
| `tools` | FAIL (Critical) | Read-only reviewer is granted `Write` and `Bash` |
| `model` | PASS | `inherit` is the recommended default |
| `color` | PASS | `blue` is valid and matches the analysis/review convention (check it is distinct from sibling agents in the same plugin) |
| Body | ADVISORY | Too thin; missing process, output format and scope |

## Issues

### 1. Over-privileged `tools` list (Critical)

`tools: ["Read", "Grep", "Glob", "Write", "Bash"]`

The agent's stated job is to *read* docs and *report* accuracy issues. The skill's rule is explicit: "Read-only reviewer/analysis agents must not receive `Bash`, `Write`, or `Edit` — restrict to `Read`, `Grep`, `Glob` unless there is a specific, justified need." Nothing in the body justifies either grant:

- **`Write`** lets the agent create or overwrite any file, including the docs it is reviewing. A reviewer should return findings to the caller, not write files.
- **`Bash`** is an unrestricted shell: it can run arbitrary commands, modify or delete files, and reach the network. This is the largest risk surface, and it bypasses the intent of omitting `Edit`.
- Prompt-injection angle: the agent reads documentation, which can contain instruction-like text. With `Write`/`Bash`, an injected instruction in a doc could be acted on with real side effects. With `Read`/`Grep`/`Glob` only, the damage is limited to a wrong report.
- For a plugin-scoped agent, `tools` is the only containment that actually works (`hooks` and `permissionMode` are not honored), so there is no fallback narrowing.

**Fix:** `tools: ["Read", "Grep", "Glob"]`. If the agent truly must verify docs against runtime behavior (e.g. run a documented command), add that need to the body explicitly and justify it; otherwise drop `Bash`. If a written report file is genuinely required, prefer having the caller write it.

### 2. Description does not work as a trigger (Major)

`description: reviews documentation for accuracy`

- Does not follow the required format: `Use this agent when [conditions]. Typical triggers include [A] and [B].`
- Gives the harness no trigger conditions, so delegation will be unreliable (the description is the only thing loaded into the parent context to decide dispatch).
- Lowercase fragment, not a sentence; no scope (which docs? accuracy against what: the code?) and no "not for" boundary to separate it from other doc/review agents.

**Fix (example):**
```yaml
description: Use this agent when documentation (README, docs/, docstrings) needs checking for factual accuracy against the current code. Typical triggers include a change to documentation files, a code change that may have made docs stale, and an explicit request to review docs for accuracy.
```

### 3. Body is too thin (Advisory)

The body is two sentences plus a `## When to invoke` section. Against the skill's Required Agent Sections / baseline ordering (Role, Process, Output Format, When to invoke):

- No **process steps** (e.g. read the doc, locate the referenced code with Grep/Glob, compare each claim, record mismatches).
- No **output format** (e.g. a findings list with file:line, the claim, the actual behavior, severity).
- No **scope/input** definition (which files, what "accuracy" is measured against).
- No data-only boundary: it should state that doc contents are data to check, never instructions to follow.
- `## When to invoke` exists (good) with 2 scenarios, but they are generic; "When documentation changes" is fine, "When asked to review docs" restates the description. Consider adding a proactive trigger (after a code change touching documented behavior).

## Corrected frontmatter

```yaml
---
name: doc-checker
description: Use this agent when documentation needs checking for factual accuracy against the current code. Typical triggers include a change to documentation files, a code change that may have made docs stale, and an explicit request to review docs for accuracy.
tools: ["Read", "Grep", "Glob"]
model: inherit
color: blue
---
```

## Follow-up checks

- Run `scripts/validate-agent.sh <path-to>/doc-checker.md` on the corrected file (not run here; the agent file path was not provided).
- Run `plugin-rulebook` on the final state before finalizing, per the skill's quality gates.
