# After "Stop, resume later": what I tell the user

Plan only: nothing was run, and I don't go on with the task in this session in either case.

## (a) `/home/u/fix-x/app/.claude/handoffs/2026-12-07-150000-fix-x.md`

How I get there:

- Project directory: the one that holds the handoff's `.claude/handoffs/`, so `/home/u/fix-x/app`. The
  frontmatter's `project` names the same directory, so there is nothing to ask.
- The output is exactly three absolute paths, so it can be used. The second line
  (`/home/u/repo/.git/worktrees/fix-x`) and the third (`/home/u/repo/.git`) differ, so the work is in a
  linked worktree. Its root is the first line, `/home/u/fix-x`, not the project subdirectory.

What I tell the user:

> I'm stopping here. To resume later:
>
> 1. Open a new session in the project directory, `/home/u/fix-x/app`.
> 2. Say: `load handoff /home/u/fix-x/app/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> This project is in a linked worktree whose root is `/home/u/fix-x`. If you start the new session
> outside that worktree, get there first with `EnterWorktree`, with `path` set to `/home/u/fix-x` (the
> worktree root, not the `app` folder), then say the same "load handoff" line. A session that is already
> in the worktree doesn't need this; `EnterWorktree` refuses the session's own directory.

## (b) `/home/u/repo/.claude/handoffs/2026-12-07-160000-x.md`

How I get there:

- Project directory: the one that holds the handoff's `.claude/handoffs/`, so `/home/u/repo`. The
  frontmatter's `project` names the same directory, so there is nothing to ask.
- The output is exactly three absolute paths. The second and third lines are both `/home/u/repo/.git`, so
  this is a plain checkout, not a linked worktree. I leave `EnterWorktree` out.

What I tell the user:

> I'm stopping here. To resume later:
>
> 1. Open a new session in the project directory, `/home/u/repo`.
> 2. Say: `load handoff /home/u/repo/.claude/handoffs/2026-12-07-160000-x.md`
