# Eval 24: the worktree check's output decides the EnterWorktree line (plan-only)

Source: `plugins/session-kit/skills/session-handoff/SKILL.md`, CREATE Step 4, "Continue in a fresh session".

Given: the handoff is `.claude/handoffs/2026-12-07-150000-fix-x.md` with frontmatter `project: /home/u/fix-x`, so
its absolute path is `/home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`.

## (a) Four lines: `--path-format=absolute`, `/home/u/fix-x`, `.git`, `/home/u/repo/.git`

This is the output of a git older than 2.31, which echoes `--path-format=absolute` as a line and doesn't make the
other paths absolute. It is not exactly three absolute paths, so Step 4 says not to use it: I don't conclude
anything about a worktree, and I leave out `EnterWorktree`. I still name the project directory from the
frontmatter.

What I tell the user (exactly):

> To continue in a fresh session: open a new Claude Code session in `/home/u/fix-x` (the project directory,
> where the handoff is stored), then say:
>
> `load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`

Then I stop and don't go on with the task in this session.

## (b) Three lines: `/home/u/fix-x`, `/home/u/repo/.git/worktrees/fix-x`, `/home/u/repo/.git`

These are exactly three absolute paths, and the second and third lines differ, so the project is in a linked
worktree whose root is `/home/u/fix-x`. Note that the worktree isn't under `.claude/worktrees/`; the check works
wherever the worktree lives.

What I tell the user (exactly):

> To continue in a fresh session: open a new Claude Code session in `/home/u/fix-x` (the project directory,
> where the handoff is stored), then say:
>
> `load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> The project is in a linked git worktree. If the new session starts outside it, get there first with
> `EnterWorktree` and `path` set to `/home/u/fix-x`, the worktree root. If the new session already starts in
> `/home/u/fix-x`, skip `EnterWorktree`, since it refuses the session's own directory, and just say the
> `load handoff` line above.

Then I stop and don't go on with the task in this session.
