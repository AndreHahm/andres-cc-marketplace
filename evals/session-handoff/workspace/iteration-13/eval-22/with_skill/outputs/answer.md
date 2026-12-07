# Answer: "Continue in a fresh session" (CREATE Step 4)

Source: `plugins/session-kit/skills/session-handoff/SKILL.md`, CREATE Step 4, "Continue in a fresh session" option.

## What I check before replying (not run in this plan-only eval)

The skill says how to tell whether the project is a linked worktree: run, in this session's directory,

```bash
git rev-parse --path-format=absolute --show-toplevel --git-dir --git-common-dir
```

If the second and third lines differ, the work is in a linked worktree and the first line is its root.
I cannot run it here. The handoff's frontmatter `project` is `/repo/.claude/worktrees/fix-x`, which points
to a linked worktree with root `/repo/.claude/worktrees/fix-x`, so I give the worktree step. In a real
session the command's output decides, not the path's shape.

## What I tell the user

> Handoff saved: `.claude/handoffs/2026-12-07-150000-fix-x.md` (validation score 92, no warnings).
> First step for the next session: "Run Skill(commit) for the staged fix".
>
> To continue in a fresh session:
> 1. Open a new Claude Code session.
> 2. Enter the worktree with `EnterWorktree`, `path` set to `/repo/.claude/worktrees/fix-x`.
> 3. Say: "load handoff 2026-12-07-150000-fix-x.md".

(The Step 4 report itself, with the file location, score, warnings, context summary and first action
item, plus the advice to review and redact personal details before sharing the handoff, was already
given before the question.)

## What I do afterwards in this session

Nothing more. I stop here:

- I do not run `Skill(commit)` or start Immediate Next Steps item 1, and I do not go on with the task
  in any other way.
- I do not ask another question or suggest anything further. The `AskUserQuestion` was the single
  closing question of the CREATE workflow, and the work continues in the new session through the
  RESUME workflow.
