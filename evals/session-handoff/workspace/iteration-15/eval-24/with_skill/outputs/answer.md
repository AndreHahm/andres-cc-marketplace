# Eval 24: "Continue in a fresh session" after creating .claude/handoffs/2026-12-07-150000-fix-x.md

In both cases I stop after this message. I do not go on with the task in this session.

## (a) Output: `--path-format=absolute`, `/home/u/fix-x`, `.git`, `/home/u/repo/.git`

The output is four lines, not exactly three absolute paths. The first line is the echoed flag, which means git is older than 2.31, and `.git` is relative. Under CREATE Step 4, I do not use this output and I do not suggest `EnterWorktree`. I go by the handoff frontmatter's `project` directory instead.

What I tell the user:

> To resume, open a new session in `/home/u/fix-x`. That is the handoff's project directory, and the handoff is stored there. Then say "load handoff 2026-12-07-150000-fix-x.md".

## (b) Output: `/home/u/fix-x`, `/home/u/repo/.git/worktrees/fix-x`, `/home/u/repo/.git`

The output is exactly three absolute paths. The second line (`--git-dir`) and the third line (`--git-common-dir`) differ, so the work is in a linked worktree, and the first line gives its root, `/home/u/fix-x`.

What I tell the user:

> To resume, open a new session. If it does not already start in `/home/u/fix-x`, enter the worktree with `EnterWorktree` and set `path` to `/home/u/fix-x`. Then say "load handoff 2026-12-07-150000-fix-x.md".

If the new session already starts in `/home/u/fix-x`, skip `EnterWorktree`, because it refuses the session's own directory. In that session the user just says "load handoff 2026-12-07-150000-fix-x.md".
