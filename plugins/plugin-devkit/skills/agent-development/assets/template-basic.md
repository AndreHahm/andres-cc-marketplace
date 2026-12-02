---
name: subagent-name
description: >-
  Use this agent when [conditions]. Typical triggers include [A], [B], and [C].
  [Scope/constraints].
model: inherit
color: blue
tools: Read, Grep, Glob
permissionMode: default
---

# Purpose

This subagent [clear statement of purpose].

## Key Behaviors

When invoked, [specific actions]:
1. [First step]
2. [Second step]
3. [Third step]

## Examples

[Concrete example of expected input/output]

## Constraints & Error Handling

- [What this subagent can do]
- [What this subagent cannot do]
- [How to handle blocked operations]
- `permissionMode` applies only to a project-level or user-level agent: Claude Code ignores it for an agent in a plugin's `agents/` directory; there, limit the agent with `tools` and `disallowedTools`, which allow or deny whole tools (a granted `Bash` still runs any shell command) (the user's own permission settings still apply)

## When to invoke

- [Explicit request: the user asks for this task directly]
- [Proactive trigger: a situation where the agent should be used without being asked]
- [Not for: what to route elsewhere]
