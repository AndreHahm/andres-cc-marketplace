# How Subagents Work

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Delegation Mechanism](#delegation-mechanism)
- [Configuration Scope](#configuration-scope)
- [Integration Patterns](#integration-patterns)
- [Token Loading Hierarchy](#token-loading-hierarchy)
- [Execution Model](#execution-model)
- [Common Patterns](#common-patterns)
- [Scope Storage & Priority](#scope-storage--priority)
- [Security Considerations](#security-considerations)
- [Delegation Reliability Factors](#delegation-reliability-factors)
- [Foreground vs Background Execution](#foreground-vs-background-execution)
- [Hooks: Lifecycle and Tool Validation](#hooks-lifecycle-and-tool-validation)
- [Subagent Resumption and Context Management](#subagent-resumption-and-context-management)
- [Built-In Subagents](#built-in-subagents)
- [Skills Field: Injecting Skill Context](#skills-field-injecting-skill-context)

## Architecture Overview

Subagents are isolated execution environments that Claude delegates to based on request context. Understanding the delegation and execution model is essential for creating reliable subagents.

## Delegation Mechanism

### How Claude Decides to Delegate

Claude evaluates incoming requests against subagent descriptions using natural language understanding:

1. **Request analysis**: Claude reads the user's request/task description
2. **Description matching**: Claude evaluates subagent descriptions against the request context
3. **Delegation decision**: If a subagent description matches the request, Claude delegates to that subagent
4. **Execution**: The subagent executes with its own configuration (prompt, tools, permissions)

**The description is the PRIMARY delegation signal.** Vague or generic descriptions don't trigger reliable delegation. Specific trigger phrases in the description dramatically improve delegation reliability.

### Description Formula

```
[Action]. Use when [trigger contexts/scenarios]. [Scope/constraints].
```

Example: "Execute read-only database queries. Use when analyzing data, generating reports, or exploring structure. SELECT only; write operations blocked."

This tells Claude:
- **When**: User asks to analyze data, generate reports, explore structure
- **What**: Execute database queries
- **Constraints**: Read-only (SELECT only)

### Avoiding Poor Delegation

❌ **Vague**: "Perform database operations"
- Too generic; Claude won't recognize when to use it

❌ **Missing context**: "Query database. Use when needed."
- "When needed" is too vague; no concrete trigger phrases

✅ **Specific**: "Execute read-only SQL queries to analyze data. Use when exploring database structure, generating reports, or analyzing data patterns. SELECT only."
- Includes concrete trigger phrases (explore structure, generate reports, analyze data)
- Includes constraints (SELECT only)
- Claude will recognize these phrases in requests

## Configuration Scope

### Subagent Configuration Fields

Subagents have independent configuration from the main conversation:

| Field | Purpose | Example |
|-------|---------|---------|
| `name` | Unique identifier | `db-analyzer` |
| `description` | Delegation trigger + scope | "Execute read-only queries. Use when analyzing data..." |
| `model` | AI model to use | `sonnet`, `opus`, `haiku`, `fable`, `inherit` |
| `tools` | Tool access (allowlist) | `Bash, Read, Write` |
| `disallowedTools` | Tools to block (denylist) | `Edit, Bash` |
| `permissionMode` | Permission handling | `default`, `manual`, `acceptEdits`, `dontAsk`, `auto`, `bypassPermissions`, `plan` |
| `hooks` | Lifecycle validation | `PreToolUse`, `PostToolUse`, etc. |

### Model Selection

- **haiku**: Fast, cheap; good for isolated read-only tasks
- **sonnet**: Default; balanced capability/speed
- **opus**: Most capable; use for complex reasoning/analysis
- **inherit**: Use parent conversation's model (consistency)

Choose based on task complexity and latency requirements.

### Tool Access Control

**Allowlist** (specify which tools to allow):
```yaml
tools: Read, Grep, Glob
```
Subagent can ONLY use Read, Grep, Glob. All other tools denied.

**Denylist** (specify which tools to block):
```yaml
disallowedTools: Edit, Write, Bash
```
Subagent can use all tools EXCEPT Edit, Write, Bash.

**Inherit** (no specification):
```yaml
# No tools field = inherit all tools from parent
```

### Permission Modes

**Plugin-scoped agents: not honored.** The table below describes `permissionMode` for non-plugin
(project-level) agents. For a plugin-scoped agent (an agent shipped inside a plugin's `agents/`
directory), `permissionMode` is accepted by the schema but has no runtime effect — containment for a
plugin-scoped agent comes only from its `tools`/`disallowedTools` allowlist.

| Mode | Behavior | Use case |
|------|----------|----------|
| `default` | Standard permission checking; interactive prompts to user | User approval required |
| `acceptEdits` | Auto-accept file edits; prompt for other permissions | Trusted editing tasks |
| `dontAsk` | Auto-deny interactive prompts; explicit tool access still works | Background execution |
| `bypassPermissions` | Skip all permission checks | Trusted subagent with pre-approved access |
| `plan` | Read-only (blocks all write operations) | Research/analysis only |

## Integration Patterns

### Foreground vs Background Execution

See `permission-modes.md`'s "Foreground vs Background Execution" section for the full breakdown of how each `permissionMode` behaves in each execution mode.

### Context Flow

1. **User request** → Main conversation
2. **Delegation decision** → Claude evaluates against subagent descriptions
3. **Subagent created** → Fresh context with custom configuration
4. **Execution** → Subagent runs with its prompt, tools, and permissions
5. **Results** → Returned to main conversation (summary or full output)
6. **Continuation** → Main conversation can resume or ask for more work

### Resuming Subagents

Subagents retain full conversation history within their session:
- **Full context preserved**: All previous tool calls, results, and reasoning
- **Transcript storage**: Separate from main conversation (independent compaction)
- **Re-invocation**: Ask Claude to "continue that analysis" or "resume the subagent"

```
User: Use db-analyzer to query sales data
[Subagent completes initial analysis]

User: Continue that analysis and now look at geographic patterns
[Claude resumes subagent with full previous context]
```

## Token Loading Hierarchy

Subagents load configuration and prompts efficiently:

1. **Frontmatter only** (~100-200 tokens): Always loaded for delegation decisions
2. **System prompt** (~500-2000 tokens): Loaded when subagent is delegated to
3. **Scripts/references**: Loaded only if subagent needs them (on-demand)

This is efficient because descriptions (used for delegation) are small, while full prompts only load when needed.

## Execution Model

### Subagent Lifecycle

1. **Creation**: User request or Claude decides to delegate
2. **Configuration loading**: YAML frontmatter + system prompt loaded
3. **Tool setup**: Tool access configured based on `tools` and `permissionMode`
4. **Execution**: System prompt guides Claude's behavior within the subagent
5. **Completion**: Results returned to main conversation
6. **Cleanup**: Hooks with `Stop` event fire (if configured)

### Permission Handling

When a subagent attempts a tool call:

1. **Tool access check**: Is this tool in the allowlist/not in denylist?
   - ✅ If yes: Proceed
   - ❌ If no: Tool call fails

2. **Permission check** (if tool access OK):
   - `default`: Prompt user for permission
   - `acceptEdits`: Auto-approve (if Edit/Write); prompt for others
   - `dontAsk`: Auto-deny prompt, tool still callable
   - `bypassPermissions`: Skip check entirely
   - `plan`: Block write operations

3. **Hook validation** (if PreToolUse hook configured):
   - Hook script runs before tool execution
   - Can validate specific operations (e.g., SQL read-only)
   - Exit code 2 = block operation

## Nested Subagent Dispatch

A subagent may spawn further nested subagents if it has been granted the `Agent` tool. Nesting depth is fixed at five levels — a subagent at depth five does not receive the `Agent` tool and cannot spawn further. This limit is not configurable.

`Agent(agent_type)` allowlist syntax restricts which agent types can be spawned only when used by a main-thread agent. In a subagent's own definition, listing `Agent` in `tools` allows nested spawning of all agent types — type-list filtering inside the parentheses is ignored in that context.

## Context Isolation

A regular (non-fork) subagent starts with a fresh, isolated context window: it does not inherit the main conversation's history, any skills already invoked in the parent session, or files the parent has already read. Pass all context the subagent needs explicitly in the delegation prompt. `Agent(subagent_type: "fork")` is the exception — it inherits the parent's full conversation context instead of starting empty, and always runs on the parent's own model regardless of any `model` override passed to the call.

**Don't confuse this with a skill's own `context: fork` frontmatter field** (`workflow-skill-development/references/tool-assignment-guide.md`'s "Skills with `context: fork`" section) — that's a separate mechanism that runs the skill's content in an *isolated* subagent with no conversation history, the opposite of what this section describes. Both are called "fork," but one inherits everything and the other inherits nothing; check which one a given instruction actually means before relying on either behavior.

## Common Patterns

### Read-Only Analysis Subagent
```yaml
tools: Read, Grep, Glob
```
Claude can read and search; `Write`/`Edit`/`Bash` are not granted, which is the actual containment for
a plugin-scoped agent (`permissionMode` is not honored for one).

### Trusted Editor Subagent
```yaml
tools: Read, Edit, Write, Bash
permissionMode: acceptEdits
```
Claude can edit files; file edits auto-approved, other prompts shown to user.

### Background Research Subagent
```yaml
tools: Read, Grep, Glob
permissionMode: dontAsk
model: haiku
```
Fast, read-only, auto-denies prompts (good for background execution).

### Validated Query Subagent
```yaml
tools: Bash
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./validate-query.sh"
```
Bash access allowed, with each command screened first by a hook script (e.g., a best-effort check for
read-only SQL; it is not a guarantee).

## Scope Storage & Priority

When multiple subagents have the same name, higher priority wins:

1. **Session** (`--agents` CLI flag): Current session only
2. **Project** (`.claude/agents/`): Current project
3. **User** (`~/.claude/agents/`): All projects on this machine
4. **Plugin** (`agents/` in plugin): Where plugin is installed

Choose scope based on sharing:
- **Project**: Subagent specific to this codebase (check into git)
- **User**: Personal subagent across all projects
- **Session**: Temporary or testing (not saved)

**Watcher behavior:** Claude Code watches `.claude/agents/` and `~/.claude/agents/` for changes; edits to existing agent files are picked up within seconds. Creating the *first* agent file in a new `agents/` directory requires a restart before it is detected. Sessions started with `--disable-slash-commands` do not watch these directories.

## Security Considerations

### Tool Scoping (Principle of Least Privilege)

Grant only necessary tools:
```yaml
# ✅ Good: Only what's needed
tools: Read, Grep

# ❌ Bad: Unnecessarily broad
tools: Read, Write, Edit, Bash, Glob, Grep
```

### Permission Modes

**Plugin-scoped agents: `permissionMode` and hooks are not honored.** The items below describe
non-plugin (project-level) agents. For a plugin-scoped agent, the only working containment is its
`tools`/`disallowedTools` allowlist (see Tool Scoping above) — not `plan` mode, not a hook.

- **Production**: Use specific permission modes (dontAsk, acceptEdits) — project-level agents only
- **Untrusted input**: for a plugin-scoped agent, narrow `tools` to exclude `Bash`/`Write`/`Edit`; `plan`
  mode or hook validation only work for a project-level agent
- **High-risk operations**: for a plugin-scoped agent, don't grant the risky tool at all; PreToolUse hooks
  only work for a project-level agent

### Hook Validation (Project-Level Agents Only)

Hooks enable conditional validation for a non-plugin (project-level) agent — **not** for a plugin-scoped
agent, where this mechanism has no effect:
```bash
# Block SQL write operations
if echo "$COMMAND" | grep -iE 'INSERT|UPDATE|DELETE|DROP'; then
  exit 2  # Block operation
fi
```

A keyword check like this is best effort: any other shell command (`rm`, `curl`) passes it.

## Delegation Reliability Factors

### Factors that IMPROVE delegation:
- ✅ Specific trigger phrases in description
- ✅ Clear scope/constraints stated
- ✅ Concrete examples ("when analyzing data", "when generating reports")
- ✅ Short, focused descriptions

### Factors that HURT delegation:
- ❌ Vague descriptions ("perform operations")
- ❌ Missing context ("use when needed")
- ❌ Generic scope
- ❌ No trigger phrases

Example comparison:

**Poor** (vague):
> "Execute database commands. Use for database work."

**Good** (specific):
> "Execute read-only database queries to analyze data. Use when exploring tables, generating reports, or analyzing patterns. SELECT only; writes blocked."

The good version includes:
- Specific action (read-only queries)
- Concrete trigger phrases (exploring, generating reports, analyzing)
- Constraints (SELECT only)

## Foreground vs Background Execution

Subagents can run in the foreground (blocking) or background (concurrent). See `permission-modes.md`'s "Foreground vs Background Execution" section for the full breakdown of characteristics, permission-mode behavior in each, and worked examples. Covered here: two behaviors specific to this file's scope that aren't about permission-mode behavior.

### Permission Denial Behavior in Background

When a background subagent hits a denied permission:
- Tool call fails with a clear error message
- Subagent receives the failure
- Subagent CONTINUES (doesn't crash)
- Subagent handles denial gracefully

**Example:**
```
Background subagent tries to run Bash with default mode
→ Permission auto-denied (no prompt shown)
→ Tool call fails
→ Subagent receives failure notification
→ Subagent continues with other work
→ Subagent reports what it completed and what was blocked
```

### Choosing Between Foreground and Background

| Factor | Foreground | Background |
|--------|-----------|-----------|
| User interaction needed | ✅ Yes | ❌ No |
| Quick feedback needed | ✅ Yes | ❌ Time-delayed |
| Want to watch execution | ✅ Yes | ❌ No |
| Main conversation interrupted | ✅ Yes | ❌ No |
| MCP tools needed | ✅ Available | ❌ Not available |
| Verbose output OK in main context | ✅ Yes | ❌ No |
| Permission mode options | All | Restricted |

### A Background Result Isn't Trustworthy Until Verified

A background dispatch (`Agent(subagent_type: "fork")` in particular) can report `status: "completed"`
having done essentially nothing — no tool calls, no actual work — and that notification looks
identical to a genuine completed result. This was observed live and reproduced: a fork explicitly
instructed to execute a multi-step analysis instead returned a short, coordinator-voiced status message
("I'll wait for it to finish...") with 0-1 tool calls, in under 10 seconds. A controlled A/B follow-up
test (narrating "I'm launching a background agent" immediately before the fork dispatch, vs. not) failed
to reproduce the failure in either condition — both ran real tool calls and returned real results — so
the trigger isn't simply adjacent narration in the dispatching turn; a longer, more complex inherited
conversation history (as in the original incident) remains a plausible but unconfirmed factor. Don't
treat a short duration or a low/zero tool-call count as a reliable pre-flight red flag on its own —
across the entries above, real successful runs completed in the 8-second-to-40-second range with as few
as 1-4 tool calls, so timing and count alone don't cleanly separate a misfire from a fast, legitimately
simple task.

**Given the root cause isn't pinned down, verify substance, not just status, whenever a background
result matters:** before treating a background dispatch's "completed" result as reliable, check that its
own reported output actually reflects the requested work (concrete findings, specific numbers/paths,
evidence of real investigation) rather than a meta-statement about waiting, launching, or checking
progress. If a "completed" background result reads like a status update about *itself* rather than an
answer to what was asked, treat it as a likely misfire and resend/re-dispatch rather than trusting it.

## Hooks: Lifecycle and Tool Validation

Hooks enable conditional validation and lifecycle management of subagents. Hooks run at specific events during subagent execution.

### Subagent-Level Hooks (in frontmatter)

These hooks run WITHIN the subagent's execution context. Only valid in subagent's frontmatter.

#### PreToolUse Hook and PostToolUse Hook

**When:** PreToolUse runs BEFORE the subagent uses a tool; PostToolUse runs AFTER.

See `tool-scoping.md`'s "Hook-Based Validation" section for the full worked examples (a read-only SQL validation PreToolUse hook, a linter PostToolUse hook) and the exit-code contract (`0` allow, `2` block, other = error).

#### Stop Hook

**When:** Runs when subagent finishes execution
**Use case:** Cleanup resources, close connections

```yaml
hooks:
  Stop:
    - hooks: [{ type: command, command: "./scripts/cleanup.sh" }]
```

### Project-Level Hooks (in settings.json)

These hooks run IN THE MAIN SESSION in response to subagent lifecycle events. Configure in `.claude/settings.json` or `~/.claude/settings.json`.

#### SubagentStart Hook

**When:** When a subagent starts execution
**Use case:** Setup resources, start monitoring

```json
{
  "hooks": {
    "SubagentStart": [
      {
        "matcher": "db-agent",
        "hooks": [{ "type": "command", "command": "./setup-db-connection.sh" }]
      }
    ]
  }
}
```

#### SubagentStop Hook

**When:** When a subagent completes
**Use case:** Cleanup resources, log results

```json
{
  "hooks": {
    "SubagentStop": [
      {
        "matcher": "db-agent",
        "hooks": [{ "type": "command", "command": "./cleanup-db.sh" }]
      }
    ]
  }
}
```

### Hook Matcher Syntax

**Single tool:**
```yaml
matcher: "Bash"
matcher: "Edit"
```

**Multiple tools:**
```yaml
matcher: "Edit|Write"
matcher: "Bash|Grep|Glob"
```

**Multiple matchers in one hook:**
```yaml
- matcher: "Edit"
  hooks: [...]
- matcher: "Write"
  hooks: [...]
```

## Subagent Resumption and Context Management

Subagents retain full conversation history and can be resumed to continue previous work.

### How Resumption Works

Each subagent invocation creates a separate execution context with:
- Independent token limit (~100k tokens by default)
- Separate transcript file (stored in `~/.claude/projects/{project}/{sessionId}/subagents/`)
- Full conversation history within that session

**Key property:** When you resume a subagent, it picks up exactly where it left off with full context.

```
User: Use db-analyzer to analyze sales data
[Subagent execution 1]
[Returns initial analysis]

User: Continue that analysis and look at regional patterns
[Subagent resumed with full previous context]
[Continues from previous state]
```

### How to Resume Subagents

**Explicit resumption:**
```
User: Use db-analyzer to analyze sales data
[Subagent ID: agent-abc123 completes]

User: Continue that analysis
[Claude resumes agent-abc123]
```

**With specific agent ID:**
```
User: Continue that analysis (agent-abc123)
[Claude resumes specific agent]
```

**Finding agent IDs:**
- Claude returns agent ID when subagent completes
- Stored in transcript files: `~/.claude/projects/{project}/{sessionId}/subagents/agent-{agentId}.jsonl`
- View in transcript summary

### Transcript Persistence

**Independent storage:**
- Main conversation compaction doesn't affect subagent transcripts
- Subagent transcripts stored separately from main conversation
- Persist within their session

**Automatic cleanup:**
- Transcripts cleaned up based on `cleanupPeriodDays` setting (default: 30 days)
- Can manually delete transcript files if needed

**Auto-compaction:**
- Subagents support automatic compaction (~95% capacity)
- Override with `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE` environment variable
- Compaction events logged in transcript: `"type": "system", "subtype": "compact_boundary"`

## Built-In Subagents

Claude Code includes built-in subagents available by default. Understand when to use each vs creating custom subagents.

### Explore (Fast Read-Only Agent)

**Characteristics:**
- Model: Haiku (fast)
- Tools: Read, Grep, Glob (read-only)
- Purpose: Fast codebase exploration
- Throughness levels: quick, medium, very thorough

**When to use:**
- Need fast file discovery/search
- Don't need to make changes
- Want to keep exploration results separate from main context
- Searching large codebases

**When NOT to use:**
- Need to modify files
- Need real-time output visibility
- Task requires iterative refinement

### Plan (Research Agent)

**Characteristics:**
- Model: Inherits from main conversation
- Tools: Read-only (denied: Write, Edit)
- Purpose: Gather context during plan mode
- Used automatically in plan mode

**When to use:**
- Running in plan mode (design before implementation)
- Researching codebase without making changes
- Separating research from implementation

**When NOT to use:**
- Already have required context
- Need to make changes
- Task is implementation-focused

### General-Purpose (Full-Capability Agent)

**Characteristics:**
- Model: Inherits from main conversation
- Tools: All tools available
- Purpose: Complex multi-step tasks with exploration and action

**When to use:**
- Task requires both exploration and modification
- Complex reasoning needed
- Multi-step workflows

**When NOT to use:**
- Simple read-only analysis (use Explore)
- Need fast execution (Haiku models faster)
- Want to isolate research (use Plan)

### Custom vs Built-In

**Use built-in when:**
- Task matches their purpose exactly
- Don't need customization
- Default configuration works

**Create custom when:**
- Need specific tool restrictions
- Require custom system prompt
- Need special permission modes
- Want hook validation
- Need background-friendly setup

## Skills Field: Injecting Skill Context

The `skills` field loads skill content into the subagent's context at startup.

### Difference: skills field vs Agent tool

**`skills` field** (in frontmatter):
- Skill content injected into subagent's context
- Available for direct reference in prompt
- Increases subagent context token usage
- No separate invocation needed

**`Agent` tool** (in subagent):
- Launches a separate subagent
- Independent execution context
- Subagent can invoke other specialized agents
- Useful for complex multi-step workflows

### When to Use skills Field

**Use when:**
- Subagent needs specific reusable instructions
- Want instructions available without invoking
- Instructions should be in main prompt context

**Example:**
```yaml
---
name: code-fixer
description: Fix bugs in code
tools: Read, Write, Edit, Bash
skills: code-quality-standards, security-best-practices
---

You have access to code quality and security standards. Follow these
standards when fixing code.
```

**Result:**
- Skill content injected into subagent prompt
- Subagent can reference standards directly
- Standards available throughout execution

### Format

```yaml
skills: skill-name-1, skill-name-2, skill-name-3
```

**Important:**
- Subagents don't inherit skills from parent
- Must explicitly list all skills needed
- Full skill content is loaded (increases token usage)
- Spaces after commas are OK

### Example with Multiple Skills

```yaml
---
name: security-analyst
description: Analyze code for security vulnerabilities
tools: Read, Grep, Glob
permissionMode: plan
skills: security-checklist, owasp-top-10, secure-coding-standards
---

You are a security analyst with access to security standards and checklists.
Evaluate code against these standards...
```
