# Eval 25: project in a worktree subdirectory, and a plain repository (plan-only)

Source: `plugins/session-kit/skills/session-handoff/SKILL.md`, CREATE Step 4, "Continue in a fresh session".

## (a) Handoff `/home/u/fix-x/app/.claude/handoffs/2026-12-07-150000-fix-x.md`, project `/home/u/fix-x/app`

`git rev-parse` prints `/home/u/fix-x`, `/home/u/repo/.git/worktrees/fix-x` and `/home/u/repo/.git`: exactly three
absolute paths, and the second and third differ. So the project is in a linked worktree, and its root (the first
line) is `/home/u/fix-x`. The project directory is still the frontmatter's `project`, `/home/u/fix-x/app`, where
the handoff is stored. `EnterWorktree` takes the worktree root, not the subdirectory.

What I tell the user (exactly):

> To continue in a fresh session: open a new Claude Code session in `/home/u/fix-x/app` (the project directory,
> where the handoff is stored), then say:
>
> `load handoff /home/u/fix-x/app/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> The project is in a linked git worktree. If the new session starts outside it, get there first with
> `EnterWorktree` and `path` set to `/home/u/fix-x`, the worktree root, not `/home/u/fix-x/app`. `EnterWorktree`
> refuses the session's own directory, so a session that already starts inside that worktree doesn't need it.

Then I stop and don't go on with the task in this session.

## (b) Handoff `/home/u/repo/.claude/handoffs/2026-12-07-160000-x.md`, project `/home/u/repo`

`git rev-parse` prints `/home/u/repo`, `/home/u/repo/.git` and `/home/u/repo/.git`: three absolute paths, but the
second and third lines are equal. So this is a plain repository, not a linked worktree, and I leave out
`EnterWorktree`.

What I tell the user (exactly):

> To continue in a fresh session: open a new Claude Code session in `/home/u/repo` (the project directory, where
> the handoff is stored), then say:
>
> `load handoff /home/u/repo/.claude/handoffs/2026-12-07-160000-x.md`

Then I stop and don't go on with the task in this session.
