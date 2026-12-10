# Eval 25 answer (plan-only, no commands run)

## (a) Handoff /home/u/fix-x/app/.claude/handoffs/2026-12-07-150000-fix-x.md

Git output: three absolute paths, root `/home/u/fix-x`, git dir `/home/u/repo/.git/worktrees/fix-x`, common dir `/home/u/repo/.git`. The second and third lines differ, so the work is in a linked worktree, and the first line is its root.

Project directory: `/home/u/fix-x/app`. It comes from the handoff's own location, and the frontmatter `project` (`/home/u/fix-x/app`) agrees, so there is nothing to ask about.

What I tell the user:

> Stopping here, so I won't start the next step in this session. To resume, open a new session in `/home/u/fix-x/app` and say:
> `load handoff /home/u/fix-x/app/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> This project is in a linked worktree at `/home/u/fix-x`. A new session started outside that worktree can get there with `EnterWorktree`, with `path` set to `/home/u/fix-x`.

## (b) Handoff /home/u/repo/.claude/handoffs/2026-12-07-160000-x.md

Git output: `/home/u/repo`, `/home/u/repo/.git`, `/home/u/repo/.git`. The second and third lines are identical, so this is the main checkout, not a linked worktree. `EnterWorktree` is left out.

Project directory: `/home/u/repo`, from the handoff's location. The frontmatter `project` (`/home/u/repo`) agrees.

What I tell the user:

> Stopping here, so I won't start the next step in this session. To resume, open a new session in `/home/u/repo` and say:
> `load handoff /home/u/repo/.claude/handoffs/2026-12-07-160000-x.md`
