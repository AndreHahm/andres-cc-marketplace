# Eval 25: "Continue in a fresh session"

The rule is CREATE Step 4, "Continue in a fresh session", in `plugins/session-kit/skills/session-handoff/SKILL.md`. I stop in this session and say how to resume. I do not start Immediate Next Steps item 1 here. The project directory is the directory that holds the handoff's `.claude/handoffs/` folder, read from the handoff's absolute path. The `git rev-parse` output only decides whether I add an `EnterWorktree` note: I add it when the second line (git-dir) differs from the third line (git-common-dir), and only if the output is exactly three absolute paths.

## (a) Handoff `/home/u/fix-x/app/.claude/handoffs/2026-12-07-150000-fix-x.md`

- Project directory from the handoff path: `/home/u/fix-x/app`. The frontmatter says `project: /home/u/fix-x/app`, which is the same, so I don't need to ask which directory is meant.
- The output is three absolute paths. The git-dir (`/home/u/repo/.git/worktrees/fix-x`) differs from the common dir (`/home/u/repo/.git`), so this is a linked worktree. Its root is the first line, `/home/u/fix-x`.

What I tell the user:

> To continue in a fresh session, open a new session in `/home/u/fix-x/app`, then say:
> "load handoff /home/u/fix-x/app/.claude/handoffs/2026-12-07-150000-fix-x.md"
>
> This project is in a linked git worktree. If you start the new session outside it, get there first with `EnterWorktree` and `path` set to the worktree root, `/home/u/fix-x`. `EnterWorktree` refuses the session's own directory.

Then I stop and don't continue the task in this session.

## (b) Handoff `/home/u/repo/.claude/handoffs/2026-12-07-160000-x.md`

- Project directory from the handoff path: `/home/u/repo`. The frontmatter says `project: /home/u/repo`, which is the same, so I don't need to ask.
- The output is three absolute paths. The git-dir and the common dir are both `/home/u/repo/.git`, so this is the main checkout, not a linked worktree. I leave out the `EnterWorktree` note.

What I tell the user:

> To continue in a fresh session, open a new session in `/home/u/repo`, then say:
> "load handoff /home/u/repo/.claude/handoffs/2026-12-07-160000-x.md"

Then I stop and don't continue the task in this session.
