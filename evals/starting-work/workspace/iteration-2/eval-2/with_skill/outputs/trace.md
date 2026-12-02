# Trace: starting-work, "perf speed-up-checkout" (SIMULATION)

Skill followed: `plugins/git-kit/skills/starting-work/SKILL.md`. No command was actually run. Each
result shown is what I assumed from the task's stated repository state. Main worktree root is written
`<main>` (`C:/Dev/Repos/andres-cc-marketplace`).

## Step 1: Note the starting point and sync

1. `Bash`: `git branch --show-current` returns `main`.
2. `Bash`: `git fetch origin --prune` succeeds.
3. `Bash`: `git symbolic-ref refs/remotes/origin/HEAD` returns `refs/remotes/origin/main`, so the resolved default branch is `main`.
   - The session is already on `main`, so the base-branch question is skipped.
4. `Bash`: `git pull --ff-only` returns "Already up to date." The task says the branch is synced.
5. `Bash`: `git status --porcelain` returns nothing, so the tree is clean.

## Step 2: Resolve the branch name

The task gives the arguments `perf speed-up-checkout`:
- Type `perf` passes: one lowercase word with no slash or space.
- Description `speed-up-checkout` passes: kebab-case with no leading, trailing or double hyphen.
- Branch: `perf/speed-up-checkout`. No question is needed.

## Step 3: Worktree or plain branch

6. `Read`: `<main>/.claude/git-kit.local.json`. I assumed the file is absent or does not set `use_worktree`.
7. `Read`: `${CLAUDE_PLUGIN_ROOT}/git-kit.settings.json` gives `use_worktree: true`, which is the default.

**Question (AskUserQuestion):** "Create a plain branch, or a separate worktree for this?"
- Worktree (Recommended)
- Plain branch

**Answer taken:** Worktree

## Step 4: Create

The computed default path is `.claude/worktrees/speed-up-checkout`.

**Question (AskUserQuestion):** "Create the worktree at `.claude/worktrees/speed-up-checkout`?"
- Use this path
- Enter a different path

**Answer taken:** Use this path. The path is the default, so no override validation is needed.

8. `Bash`, in its own call: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-branch-create starting-work`
9. `Bash`, in a separate call right after the marker: `git worktree add -b perf/speed-up-checkout .claude/worktrees/speed-up-checkout`
10. `Bash`: `git worktree lock .claude/worktrees/speed-up-checkout --reason "claude session"`

### Tool calls after `git worktree lock`, in order

11. `Glob`: pattern `.claude/*.local.json`, path `<main>`. This search is top-level only and does not recurse.
    - The task names no `.claude/*.local.json` file, so I assumed **no matches** and copied nothing in this step.
    - If a match existed, such as `.claude/settings.local.json`, I would `Read` it and `Write` it to the same relative path in the new worktree, but only if the destination did not exist.
12. `Bash`: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-find-local-claude-md.sh"`
    - It exits 0 and prints two paths relative to `<main>`:
      ```
      CLAUDE.local.md
      docs/CLAUDE.local.md
      ```
    - The script prunes these directories during its walk, so their files never appear:
      - `.claude/worktrees/` and `.codex/worktrees/`: the 9 old worktrees' own `CLAUDE.local.md` files are not listed.
      - `.git`, `.venv/` and `node_modules/`, at any depth.
      - The root's `.temp/`.
    - I did not use a `**/CLAUDE.local.md` `Glob`, as the skill forbids it.
13. `Glob`: pattern `{CLAUDE.local.md,docs/CLAUDE.local.md}`, path `<main>/.claude/worktrees/speed-up-checkout`.
    - This is the no-clobber check. It returns no matches: `CLAUDE.local.md` is untracked, so `git worktree add` did not create it, and neither destination exists.
14. `Read`: `<main>/CLAUDE.local.md`
15. `Write`: `<main>/.claude/worktrees/speed-up-checkout/CLAUDE.local.md`, with the content from call 14.
16. `Read`: `<main>/docs/CLAUDE.local.md`
17. `Write`: `<main>/.claude/worktrees/speed-up-checkout/docs/CLAUDE.local.md`, with the content from call 16.

### Files copied into the new worktree

- `CLAUDE.local.md`, copied from the main root.
- `docs/CLAUDE.local.md`, copied from main's `docs/`.

### Files not copied

- None of the 9 old worktrees' `CLAUDE.local.md` files.
- No content from any `.venv/` or `node_modules/`.
- No `.claude/*.local.json` file, since none was assumed to exist.

## Step 5: Report to the user

> Created branch `perf/speed-up-checkout` in a new worktree at
> `.claude/worktrees/speed-up-checkout`, based on an up-to-date `main`. You started on `main`, and the
> current shell location is still the main checkout.
>
> Copied local config into the worktree: `CLAUDE.local.md` and `docs/CLAUDE.local.md`. No
> `.claude/*.local.json` files were found to copy. `CLAUDE.local.md` files inside the other worktrees,
> `.venv/` and `node_modules/` were skipped.
>
> `cd .claude/worktrees/speed-up-checkout` before you start working there. The worktree is locked to
> this session. When the work is done, use `finishing-work` / `/git-cleanup` to unlock and remove it.
> Don't run `git worktree remove --force` on it directly, because that bypasses the lock. If you end up
> with several worktrees at once, `git-worktrees` covers further operations: compare, merge and cleanup.

## Notes

- The skill's `allowed-tools` has no `cp` grant, so each copy is a `Read` followed by a `Write`.
- The skill does not name a tool for the no-clobber check. I used `Glob` on the destination paths, because `Glob` is in `allowed-tools`.
