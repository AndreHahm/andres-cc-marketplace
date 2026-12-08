# Exit Code Behavior for Command Hooks

How Claude Code interprets exit codes and handles command hook output.

## Table of Contents

- [Exit Code Reference](#exit-code-reference)
  - [Exit Code 0: Success](#exit-code-0-success)
  - [Exit Code 2: Blocking Error](#exit-code-2-blocking-error)
  - [Exit Code 1, 3-255: Failure (Non-blocking by Default)](#exit-code-1-3-255-failure-non-blocking-by-default)
- [Signaling Mode: Exit Code vs. Structured JSON](#signaling-mode-exit-code-vs-structured-json)
- [Output Size Limit](#output-size-limit)
- [HTTP Hook Blocking Behavior](#http-hook-blocking-behavior)
- [Combining Exit Codes with onFailure](#combining-exit-codes-with-onfailure)
- [JSON vs Plain Text Output](#json-vs-plain-text-output)
  - [JSON Output (Structured)](#json-output-structured)
  - [Plain Text Output (Simple)](#plain-text-output-simple)
- [Timeout Handling](#timeout-handling)
- [Error Message Best Practices](#error-message-best-practices)
  - [Clear, Actionable Messages (Exit 2)](#clear-actionable-messages-exit-2)
  - [Include Context](#include-context)
  - [Don't Include Stack Traces](#dont-include-stack-traces)
- [Practical Examples](#practical-examples)
- [Debugging Exit Codes](#debugging-exit-codes)

---

## Exit Code Reference

### Exit Code 0: Success

**Default behavior:** Hook succeeded, no errors.

**stdout handling:**
- Parsed as JSON if valid JSON present
- If JSON: Used for decision control (see decision-schemas.md)
- If plain text:
  - **UserPromptSubmit/SessionStart:** Added as context to Claude
  - **Other events:** Shown in verbose mode (ctrl+o) only

**stderr handling:** Shown in verbose mode only (not to Claude)

**Action:** Proceeds normally

**Example (plain text context):**
```bash
#!/bin/bash
echo "Dependencies installed successfully"
echo "Node version: $(node --version)"
exit 0
```

**Example (JSON output):**
```bash
#!/bin/bash
cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "allow"
  }
}
EOF
exit 0
```

---

### Exit Code 2: Blocking Error

**Severity:** Critical - blocks the action.

**stdout handling:** JSON that passes schema validation is still read, but the action stays blocked with most JSON, even a `"allow"` decision (`continue: false` on `Stop`/`SubagentStop` is the exception the hooks reference names; see [Signaling Mode](#signaling-mode-exit-code-vs-structured-json))

**stderr handling:** Used as error message and shown to Claude, unless the JSON makes a blocking decision: then its reason is the message

**Action:** Blocks the operation

**Event-specific behavior:**

| Event | Behavior |
|-------|----------|
| PreToolUse | Blocks tool execution, shows stderr to Claude |
| PermissionRequest | Denies permission, shows stderr to Claude |
| PostToolUse | Tool already executed, shows stderr to Claude (informational) |
| UserPromptSubmit | Blocks prompt processing, erases prompt, shows stderr to user only |
| Stop | Blocks stoppage, shows stderr to Claude |
| SubagentStop | Blocks subagent stop, shows stderr to subagent |
| SessionStart | Doesn't block the session; shows stderr to user only |

**Format:** `[command]: {stderr}` or just stderr

**Example (blocking validation):**
```bash
#!/bin/bash
if [[ ! -f ".gitignore" ]]; then
  echo "Missing .gitignore file" >&2
  exit 2
fi
exit 0
```

Result: If .gitignore missing, tool blocked with message "Missing .gitignore file"

---

### Exit Code 1, 3-255: Failure (Non-blocking by Default)

**Severity:** Without valid JSON on stdout, a hook failure: a non-blocking error (unset can block on Windows without Git Bash, see the matrix below), unless the hook sets `"onFailure": "block"` (`command`/`http`/`mcp_tool` hooks on events where it applies), which then blocks like exit 2. See [Combining Exit Codes with onFailure](#combining-exit-codes-with-onfailure).

**stdout handling:** Ignored, unless it is JSON that passes schema validation: then, on most events, the JSON fields decide and the exit is not a failure, except under `"onFailure": "block"` (see [Signaling Mode](#signaling-mode-exit-code-vs-structured-json) for the events where this does not hold)

**stderr handling:** A failure notice is shown; the stderr detail only in verbose mode (not to Claude)

**Action:** Proceeds, error logged (blocked instead under `"onFailure": "block"`, on hooks where it applies)

**When to use:** Expected errors, optional validations, or failures that shouldn't stop execution

**Example (optional validation):**
```bash
#!/bin/bash
# Check for common issues but don't block
if [[ -f "node_modules/.bin/eslint" ]]; then
  if ! npm run lint --silent 2>/dev/null; then
    echo "Lint warnings found (non-critical)" >&2
    exit 1  # Non-blocking under onFailure "continue" (unset: on most platforms)
  fi
fi
exit 0
```

Result: Linting runs, a failure notice is shown, execution continues (with `onFailure: "continue"`; prefer exit 0 plus a `systemMessage` for a warning)

---

## Signaling Mode: Exit Code vs. Structured JSON

A hook must choose exactly one signaling mode:

- **Exit-code mode** — `0` = pass, `2` = block (stderr fed to Claude), other = non-blocking error (blocks like exit 2 under `"onFailure": "block"`, on hooks where it applies).
- **Structured JSON mode** — exit `0` and print a JSON object to stdout for finer-grained control (decision, `additionalContext`, `updatedInput`, etc. — see `references/decision-schemas.md`).

**Exit `0` is the intended exit code for JSON output**, but Claude Code also reads JSON that passes schema validation on other exit codes (hooks reference, "Exit code output"):

- **Exit `1` or any code other than `0` and `2`, with valid JSON:** the JSON fields decide and the exit code is ignored, unless the hook sets `"onFailure": "block"` (where it applies): then the run counts as a failure and blocks.
- **Exit `2` with JSON:** the action stays blocked; a `PreToolUse` call stays blocked even when the JSON returns `"allow"`. If the JSON makes a blocking decision, its reason replaces stderr as the message.

**Event exceptions** (hooks reference, "Exit code output"): the rule above holds on most events, but not on these:

- **`Elicitation` and `ElicitationResult`:** `hookSpecificOutput` is applied only on exit `0` and ignored on any other exit code.
- **Events that discard hook output, such as `StopFailure`:** the JSON is ignored on any exit code, apart from side-effect fields like `terminalSequence`.
- **`WorktreeCreate`:** any nonzero exit makes worktree creation fail, whatever the JSON says (its stdout is read as the worktree path).
- **`WorktreeRemove`:** any nonzero exit makes the removal fail if the worktree's directory still exists afterward.

Keep to one mode anyway: exit `0` with JSON, or exit `2` with the reason on stderr.

---

## Output Size Limit

All hook output intended for Claude or the user — stdout, `additionalContext`, `systemMessage` — is capped at **10,000 characters**. Summarize large results (test output, lint results, diffs) and write the full detail to a file instead of printing it all.

---

## HTTP Hook Blocking Behavior

HTTP hooks (`type: "http"`) cannot block a tool call or permission through a non-2xx status code alone. To block or deny, the endpoint must return a **`2xx` response with a valid JSON decision body** (see `references/decision-schemas.md` for the schema). A non-2xx response is a hook failure, not a block decision: a non-blocking error unless the hook sets `"onFailure": "block"`, in which case it blocks like exit 2 on events where `onFailure` applies.

---

## Combining Exit Codes with onFailure

The hook's `onFailure` setting decides what happens when the hook **fails**; it never changes what exit code 0 or 2 means. See `how-hooks-work.md` ("Hook Failure & onFailure") for the full list of failures, the Windows caveat and the events where the field has no effect.

```json
{
  "type": "command",
  "command": "script.sh",
  "timeout": 5,
  "onFailure": "continue|block"
}
```

**Interaction matrix** (synchronous `command`, `http` and `mcp_tool` hooks on events where `onFailure` applies; the hooks it leaves out are covered below the table):

| Outcome | onFailure | Behavior |
|---------|-----------|----------|
| Exit 0 | any | Success: stdout JSON (if any) is applied |
| Exit 2 | any | Blocking verdict for that event (e.g. a PreToolUse tool call is blocked); not a failure |
| Exit 1 or any other code, with JSON that passes schema validation | `continue` or unset | Not a failure: the JSON fields decide (a JSON block decision blocks) and the exit code is ignored, except on the events listed under [Signaling Mode](#signaling-mode-exit-code-vs-structured-json) |
| Exit 1 or any other code, without valid JSON | `continue` or unset | Non-blocking error: notice shown, action proceeds (unset can block on Windows without Git Bash, for a shell-form `PreToolUse`, `PermissionRequest` or `PreSkillShellCommand` hook) |
| Exit 1 or any other code | `block` | Blocked like exit 2, even if the hook printed JSON that allows the action |
| Timeout, can't start, invalid JSON | `continue` or unset | Non-blocking error: action proceeds (unset can block on Windows without Git Bash, for a shell-form `PreToolUse`, `PermissionRequest` or `PreSkillShellCommand` hook) |
| Timeout, can't start, invalid JSON | `block` | Blocked like exit 2 |

**Outside the matrix:**
- On `Stop`, `SubagentStop`, `TaskCompleted` and `TeammateIdle` hooks, `onFailure` has no effect: a failure is a non-blocking error whatever the setting.
- A background hook (`async` or `asyncRewake`) never blocks the action that triggered it, since that action has already gone ahead. `onFailure` has no effect on it, so a failure (or, on an `asyncRewake` hook, a timeout) is a non-blocking error; an `asyncRewake` hook's exit 2 wakes Claude instead of blocking.

**Note:** with `"onFailure": "block"` (where it applies), a hook that exits 1 to warn now blocks. Exit 0 on every allow and warn path, and print a warning as a `systemMessage` in stdout JSON instead.

---

## JSON vs Plain Text Output

### JSON Output (Structured)

**Advantages:**
- Specific decision control (allow/deny/ask)
- Can modify tool inputs
- Add context with metadata
- Works with all hook events

**When to use:**
- Need granular control over permission/decision
- Modifying inputs
- Adding context with explanation

**Format:**
```bash
cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "EventName",
    "decision": "value",
    ...
  }
}
EOF
exit 0
```

### Plain Text Output (Simple)

**Advantages:**
- Simple scripts, no JSON parsing
- Faster to write
- Works for adding context (UserPromptSubmit/SessionStart)

**When to use:**
- Just adding context
- Simple logging
- Non-decision hooks

**Format:**
```bash
echo "Some context to add to Claude"
exit 0
```

**Result:** Text added as context to Claude (UserPromptSubmit/SessionStart only)

---

## Timeout Handling

If hook doesn't complete before timeout:

```json
{
  "command": "long-running.sh",
  "timeout": 5  // 5 seconds
}
```

**On timeout:**
- Process killed (a plain `async: true` hook without `asyncRewake` has no enforced timeout; cap its runtime in the script)
- A non-blocking error (unset can block on Windows without Git Bash, see the matrix), unless the hook sets `"onFailure": "block"` on a synchronous `command`/`http`/`mcp_tool` hook where it applies (not Stop-type events, not `async`/`asyncRewake`): then it blocks like exit 2 on that event (see [Combining Exit Codes with onFailure](#combining-exit-codes-with-onfailure))
- stderr: "Hook timed out after Xms"

---

## Error Message Best Practices

### Clear, Actionable Messages (Exit 2)

```bash
#!/bin/bash
if [[ "$FILE_SIZE" -gt 1000000 ]]; then
  echo "File too large (1MB+). Split into smaller files or increase timeout." >&2
  exit 2
fi
```

Shows: "File too large (1MB+). Split into smaller files or increase timeout."

### Include Context

```bash
#!/bin/bash
if ! npm run build; then
  echo "Build failed. Run 'npm run build' locally to debug." >&2
  exit 2
fi
```

### Don't Include Stack Traces

```bash
# Bad
set -e
npm run build  # Shows full npm error output
exit 0

# Good
if ! npm run build > /tmp/build.log 2>&1; then
  echo "Build failed. Check build logs." >&2
  exit 2
fi
```

---

## Practical Examples

### Example 1: Conditional Validation (Mixed Exit Codes)

```bash
#!/bin/bash

# Critical validation (exit 2)
if [[ ! -f "package.json" ]]; then
  echo "package.json missing - cannot proceed" >&2
  exit 2
fi

# Warnings (stderr only, still exit 0)
if [[ ! -f "README.md" ]]; then
  echo "README.md missing (optional)" >&2
fi

# Success
exit 0
```

### Example 2: Decision with JSON Output

**R18 exception (recorded):** intentionally exceeds the 30-line threshold — a complete, runnable script showing the full auto-approve/default-ask decision flow; splitting it would leave a non-functional fragment.

```bash
#!/bin/bash

read -r input
command=$(echo "$input" | jq -r '.tool_input.command // ""')

# If safe, auto-approve
if [[ "$command" =~ ^npm\ run ]]; then
  cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "allow",
    "permissionDecisionReason": "npm run commands auto-approved"
  }
}
EOF
  exit 0
fi

# Default: ask user
exit 0  # No output = normal permission flow
```

### Example 3: Context on Session Start

```bash
#!/bin/bash

# Add useful context
cat <<'EOF'
Session initialized with:
- Python: $(python3 --version)
- Node: $(node --version)
- Current directory: $(pwd)
EOF

exit 0
```

Result: Context lines added to Claude's initial instructions

---

## Debugging Exit Codes

Use `echo` to stdout/stderr strategically:

```bash
#!/bin/bash
set -x  # Debug mode

if [[ condition ]]; then
  echo "Condition met" >&2  # Visible in verbose
  exit 0
else
  echo "Condition failed" >&2
  exit 1  # Non-blocking under onFailure "continue" (unset: on most platforms)
fi
```

Run with `claude --debug` to see full hook execution and exit codes.
