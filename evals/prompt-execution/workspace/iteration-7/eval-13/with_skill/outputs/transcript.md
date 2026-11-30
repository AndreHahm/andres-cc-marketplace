# Transcript: prompt-execution `forget` (plan-only dry run)

Skill followed: `plugins/promptlibrary-kit/skills/prompt-execution/SKILL.md`.
`<CLI>` = `uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py"`

---

## Invocation 1: `/prompt-execution forget review__missing-tests`

### Step 1 (Select)
- `$ARGUMENTS` = `forget review__missing-tests`. First word is exactly `forget`, so follow the "Forget" section and stop (no validate/show/run steps).

### Forget: argument check (before any command)
- Remaining argument: `review__missing-tests`: exactly one token.
- Checked against `^[a-z0-9]+(-[a-z0-9]+)*__[a-z0-9]+(-[a-z0-9]+)*$` in full: `review` + `__` + `missing-tests` matches; no leading/trailing whitespace or newline. Not `--all`, but one valid slug, so accepted.

### Forget: confirmation
AskUserQuestion:
```
AskUserQuestion({
  questions: [{
    question: "Forget the remembered approval of `review__missing-tests`?",
    header: "Forget",
    options: [
      { label: "Forget", description: "End the remembered approval; the prompt's next run shows the full preview again." },
      { label: "Cancel", description: "Keep the remembered approval; run nothing." }
    ]
  }]
})
```
Simulated answer: **Forget**.

### Forget: command (only after "Forget")
```
uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py" forget review__missing-tests
```
(Pre-approved by the skill's `allowed-tools` grant for `forget:*`, so no permission prompt.)

Simulated output:
```json
{"ok": true, "forgotten": [{"slug": "review__missing-tests", "version": 1}]}
```

### What the user sees
> Forgot the remembered approval of `review__missing-tests` (v1).
> The prompt itself keeps working; its next `/prompt-execution review__missing-tests` run shows the full preview and asks for approval again.

Decision: done; nothing else runs (no validate, show or prompt execution).

---

## Invocation 2: `/prompt-execution forget 'x; rm -rf'`

### Step 1 (Select)
- `$ARGUMENTS` = `forget 'x; rm -rf'`. First word is exactly `forget`, so follow the "Forget" section.

### Forget: argument check (before any command)
- Remaining argument: `'x; rm -rf'`. This is not `--all`, and it is not exactly one slug matching `^[a-z0-9]+(-[a-z0-9]+)*__[a-z0-9]+(-[a-z0-9]+)*$`: it contains quotes, `;`, spaces and `-rf`, has no `__`, and splits into several words.
- The skill says "refuse anything else before running a command", so the argument is refused. No `AskUserQuestion` is asked (there is nothing valid to confirm) and **no command runs**: no `forget`, no `validate`, and the shell metacharacters never reach a command line.

### What the user sees
> Refused: `forget` takes exactly one prompt slug (lowercase letters, digits and hyphens, with `__` between the group and the name, e.g. `review__missing-tests`) or `--all`. `'x; rm -rf'` is neither, so nothing was run and no remembered approval was changed.
> To forget one approval: `/prompt-execution forget <slug>`; to forget all: `/prompt-execution forget --all`.

Decision: stop. Nothing executed, nothing changed.

---

## Summary of commands run (simulated)
1. `<CLI> forget review__missing-tests`: once, only after the user chose "Forget".
2. Invocation 2: none.
