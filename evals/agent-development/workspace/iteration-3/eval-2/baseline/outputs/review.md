# Review: `doc-checker` agent (frontmatter and tool scoping)

Reviewed against the `agent-development` skill (SKILL.md, `references/tool-scoping.md`) and
checked with the skill's `scripts/validate-agent.sh` (run on a scratch copy of the file).

## Validator result

`validate-agent.sh`: passed with 1 warning ("description should start with 'Use this agent when...'"),
plus two hints (no process steps, no output format). The validator does not check tool scoping, so the
most serious issue below is not something it reports.

## Findings

### 1. Over-privileged tools: `Write` and `Bash` on a read-only reviewer (Critical)

```yaml
tools: ["Read", "Grep", "Glob", "Write", "Bash"]
```

The agent's whole job is to read docs and **report** accuracy issues. Nothing in its prompt asks it
to create or modify a file or run a command. The skill's rule: read-only reviewer/analysis agents must
not receive `Bash`, `Write`, or `Edit`; restrict to `Read`, `Grep`, `Glob` unless there is a specific,
justified need.

- `Write` lets the agent create or overwrite any file, including the docs it is supposed to only review.
  A reviewer that can "fix" what it reviews is no longer a reviewer.
- `Bash` is not a read-only tool even when used for `cat`/`grep`/`ls`; it can run anything. `Read`,
  `Grep`, and `Glob` already cover every read-only operation this agent needs.
- If the agent is ever run in parallel with other reviewers, `Write`/`Bash` side effects also violate
  the fan-out pattern (no side effects, mergeable output).

**Fix:** `tools: ["Read", "Grep", "Glob"]`. If a real need for `Bash` appears later (for example, a
link-check CLI), grant bare `Bash` and constrain the exact command in the prompt; an agent's `tools`
field has no `Bash(cmd:*)` scoping syntax.

### 2. Description does not follow the trigger format (Major)

```yaml
description: reviews documentation for accuracy
```

The description is what the parent reads to decide whether to delegate. This one is a lowercase noun
phrase with no trigger condition, so delegation will be unreliable and may collide with other
review agents. Required shape: one sentence, `Use this agent when [condition]. Typical triggers
include [A], [B], and [C].` It should also say when *not* to use it.

**Fix (example):**

```yaml
description: Use this agent when documentation (README, docs/, guides) needs a read-only accuracy review against the actual code. Typical triggers include "check these docs are still accurate", "review the README for stale claims", and proactively after a change to documented behavior.
```

### 3. Name is acceptable but generic (Minor)

`doc-checker` is valid (lowercase, hyphens, 3-64 chars). "checker" is vague; `doc-accuracy-reviewer`
states the role and matches the read-only intent. Optional.

### 4. `model: inherit` and `color: blue` (Pass)

`inherit` is the recommended default. `blue` fits the analysis/review convention; make sure no other
agent in the same plugin also uses `blue`.

## Body issues that interact with the frontmatter (outside the strict scope, briefly)

- The body never states what the output is (where findings go, what format). Without that, the
  `Write` grant invites the agent to write a report file somewhere; after removing `Write`, state that
  findings are returned in the final message.
- No process steps (which files to read, how to verify a claim against the code, self-check last).
- `## When to invoke` exists but its two bullets are generic ("When documentation changes"); use 2-4
  concrete prose scenarios, including a proactive one.
- Add a line saying the agent must never modify files, so the prompt and the tool list agree.

## Corrected frontmatter

```yaml
---
name: doc-accuracy-reviewer
description: Use this agent when documentation (README, docs/, guides) needs a read-only accuracy review against the actual code. Typical triggers include "check these docs are still accurate", "review the README for stale claims", and proactively after a change to documented behavior.
tools: ["Read", "Grep", "Glob"]
model: inherit
color: blue
---
```

## Summary

| # | Issue | Severity | Fix |
|---|-------|----------|-----|
| 1 | `Write` and `Bash` granted to a read-only reviewer | Critical | `tools: ["Read", "Grep", "Glob"]` |
| 2 | Description lacks "Use this agent when..." trigger format | Major | Rewrite as one trigger sentence |
| 3 | Generic name | Minor | Optional rename to `doc-accuracy-reviewer` |
| 4 | `model`, `color` | Pass | None |

Next step after applying fixes: re-run `validate-agent.sh` and `plugin-rulebook` on the final file.
