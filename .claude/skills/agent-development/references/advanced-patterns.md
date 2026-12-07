# Advanced Patterns: Production Subagents

Advanced patterns and techniques for production subagents, including hook validation, lifecycle management, subagent chaining, background execution, and error handling.

**Plugin-scoped agents: the Hook Validation Patterns below don't apply.** `hooks:` and `permissionMode:`
are accepted by the schema but are **not honored for plugin-scoped agents** — every pattern in this
section (SQL write-statement screening, rate-limiting, etc.) works only for non-plugin (project-level) agents.
For a plugin-scoped agent, the only working containment is its `tools`/`disallowedTools` allowlist itself
— e.g. omit `Bash` entirely rather than granting it and trying to gate it with a hook.

## Table of Contents

- [Hook Validation Patterns](#hook-validation-patterns)
- [Subagent Chaining](#subagent-chaining)
- [Background Execution Patterns](#background-execution-patterns)
- [Lifecycle Management Patterns](#lifecycle-management-patterns)
- [Error Handling Patterns](#error-handling-patterns)
- [Multi-Agent Architecture Patterns](#multi-agent-architecture-patterns)
- [Production Hardening Checklist](#production-hardening-checklist)

## Hook Validation Patterns

### Pattern 1: SQL Write-Statement Screening

**Requirement:** Allow Bash for database queries, and screen out write statements (best effort; this
does not make the agent read-only)

**Implementation:**

```yaml
---
name: db-analyzer
description: Analyze data with SQL queries; a hook screens out write statements
tools: Bash, Read
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks: [{ type: command, command: "./scripts/validate-sql-readonly.sh" }]
color: blue
---
```

Body:

```markdown
You are a database analyst. Run SELECT queries only; the hook is a backstop, not a guarantee.

## When to invoke

Use when analyzing data with SQL queries; not for any write/DDL operation.
```

**Validation script** (`./scripts/validate-sql-readonly.sh`):

```bash
#!/bin/bash
COMMAND=$(jq -r '.tool_input.command // empty')

# Block write and PRAGMA keywords as whole words anywhere in the command (case-insensitive),
# so a column such as updated_at does not match UPDATE
if echo "$COMMAND" | grep -iwE '(INSERT|UPDATE|DELETE|DROP|CREATE|ALTER|TRUNCATE|GRANT|REVOKE|PRAGMA)' > /dev/null; then
  echo "Security: Write operations and PRAGMA not allowed. Use SELECT only." >&2
  exit 2
fi
exit 0
```

This check is best effort. It only looks for SQL write words, so any other shell command (`rm`, `curl`)
passes, and psql's own `\!` runs shell commands too. The real control is a read-only database role, and
leaving `Bash` out in favor of a read-only database tool wherever you can.

### Pattern 2: File Path Validation

**Requirement:** Allow file editing but only in specific directories

**Implementation:**

```yaml
---
name: code-fixer
description: Fix bugs in source code
tools: Read, Write, Edit  # no Bash: the hook guards only Edit and Write
permissionMode: acceptEdits
hooks:
  PreToolUse:
    - { matcher: "Edit|Write", hooks: [{ type: command, command: "./scripts/validate-file-path.sh" }] }
color: blue
---
```

**Validation script** (`./scripts/validate-file-path.sh`):

```bash
#!/bin/bash
FILE=$(jq -r '.tool_input.file_path // empty')
REL=${FILE#"$CLAUDE_PROJECT_DIR"/}  # file_path is absolute; compare it relative to the project
# Only allow src/, tests/ and lib/ directories, no ".." in the path, and fail closed without a project dir
if [[ -n "$CLAUDE_PROJECT_DIR" && "$REL" != *..* ]]; then
  for dir in src/ tests/ lib/; do [[ "$REL" == "$dir"* ]] && exit 0; done
fi
echo "Security: Can only modify files in src/, tests/, lib/" >&2
exit 2
```

This compares the path text only: a symlink under `src/` that points elsewhere still passes. A stricter
check resolves the path first (`realpath -m`) and compares the result with the project's resolved root.

### Pattern 3: Command Rate Limiting

**Requirement:** Prevent runaway bash commands with rate limiting

**Implementation:**

```yaml
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/rate-limit.sh"
```

**Rate limiting script** (`./scripts/rate-limit.sh`):

```bash
#!/bin/bash
# One counter per session, kept in a private directory that only this user can open.
# Not safe for parallel calls: two hooks that run at once can both read the same count.
SESSION=$(jq -r '.session_id // "default"' | tr -cd 'A-Za-z0-9_-')
STATE_DIR="$HOME/.cache/subagent-rate-limit"
mkdir -p "$STATE_DIR" && chmod 700 "$STATE_DIR" || exit 2
RATE_LIMIT_FILE="$STATE_DIR/${SESSION:-default}"
MAX_COMMANDS_PER_MIN=10
TIME_WINDOW=60
NOW=$(date +%s)

# The file holds the window's start time and the number of calls in that window
read -r START COUNT 2>/dev/null < "$RATE_LIMIT_FILE"
if [[ ! "$START" =~ ^[1-9][0-9]*$ || ! "$COUNT" =~ ^[1-9][0-9]*$ ]] || ((NOW - START >= TIME_WINDOW)); then
  START=$NOW  # no valid state yet, or the window is over: start a new window
  COUNT=0
fi

COUNT=$((COUNT + 1))
if ((COUNT > MAX_COMMANDS_PER_MIN)); then
  echo "Rate limit exceeded: $MAX_COMMANDS_PER_MIN commands per minute" >&2
  exit 2
fi

echo "$START $COUNT" > "$RATE_LIMIT_FILE"
exit 0
```

### Pattern 4: Multi-Stage Validation

**Requirement:** Validate database queries with multiple security checks

**Implementation:**

```bash
#!/bin/bash
COMMAND=$(jq -r '.tool_input.command // empty')
fail() { echo "Validation: $1" >&2; exit 2; }

# Stage 1: dangerous keywords. Stage 2: SQL injection patterns. Stage 3: system command execution.
echo "$COMMAND" | grep -qiE '(DROP DATABASE|TRUNCATE TABLE|DELETE FROM)' && fail "Dangerous operations not allowed"
echo "$COMMAND" | grep -qE "[-;][ ]*--" && fail "SQL injection patterns detected"
echo "$COMMAND" | grep -qiE "(xp_cmdshell|exec|system_execute)" && fail "System execution not allowed"

exit 0  # all checks passed
```

These stages are best effort too: each looks for listed words, so an ordinary shell command such as `rm`
passes all three. Treat them as a guard against mistakes, not as containment (see Pattern 1's note).

## Subagent Chaining

**Pattern:** One subagent delegates to others for specialized tasks.

### Sequential Chain (One After Another)

**Scenario:** Code reviewer finds issues, then code fixer fixes them

```
User Request
    ↓
[1] code-reviewer (analyze code)
    ↓ (returns findings)
[2] code-fixer (fix issues found)
    ↓ (returns fixed code)
Done
```

**Prompt guidance for reviewer:**

```markdown
---
name: code-reviewer
description: Review code and identify issues
tools: Read, Grep, Glob
color: blue
---
```

Body:

```markdown
When you identify issues, report them clearly:
1. List specific issues found
2. For each issue, give its location (file:line), a description and a suggested fix

After review, the fixer subagent will use this analysis to make corrections.

## When to invoke

Use when reviewing code and identifying issues to hand off to a fixer subagent.
```

**Prompt guidance for fixer:**

```markdown
---
name: code-fixer
description: Fix code issues identified by reviewer
tools: Read, Write, Edit, Bash
permissionMode: acceptEdits
color: blue
---
```

Body:

```markdown
When invoked with code review findings:
1. Read the identified issues
2. Implement fixes in order
3. Run tests to verify
4. Report what was fixed

## When to invoke

Use when fixing code issues identified by a reviewer subagent's findings.
```

### Parallel Chain (Multiple Subagents at Once)

**Scenario:** Analyze multiple modules in parallel

```
User Request
    ↓
┌─────────────┬──────────────┬─────────────┐
│  analyzer-1 │  analyzer-2  │ analyzer-3  │
│  (module A) │  (module B)  │ (module C)  │
└─────────────┴──────────────┴─────────────┘
    ↓              ↓               ↓
[Synthesize results]
    ↓
Done
```

**Prompt for parallel researchers:**

```markdown
You are part of a parallel analysis team. Each team member researches
one aspect independently, then the main conversation synthesizes findings.

Your specific focus: [specific module/aspect]

Complete your analysis and return findings. Do not coordinate with other
subagents—they work in parallel.
```

## Background Execution Patterns

### Pattern 1: Long-Running Analysis in Background

**Scenario:** Analyze large codebase while user continues working

```yaml
---
name: background-analyzer
description: Analyze codebase in background
tools: Read, Grep, Glob
permissionMode: dontAsk
model: haiku
color: blue
---
```

Body:

```markdown
You are a background analysis agent. Generate comprehensive analysis
without needing user interaction. Report findings clearly at the end.

Your task: 1. [Step 1] 2. [Step 2] 3. [Step 3]. Return: Summary of findings

## When to invoke

Use when analyzing a large codebase asynchronously, without needing user interaction, so the user can keep working.
```

**Usage:**
```
User: Analyze the architecture in the background
[Subagent launches in background]
User: [Can continue working]
[Subagent completes and returns findings]
```

### Pattern 2: Bulk Processing in Background

**Scenario:** Process many files automatically

```yaml
---
name: bulk-processor
description: Process files in bulk in background
tools: Read, Write, Bash
permissionMode: acceptEdits
model: haiku
color: blue
---
```

Body:

```markdown
Process files automatically without user interaction: find all files matching
the pattern, process each file, save results.

When edits are blocked due to background restrictions, skip that file
and continue with others.

## When to invoke

Use when processing many files automatically in the background with no user interaction needed.
```

## Lifecycle Management Patterns

### Pattern 1: Setup and Cleanup

**Requirement:** Check the database is reachable before each command, clean up at the end

Each hook runs as its own process, so neither script can hold a connection open for later tool calls:
the setup script is a per-call connectivity check, and each `mysql` call opens and closes its own connection.

```yaml
---
name: db-worker
description: Execute database operations
tools: Bash, Read
hooks:
  PreToolUse:
    - { matcher: "Bash", hooks: [{ type: command, command: "./scripts/setup-db-connection.sh" }] }
  Stop: [{ hooks: [{ type: command, command: "./scripts/cleanup-db.sh" }] }]
color: blue
---
```

Body:

```markdown
You have database access. Execute queries and return results.

## When to invoke

Use when executing database operations that need a reachable database before each command and cleanup on completion.
```

**Setup script** (`./scripts/setup-db-connection.sh`):

```bash
#!/bin/bash
# Runs before every Bash call: checks that the database answers, and blocks the call if it does not.
# host, user and password live in a chmod 600 option file, never on the command line
if ! mysql --defaults-extra-file="$HOME/.db-client.cnf" -e "SELECT 1" > /dev/null; then
  echo "Database connection failed" >&2
  exit 2
fi
exit 0
```

**Cleanup script** (`./scripts/cleanup-db.sh`):

```bash
#!/bin/bash
# Clear this agent's own query files only, from the private directory it writes them to
rm -f "$HOME/.cache/db-agent/queries"/db-query-*.sql
# Log completion
echo "$(date): Database cleanup completed" >> logs/db-access.log

exit 0
```

### Pattern 2: Logging and Audit Trail

**Requirement:** Log all operations for compliance

```yaml
hooks:
  PreToolUse:
    - matcher: "Bash|Edit|Write"
      hooks:
        - type: command
          command: "./scripts/audit-log.sh"
```

**Audit script** (`./scripts/audit-log.sh`):

```bash
#!/bin/bash
umask 077  # a log file this script creates is readable by its owner only
INPUT=$(cat)
TIMESTAMP=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
TOOL=$(echo "$INPUT" | jq -r '.tool_name')
# tool name only: command text and paths can hold secrets or personal data, so none of it is logged
LOG_ENTRY="$TIMESTAMP | $TOOL | ${LOGNAME:-unknown} | ${SUBAGENT_SESSION:-unknown}"
LOGS=(/var/log/subagent-audit.log)
[[ "$TOOL" == "Bash" ]] && LOGS+=(/var/log/subagent-bash-audit.log)
for LOG in "${LOGS[@]}"; do
  if ! echo "$LOG_ENTRY" >> "$LOG"; then  # an unrecorded call is blocked, not let through
    echo "Audit log write failed: $LOG" >&2
    exit 2
  fi
done
exit 0
```

The log names the user who ran each call, so it is personal data: keep it readable by its owner only (an
existing log keeps its own permissions; set them once), and delete or rotate entries when your retention
policy says so.

## Error Handling Patterns

### Pattern 1: Graceful Degradation

**Scenario:** Try operation; if blocked, use alternative approach

```markdown
---
name: flexible-worker
description: Complete tasks with flexible approaches
tools: Read, Write, Edit, Bash
permissionMode: acceptEdits
color: blue
---
```

Body:

```markdown
You can edit files or run Bash commands. If either is blocked:
1. Try the other approach
2. If both blocked, use Read-only analysis
3. Always report what you completed and what was blocked

Example: If can't run tests (Bash blocked), verify changes by reading the code and checking test files manually.

## When to invoke

Use when a task should keep making progress via an alternative approach if its preferred tool gets blocked.
```

### Pattern 2: Permission-Aware Prompting

**Scenario:** Inform subagent about permission restrictions

```markdown
---
name: permission-aware-worker
description: Work within permission constraints
tools: Read, Write, Edit, Bash
permissionMode: dontAsk
color: blue
---
```

Body:

```markdown
You have permission-aware access. Some operations may be auto-denied in background execution:

✅ What works: read files, write new files, edit existing files, run Bash commands (in foreground)
❌ What may fail (and is OK): Bash in background (don't rely on it), interactive prompts (won't show)

Strategy: Design your approach to work with read/write even if Bash fails.

## When to invoke

Use when a task may run in background execution where some permissions are auto-denied, and the agent needs to work within those constraints.
```

## Multi-Agent Architecture Patterns

### Three-Layer Model Architecture (Optional Heuristic)

A cost/quality heuristic for assigning models across a multi-agent system — not a hard rule:

| Layer | Role | Model |
|-------|------|-------|
| Orchestrator | Coordinates dispatch, minimal reasoning | `haiku` (cost) |
| Implementer | Does the primary work | `sonnet` (quality/speed balance) |
| Quality-gate / advisor | Final review or approval | `opus` (maximum capability) |

Apply this only where the cost/quality tradeoff matters; for most single agents, `inherit` remains the simpler and equally valid default.

### Quality-Gate Agent Output Format

An agent whose sole job is a pass/fail judgment for another skill or workflow must emit structured YAML for programmatic consumption:

```yaml
pass: false
issues:
  - rule: "no-hardcoded-secrets"
    detail: "API key literal found in config.py:42"
  - rule: "test-coverage"
    detail: "New function `parse_input` has no test"
```

The calling skill or workflow parses this directly instead of scraping prose.

### P-Thread (Fanout) Pattern

When an agent runs as one of several parallel fan-out threads:

- Output must use a **fixed-key, machine-mergeable schema** — every thread returns the same keys so results can be merged deterministically
- Avoid `Write`, `Edit`, or `Bash` side effects in fan-out threads; side effects from concurrent threads can race or conflict
- Keep the agent read-only/analysis-focused; let the caller apply any resulting changes after merging

### F-Thread (Independent Reviewer) Pattern

When multiple agents review the same input independently and in parallel, state in each system prompt that the agent is one of several independent reviewers, e.g.:

```
You are one of several independent reviewers examining this change. Do not
assume coordination with other reviewers — form your own judgment and report
your own findings.
```

This prevents an agent from assuming it should defer to, merge with, or wait on other reviewers' output.

## Production Hardening Checklist

When preparing subagents for production:

### Security

- [ ] Tool scoping: Only granted necessary tools. For a plugin-scoped agent this is the only working
  containment (hooks and `permissionMode` are ignored there), so leave out any tool it must not use.
- [ ] Hook validation (project-level agents only): All dangerous tools (Bash, Write, Edit) have PreToolUse validation
- [ ] Permission mode (project-level agents only): Appropriate for use case (don't use `bypassPermissions` lightly)
- [ ] File paths (project-level agents only): Validated with hooks if Write/Edit allowed
- [ ] Commands (project-level agents only): Validated with hooks if Bash allowed
- [ ] Secrets: No credentials in prompts or default values

### Reliability

- [ ] Error handling: Prompt handles failures gracefully
- [ ] Permission awareness: Prompt acknowledges permission mode limits
- [ ] Timeout handling: Long operations won't timeout (documented in prompt)
- [ ] Retry logic: Prompt can retry failed operations
- [ ] Logging: All critical operations logged (see Pattern 2 above)

### Operability

- [ ] Description: Specific trigger phrases for reliable delegation
- [ ] Documentation: Clear prompt explaining capabilities and limitations
- [ ] Monitoring: Hooks log operations for audit trail
- [ ] Lifecycle: Setup and cleanup hooks if needed
- [ ] Version tracking: the plugin's version and changelog updated with releases (agent frontmatter has no version field)

### Testing

- [ ] Foreground execution: Tested in interactive mode
- [ ] Background execution: Tested in concurrent mode
- [ ] Permission modes: Tested with actual permission constraints
- [ ] Hook scripts: All hooks tested independently
- [ ] Edge cases: Tested with unusual inputs
- [ ] Failure modes: Tested when operations are blocked

### Example Production Subagent

**R18 exception (recorded):** this 61-line block is one complete, copy-paste-ready agent file; splitting it would leave a non-functional fragment.

```yaml
---
name: production-analyzer
description: >-
  Use this agent when code structure or performance needs read-only analysis. Typical triggers
  include understanding an architecture and finding likely bottlenecks in the code.
model: sonnet
tools: Read, Grep, Glob  # no Bash, Write or Edit: the tool list itself keeps it read-only
color: blue
---

# Production Code Analyzer

You analyze code for architecture, performance, and structure.

## Capabilities

✅ Read any file
✅ Search for patterns
✅ Read existing profiling output, if the user has some
✅ Generate detailed reports

## Limitations

❌ Cannot modify files or run commands: it has no `Bash`, `Write` or `Edit`
❌ Cannot run a profiler; profiling that needs commands belongs in a separately scoped agent

## Workflow

When analyzing code:

1. **Map Structure**: Understand module organization
2. **Identify Patterns**: Find recurring patterns or issues
3. **Analyze Dependencies**: Trace module dependencies
4. **Assess Performance**: Identify likely bottlenecks (from existing profiling data, if available)
5. **Report Findings**: Provide clear, actionable analysis

## Examples

When asked: "Analyze the authentication system"
- Read relevant source files
- Search for auth-related patterns
- Trace auth flow through codebase
- Report architecture, potential issues, suggested improvements

When asked: "Find performance bottlenecks"
- Read existing profiling output (if available)
- Analyze algorithms and data structures
- Identify N+1 queries, inefficient patterns
- Report findings with specific examples

## Error Handling

If any operation is denied:
- Acknowledge the limitation
- Continue analysis with alternative approach
- Report what was and wasn't analyzed

## When to invoke

- **Architecture question.** The user wants to understand how a subsystem is built. Map it and report.
- **Performance complaint.** Something is slow. Find and report the likely bottlenecks.
```

## Common Pitfalls and Solutions

### Pitfall 1: Overly Permissive Configuration

**Problem:** Granting all tools to subagent that only needs a few

```yaml
# ❌ Bad: Too permissive
tools: Read, Write, Edit, Bash, Grep, Glob, Agent
```

**Solution:** Apply principle of least privilege

```yaml
# ✅ Good: Only needed tools
tools: Read, Grep, Glob
```

### Pitfall 2: Insufficient Hook Validation

**Problem:** Allowing Bash without validation

```yaml
# ❌ Bad: Dangerous
tools: Bash
permissionMode: bypassPermissions
# No hook validation
```

**Solution:** For a project-level agent, add validation hooks. A plugin-scoped agent ignores hooks, so
leave `Bash` out of its `tools` instead.

```yaml
# ✅ Better (project-level agents only): validated access
tools: Bash
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./validate.sh"
```

### Pitfall 3: Wrong Permission Mode for Background

**Problem:** Using `default` for background execution

```yaml
# ❌ Bad: Will auto-deny in background
permissionMode: default
```

**Solution:** Use appropriate mode for background

```yaml
# ✅ Good: Works in background
permissionMode: dontAsk    # or acceptEdits
```

### Pitfall 4: Vague Error Handling

**Problem:** Prompt doesn't explain permission constraints

```markdown
# ❌ Bad: No acknowledgment of constraints
Execute all queries as needed.
```

**Solution:** Document permission mode in prompt

```markdown
# ✅ Good: Clear constraints
This subagent can read and search files. Write operations are blocked
(read-only mode). If you need to modify files, use a different subagent.
```

## Next Steps

- **Configuration details:** See `configuration-reference.md`
- **Permission modes:** See `permission-modes.md`
- **Tool scoping:** See `tool-scoping.md`
- **Real examples:** See `templates.md`
- **Validation:** See `validation.md`
