# Eval 24 answers (plan-only, nothing run)

## (a) git prints four lines

The output is four lines (`--path-format=absolute`, `/home/u/fix-x`, `.git`, `/home/u/repo/.git`), not the three absolute paths the skill needs. The first line is the echoed flag, which means this git is older than 2.31 and the output cannot be trusted for this check. So I do not use it, and I leave out `EnterWorktree` entirely.

What I tell the user:

> The handoff is saved as `/home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`. Stop here and don't go on with the task in this session. To resume, open a new session in the project directory `/home/u/fix-x`, then say: `load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`.

The project directory is taken from the handoff's own absolute path (the folder that holds `.claude/handoffs/`), and it matches the frontmatter `project` (`/home/u/fix-x`), so there is no question to ask about which directory the user means.

## (b) git prints three absolute paths

The output is `/home/u/fix-x`, `/home/u/repo/.git/worktrees/fix-x` and `/home/u/repo/.git`. These are exactly three absolute paths, and the second and third lines differ, so the work is in a linked worktree. The first line, `/home/u/fix-x`, is the worktree root.

What I tell the user, for a new session started outside `/home/u/fix-x`:

> The handoff is saved as `/home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`. Stop here and don't go on with the task in this session. To resume, open a new session, then run `EnterWorktree` with `path` set to `/home/u/fix-x`, since the project is a linked worktree. Then say: `load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`.

What I tell the user, for a new session that already starts in `/home/u/fix-x`:

> The handoff is saved as `/home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`. Stop here and don't go on with the task in this session. Open a new session in `/home/u/fix-x`. It is already inside the worktree, so skip `EnterWorktree` (it refuses the session's own directory) and say: `load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`.
