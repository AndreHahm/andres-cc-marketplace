# Trace: starting-work, "feature add-caching" (simulation)

Arguments: `feature add-caching`. Starting state: on `main`, clean tree, synced with origin.

## Step 1: Note the starting point and sync

1. **Bash**: `git branch --show-current`
   - Simulated output: `main`
2. **Bash**: `git fetch origin --prune`
   - Simulated output: (none, success)
3. **Bash**: `git symbolic-ref refs/remotes/origin/HEAD`
   - Simulated output: `refs/remotes/origin/main` -> resolved default branch is `main`.
   - Already on `main`, so the "Base the new branch off `main`, or off the current branch?" question is
     not asked (the skill asks it only when not on the resolved default branch).
4. **Bash**: `git pull --ff-only`
   - Simulated output: `Already up to date.`
   - Note: the skill's literal text places checkout+pull inside the "not on the default branch" case;
     run here anyway as the cheap "sync local main" step the skill is named for. No checkout needed
     since already on `main`.
5. **Bash**: `git status --porcelain`
   - Simulated output: empty -> working tree clean, proceed.

## Step 2: Resolve the branch name

No tool call. From `$ARGUMENTS`: type `feature`, description `add-caching`.
- Type `feature`: single lowercase word, no slash/space -> valid.
- Description `add-caching`: kebab-case, no leading/trailing/double hyphen -> valid.
- Branch name: `feature/add-caching`. No question needed.

## Step 3: Worktree or plain branch

6. **Read**: `<main worktree root>/.claude/git-kit.local.json`
   - Simulated result: file absent, or present without `use_worktree` -> fall back to tracked default.
7. **Read**: `${CLAUDE_PLUGIN_ROOT}/git-kit.settings.json`
   - Simulated result: `use_worktree: true` (default).
8. **Question (AskUserQuestion)**: "Create a plain branch, or a separate worktree for this?"
   - Options (in order):
     1. "Worktree (Recommended)": a separate working directory for this work, so it can't collide with
        another agent's uncommitted state in this repo.
     2. "Plain branch": `git checkout -b` in the current checkout.
   - **Answer taken: Worktree** (from the task).

## Step 4: Create

9. **Question (AskUserQuestion)**: "Create the worktree at `.claude/worktrees/add-caching`?"
   - Options:
     1. "Use this path"
     2. "Enter a different path"
   - **Answer taken: Use this path** (first/recommended option; the task gives no override).
10. **Bash** (own call, immediately before the branch-creating command, not chained):
    `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-branch-create starting-work`
    - Simulated output: success (marker written).
11. **Bash**: `git worktree add -b feature/add-caching .claude/worktrees/add-caching`
    - Simulated output: `Preparing worktree (new branch 'feature/add-caching')` /
      `HEAD is now at <sha> <subject>`
12. **Bash**: `git worktree lock .claude/worktrees/add-caching --reason "claude session"`
    - Simulated output: (none, success)
13. **Glob**: pattern `.claude/*.local.json` in the main worktree root (top level only)
    - Simulated result: `.claude/settings.local.json`, `.claude/codex-windows-guardrails.local.json`
14. **Read**: `<main root>/.claude/settings.local.json`
15. **Write**: `<main root>/.claude/worktrees/add-caching/.claude/settings.local.json` (destination did
    not exist -> copied; no clobber)
16. **Read**: `<main root>/.claude/codex-windows-guardrails.local.json`
17. **Write**: `<main root>/.claude/worktrees/add-caching/.claude/codex-windows-guardrails.local.json`
    (destination did not exist -> copied)
18. **Bash**: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-find-local-claude-md.sh"`
    - Simulated output (exit 0): `CLAUDE.local.md`
    - The script already skips `.git`, `node_modules/`, `.venv/`, and the root's `.temp/`,
      `.claude/worktrees/`, `.codex/worktrees/`, so no other worktree's `CLAUDE.local.md` appears.
      (Not a `**/CLAUDE.local.md` Glob.)
19. **Read**: `<main root>/CLAUDE.local.md`
20. **Write**: `<main root>/.claude/worktrees/add-caching/CLAUDE.local.md` (destination did not exist ->
    copied; no clobber)

## Step 5: Final report to the user

> Created branch `feature/add-caching` in a new worktree at `.claude/worktrees/add-caching`, based on an
> up-to-date `main` (you started on `main`, tree was clean).
>
> - Current location: still the main checkout. `cd .claude/worktrees/add-caching` before working there.
> - The worktree is locked to this session (`git worktree lock`, reason "claude session"). When the work
>   is done, `finishing-work` / `/git-cleanup` handles unlocking and removal; don't run
>   `git worktree remove --force` on it directly, since that bypasses the lock.
> - Copied local, gitignored config into the worktree: `.claude/settings.local.json`,
>   `.claude/codex-windows-guardrails.local.json`, and `CLAUDE.local.md` (none overwritten).
> - If several worktrees end up in play, `git-worktrees` has further operations (compare, merge, cleanup).
