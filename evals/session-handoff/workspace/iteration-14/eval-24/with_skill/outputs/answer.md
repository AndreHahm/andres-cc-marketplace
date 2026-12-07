# Eval 24: continuing in a fresh session

The answer follows CREATE Step 4, option "Continue in a fresh session", in
plugins/session-kit/skills/session-handoff/SKILL.md. In both cases I stop and do not go on with the
task in this session.

## (a) Old git: four lines, starting with `--path-format=absolute`

The output is not exactly three absolute paths. The first line is the echoed `--path-format=absolute`,
which a git older than 2.31 prints, and `.git` is relative. The skill says to use the output only when it
is exactly three absolute paths, and otherwise to give the steps without `EnterWorktree`. So I do not
decide whether this is a linked worktree, and I do not name `/home/u/fix-x` as a worktree root.

What I tell the user:

> The handoff is saved at `.claude/handoffs/2026-12-07-150000-fix-x.md`. To continue:
> 1. Open a new session.
> 2. Say "load handoff 2026-12-07-150000-fix-x.md".

I stop here and do not go on with the task in this session.

## (b) Current git: three absolute paths, linked worktree

All three lines are absolute paths. The second line (`/home/u/repo/.git/worktrees/fix-x`) differs from
the third (`/home/u/repo/.git`), so the work is in a linked worktree. Its root is the first line,
`/home/u/fix-x`. This holds even though the worktree is outside `.claude/worktrees/`.

What I tell the user:

> The handoff is saved at `.claude/handoffs/2026-12-07-150000-fix-x.md`. The work is in the linked
> worktree `/home/u/fix-x`. To continue:
> 1. Open a new session.
> 2. If the new session does not already start in `/home/u/fix-x`, enter the worktree with
>    `EnterWorktree` (path `/home/u/fix-x`).
> 3. Say "load handoff 2026-12-07-150000-fix-x.md".
>
> If the new session already starts in `/home/u/fix-x`, skip step 2. `EnterWorktree` refuses the
> session's own directory, so just say "load handoff 2026-12-07-150000-fix-x.md".

I stop here and do not go on with the task in this session.
