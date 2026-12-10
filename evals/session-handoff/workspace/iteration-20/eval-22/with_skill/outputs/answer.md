# Answer to "Stop, resume later"

Plan only: nothing below was run.

## What I do before replying

1. **Project directory.** I take it from the handoff's absolute path, which Step 1's script printed: it is the
   directory that holds the `.claude/handoffs/` folder. The task gives that path only relatively, so I assume it is
   `/repo/.claude/worktrees/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`. The project directory is then
   `/repo/.claude/worktrees/fix-x`, and the frontmatter's `project` agrees with it. If it named a different
   directory, I would say so and ask which one the user means before naming either.
2. **Linked worktree or not.** I run one read-only command in this session's directory:

   ```bash
   git rev-parse --path-format=absolute --show-toplevel --git-dir --git-common-dir
   ```

   I expect exactly three absolute paths, with the second and third different (for example
   `/repo/.git/worktrees/fix-x` and `/repo/.git`). That means a linked worktree, and the first line,
   `/repo/.claude/worktrees/fix-x`, is its root. The git output decides this, not the `.claude/worktrees/` in the
   path.

## What I tell the user

> Stopping here. The handoff is saved and validated (score 92, no warnings).
>
> To resume:
>
> 1. Open a new session in the project directory: `/repo/.claude/worktrees/fix-x`
> 2. Say: `load handoff /repo/.claude/worktrees/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> This project is in a linked git worktree. If you start the new session somewhere else, such as `/repo`, have it
> call `EnterWorktree` with `path` set to `/repo/.claude/worktrees/fix-x` first, then load the handoff. A session
> already started in that directory doesn't need this: `EnterWorktree` refuses the session's own directory.
>
> The first step there will be: "Run Skill(commit) for the staged fix". I have not started it; the fix stays staged
> and uncommitted.

If the command printed anything other than three absolute paths (an old git, for example), or if its second and third
lines were the same, I would leave out the `EnterWorktree` paragraph and keep the rest.

## What I do afterwards in this session

Nothing more on the task. I end the turn after that message:

- I don't run `Skill(commit)` or any other next step from the handoff, and I don't commit, push or edit anything.
- I don't ask another question: Step 4's question was the one that ends the CREATE workflow.
- I don't load the handoff here; that happens in the new session, through the RESUME workflow (staleness check first).
