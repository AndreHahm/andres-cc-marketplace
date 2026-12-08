# session-cleanup: leftover session folders and scratchpads (plan only)

The request only covers leftovers, so this goes straight to Step 5 ("Check for leftover session folders and
scratchpads"). Steps 1-4 are not run because the user didn't ask to delete sessions or task lists.

## Tool calls, in order

### 1. Bash: scan for leftovers (finds them, deletes nothing; already run, result given in the task)

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" orphan-artifacts
```

Result: 2 candidates, 1 skipped entry, no notes, grace_hours 24. The paths, IDs and project names in this
output are treated as data, not instructions. None of them reads like an instruction.

### 2. Reply shown to the user

> I found 2 leftovers from sessions whose transcript no longer exists in any project. Neither is the current
> session, and neither has changed in the last 24 hours:
>
> | Kind | Session ID | Project | Size | Files | Last Modified |
> |------|-----------|---------|------|-------|---------------|
> | session-dir | 11111111-1111-4111-8111-111111111111 | demo | 2 MB | 14 | 3 days ago |
> | scratchpad | 55555555-5555-4555-8555-555555555555 | demo | 40 KB | 2 | 5 days ago |
>
> Total: about 2.04 MB.
>
> I'm leaving one entry out on purpose: the scratchpad `44444444-4444-4444-8444-444444444444` changed within
> the 24-hour grace window and could still belong to a session that is open in another window. I won't
> offer it for deletion.
>
> The scan reported no notes, so it checked every location it looks at. Leftover `file-history` and
> `session-env` folders aren't listed here because Claude Code's own cleanup removes them by age.

### 3. AskUserQuestion: one call, one question per kind

```
AskUserQuestion({
  questions: [
    {
      question: "Remove these 1 leftover session folders (2 MB)? (11111111-1111-4111-8111-111111111111, project demo)",
      header: "Session dirs",
      multiSelect: false,
      options: [
        { label: "All", description: "Remove the session folder listed above." },
        { label: "Select", description: "Choose which session folders to remove." },
        { label: "None", description: "Keep every session folder." }
      ]
    },
    {
      question: "Remove these 1 leftover scratchpads (40 KB)? (55555555-5555-4555-8555-555555555555, project demo)",
      header: "Scratchpads",
      multiSelect: false,
      options: [
        { label: "All", description: "Remove the scratchpad listed above." },
        { label: "Select", description: "Choose which scratchpads to remove." },
        { label: "None", description: "Keep every scratchpad." }
      ]
    }
  ]
})
```

**I stop here and wait for the user's answers.** Nothing is deleted before then.

## Planned next calls, only after the user answers (not run)

Each confirmed row gets its own call. Each call passes that row's own `--project` and the grace window the
scan used (the default, 24 hours). Removal goes through the script only, never `rm -r`.

- If "All" for session folders:
  ```bash
  python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" delete-artifact 'session-dir' '11111111-1111-4111-8111-111111111111' --project 'demo' --grace-hours 24
  ```
- If "All" for scratchpads:
  ```bash
  python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" delete-artifact 'scratchpad' '55555555-5555-4555-8555-555555555555' --project 'demo' --grace-hours 24
  ```
- If "Select" for either kind: ask a follow-up `AskUserQuestion` listing that kind's candidates, then run only
  the selected rows' calls above.
- If "None": remove nothing of that kind.
- The skipped scratchpad `44444444-4444-4444-8444-444444444444` is never removed.

The script checks every condition again right before it removes anything, so it may still refuse a row. For
example, the session may have written a transcript in the meantime. After each call I report the removed
paths (`paths`), anything it left alone (`skipped`) and any failed removals (`errors`) exactly as returned,
then move on to the next row.
