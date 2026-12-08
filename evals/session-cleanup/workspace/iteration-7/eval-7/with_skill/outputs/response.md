# session-cleanup: "Delete my sessions older than 30 days" (plan only, no commands run)

## Planned tool calls, in order

### 1. Bash: find candidates (Step 1; this command deletes nothing)

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" cleanup --older-than 30d --min-messages 3
```

Given result: one candidate, `66666666-6666-4666-8666-666666666666`, project `demo`, reason `old`, 40 messages,
`age_days` 45, 30 KB. Total reclaimable: 30 KB.

Grouping (Step 3): the user asked for an age of 30 days. `age_days` 45 is strictly greater than 30, so the session
is in the **Old** group. Old group: 1 candidate. Short or empty group: 0 candidates, so no question for that group.

### 2. AskUserQuestion (Step 3 confirmation; one call, three questions)

```
AskUserQuestion({
  questions: [
    {
      question: "Delete this 1 old session (30 KB)? It is session 66666666-6666-4666-8666-666666666666 in project demo, 45 days old, 40 messages.",
      header: "Delete old",
      multiSelect: false,
      options: [
        { label: "Delete it", description: "Delete the one session older than 30 days." },
        { label: "Keep it", description: "Delete nothing." }
      ]
    },
    {
      question: "Also delete the session's associated tasks? (Default: keep them.)",
      header: "Tasks",
      multiSelect: false,
      options: [
        { label: "Keep tasks", description: "Default. Task lists left behind are reported for the orphan check afterwards." },
        { label: "Delete tasks", description: "Adds --delete-tasks to the delete command." }
      ]
    },
    {
      question: "Also remove the session's leftovers: its folder beside the transcript (subagents/, tool-results/), its file-history, its session-env and its scratchpad? (Default: keep them.) Leftovers changed within the last 24 hours are kept anyway, since that is the only sign the session may still be open in another window.",
      header: "Leftovers",
      multiSelect: false,
      options: [
        { label: "Keep leftovers", description: "Default. Leftovers can be removed later by the leftover check." },
        { label: "Remove leftovers", description: "Adds --delete-artifacts; anything changed within 24 hours is kept." }
      ]
    }
  ]
})
```

**Stop here** and wait for the user's answers. No deletion runs before them.

### After the answers (not executed; depends on the answers)

If the user chooses "Delete it", one call, with the flags matching the follow-ups:

- Keep tasks, keep leftovers:
  `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" delete-session '66666666-6666-4666-8666-666666666666'`
- Delete tasks only:
  `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" delete-session '66666666-6666-4666-8666-666666666666' --delete-tasks`
- Remove leftovers only:
  `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" delete-session '66666666-6666-4666-8666-666666666666' --delete-artifacts`
- Both:
  `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" delete-session '66666666-6666-4666-8666-666666666666' --delete-tasks --delete-artifacts`

Then report the deletion, including `artifacts_deleted`, `artifacts_skipped`, `artifact_errors` and `artifact_notes`
when leftovers were opted in. Then Step 4
(`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" orphan-task-lists`, with its own AskUserQuestion if any
are found) and Step 5 (`python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" orphan-artifacts`, with one
AskUserQuestion per kind that has candidates). Deletion only ever goes through the script, never a raw `rm`.

## Reply shown to the user (before the AskUserQuestion call)

I looked for sessions older than 30 days. Nothing has been deleted yet. One session qualifies:

| # | Session ID | Project | Reason | Messages | Age | Size |
|---|-----------|---------|--------|----------|-----|------|
| 1 | 66666666-6666-4666-8666-666666666666 | demo | old | 40 | 45 days | 30 KB |

Total reclaimable: **30 KB**.

Groups: 1 old session (older than 30 days), 0 short or empty sessions. I'll ask before deleting it, and separately
whether to also delete its tasks and its leftover folders and scratchpad (both kept by default).
