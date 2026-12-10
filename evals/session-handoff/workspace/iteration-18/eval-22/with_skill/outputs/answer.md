# After the answer "Stop, resume later"

## What I check before replying

1. **Handoff location.** I take the project directory from the handoff's absolute path (the path the scaffold
   script printed), not from its text. The task gives only the relative path. I assume it was created in the
   worktree, so the absolute path is
   `/repo/.claude/worktrees/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md` and the project directory is
   `/repo/.claude/worktrees/fix-x`. The frontmatter's `project` names the same directory, so there is nothing
   to ask about.
2. **Linked worktree or not.** I would run this read-only command in this session's directory (not run here):

   `git rev-parse --path-format=absolute --show-toplevel --git-dir --git-common-dir`

   Expected output: `/repo/.claude/worktrees/fix-x`, `/repo/.git/worktrees/fix-x`, `/repo/.git`. These are
   three absolute paths and the second and third differ, so this is a linked worktree and the first line is
   its root.

## What I tell the user

> Stopping here. The handoff is saved and validated (score 92, no warnings):
> `/repo/.claude/worktrees/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> To resume:
>
> 1. Open a new session in the project directory, `/repo/.claude/worktrees/fix-x`.
> 2. Say: `load handoff /repo/.claude/worktrees/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> This project is a linked worktree. If you start the new session somewhere else, for example in `/repo`, it
> can get there with `EnterWorktree`, with `path` set to `/repo/.claude/worktrees/fix-x`. You don't need that
> when the session already starts in the worktree; `EnterWorktree` refuses the session's own directory.
>
> The first step there will be: "Run Skill(commit) for the staged fix". I have not started it.

## What I do afterwards in this session

Nothing further on the task. I do not run `Skill(commit)`, do not touch the staged fix, and do not ask a
second question. The session stops after that message.

## If the checks come out differently

- The handoff's own location is a different directory than the frontmatter's `project`: I say so and ask which
  one the user means before naming either.
- The second and third lines are the same (not a linked worktree), or the output is not exactly three absolute
  paths (git older than 2.31): I leave out the `EnterWorktree` paragraph and keep the rest.
