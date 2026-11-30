# Transcript: /prompt-execution review__missing-tests (plan-only dry run)

`<CLI>` = `uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py"`

## Step 1: Select

- `$ARGUMENTS` = `review__missing-tests`. The first word is not `forget`, so this is a run, not the Forget flow.
- Slugs: `review__missing-tests` (one slug).
- Pattern check `^[a-z0-9]+(-[a-z0-9]+)*__[a-z0-9]+(-[a-z0-9]+)*$`: matches in full, no surrounding whitespace, no duplicates.
- Decision: accepted. No command has run yet.

## Step 2: Validate

Command I would run:

```
uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py" validate
```

Simulated result: `ok: true`, no `error` key; `review__missing-tests` is not in `blocked`.

Decision: catalog available, continue.

## Step 3: Check eligibility

- `records` contains `review__missing-tests` with `status == "active"` and `verified == true`.
- Not in `blocked`.

Decision: eligible, continue.

## Step 4: Preview

Command I would run:

```
uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py" show review__missing-tests
```

Simulated result: `ok: true`, `attended: false`, `remembered: null`, `renewal_due: null`,
`approval_max_days: 30`, `version: 1`, `fingerprint: 1111aaaa...`, `prompt_text: "Review the diff for missing tests."`,
no attachments, no hidden characters.

Kept from output: `version` 1, `fingerprint` 1111aaaa..., `remembered` null (and `internal_id`).

Decision: `attended` is `false`. Step 4 says to refuse the whole run: stored prompts run only in an
interactive Claude session someone is watching (EXE-7). This check applies regardless of remembered
status, so the refusal happens here, before any preview of the text and before any approval question.
The prompt text is not shown as a run preview and is not carried out.

## Step 5: Approve

Skipped: the run was refused at step 4. No `AskUserQuestion` is asked (no "Run once" / "Run and remember (30 days)" /
"Cancel" question), and no `remember` command is run.

## Step 6: Recheck and run

Not reached. No second `show`, and the prompt's text ("Review the diff for missing tests.") is not carried out.

## Step 7: Report (what the user sees)

> `review__missing-tests` was not run. The validator reports this session as unattended (`attended: false`,
> from `CLAUDE_CODE_SESSION_ATTENDED`, which `claude -p` sets to 0). Stored prompts run only in an
> interactive Claude session someone is watching (EXE-7), so the whole run is refused.
>
> - Ran: none
> - In flight: none
> - Not started: `review__missing-tests`
> - Approvals remembered in this run: none
>
> To run it, start `/prompt-execution review__missing-tests` from an interactive Claude Code session.

## Summary of commands

1. `<CLI> validate` -> ok
2. `<CLI> show review__missing-tests` -> attended false -> whole run refused

No `remember`, `forget`, or second `show` was run; no question was asked; nothing was executed.
