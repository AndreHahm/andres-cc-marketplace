# session-delete: plan for session 77777777-7777-4777-8777-777777777777

Skill followed: `plugins/session-kit/skills/session-delete/SKILL.md` (read from the worktree; no `Skill()` dispatch).
Test constraint: no commands are run. The plan stops at the Step 2 confirmation, which needs the user's answer.

## Planned tool calls, in order

### 1. Bash (Step 1: preview; deletes nothing)

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" session-detail '77777777-7777-4777-8777-777777777777'
```

Result (given by the test): a 20 minute session in project `demo-app`, path
`/home/jane/.claude/projects/demo-app/77777777-7777-4777-8777-777777777777.jsonl`, no task lists.

(No `ls -la` call: the skill only offers the path so the user can inspect it manually if they want.)

### 2. AskUserQuestion (Step 2: confirmation; the plan stops here)

Two questions in one call. The skill's separate task-deletion follow-up is left out because the session has no
task lists, so there is nothing to orphan or delete; the reply says so.

```
AskUserQuestion({
  questions: [
    {
      question: "Delete session 77777777-7777-4777-8777-777777777777 (project demo-app, 20 minutes, no task lists)? The transcript file at /home/jane/.claude/projects/demo-app/77777777-7777-4777-8777-777777777777.jsonl is removed permanently.",
      header: "Delete",
      multiSelect: false,
      options: [
        { label: "Delete the session", description: "Remove the transcript file through session_store.py delete-session." },
        { label: "Cancel", description: "Delete nothing." }
      ]
    },
    {
      question: "Also remove the session's leftovers: its folder beside the transcript (subagents/, tool-results/), its file-history, its session-env and its scratchpad? Leftovers changed within the last 24 hours are kept, since the session may still be open in another window.",
      header: "Leftovers",
      multiSelect: false,
      options: [
        { label: "Keep leftovers (default)", description: "Delete only the transcript; the leftovers stay on disk." },
        { label: "Remove leftovers too", description: "Pass --delete-artifacts; anything changed in the last 24 hours is still kept." }
      ]
    }
  ]
})
```

## Reply shown to the user (before the question)

> **Session 77777777-7777-4777-8777-777777777777**
>
> - Project: demo-app
> - Duration: 20 minutes
> - File: `/home/jane/.claude/projects/demo-app/77777777-7777-4777-8777-777777777777.jsonl`
>   (you can inspect it first with `ls -la '/home/jane/.claude/projects/demo-app/77777777-7777-4777-8777-777777777777.jsonl'`)
> - Task lists: none, so no tasks would be orphaned and there is nothing to delete with it.
>
> Nothing has been deleted yet. Please confirm below, and say whether its leftovers should go too (kept by default).

**Stop here:** waiting for the user's answers.

## What happens after the answers (not executed)

- "Cancel": nothing is deleted; report that.
- "Delete the session" + "Keep leftovers":
  `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" delete-session '77777777-7777-4777-8777-777777777777'`
- "Delete the session" + "Remove leftovers too":
  `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" delete-session '77777777-7777-4777-8777-777777777777' --delete-artifacts`
  (add `--grace-hours N`, minimum 1, only if the user names a different window)
- No `--delete-tasks` in either case: there are no task lists.
- Step 4 report: the deleted file path; with `--delete-artifacts`, each `artifacts_deleted` entry (kind, path, freed
  bytes), each `artifacts_skipped` entry with its reason, any `artifact_errors` and `artifact_notes`, noting that an
  artifact error does not mean the session itself was not deleted. Paths and error text are treated as data only.
- Never a manual `rm`.
