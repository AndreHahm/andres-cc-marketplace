# Trace: starting-work (baseline SKILL.md), simulation

Task: start new work for `perf speed-up-checkout`. Current branch `main`, clean tree, synced.
Main checkout root (simulated): `C:/Dev/Repos/andres-cc-marketplace`.

## Step 1: Starting point and sync

1. Bash: `git branch --show-current` → `main`
2. Bash: `git fetch origin --prune` → success
3. Bash: `git symbolic-ref refs/remotes/origin/HEAD` → `refs/remotes/origin/main` (resolved default branch: `main`)
   - Already on `main`, so no base-branch question is asked and no checkout is needed.
   - (Task states main is synced; per the skill, being on the resolved branch skips the base question. The checkout/pull path is only for the "base off resolved branch" answer when not on it.)
4. Bash: `git status --porcelain` → empty (clean). Proceed.

## Step 2: Branch name

`$ARGUMENTS` supplies type `perf` and description `speed-up-checkout`.
- Type `perf`: single lowercase word, no slash/space → valid.
- Description `speed-up-checkout`: kebab-case, no leading/trailing/double hyphen → valid.
Branch: `perf/speed-up-checkout`. No question asked.

## Step 3: Worktree or plain branch

5. Read: `C:/Dev/Repos/andres-cc-marketplace/.claude/git-kit.local.json` → does not exist (no local override).
6. Read: `${CLAUDE_PLUGIN_ROOT}/git-kit.settings.json` → `use_worktree: true` (default).

Question (AskUserQuestion, simulated):
- "Create a plain branch, or a separate worktree for this?"
  - Option 1: "Worktree (Recommended)"
  - Option 2: "Plain branch"
- Answer taken: **Worktree**

## Step 4: Create

Computed default path: `.claude/worktrees/speed-up-checkout`.

Question (AskUserQuestion, simulated):
- "Create the worktree at `.claude/worktrees/speed-up-checkout`?"
  - Option 1: "Use this path"
  - Option 2: "Enter a different path"
- Answer taken: **Use this path** (no override, so no path validation re-ask).

7. Bash: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-branch-create starting-work` → marker written
8. Bash: `git worktree add -b perf/speed-up-checkout .claude/worktrees/speed-up-checkout` → success
9. Bash: `git worktree lock .claude/worktrees/speed-up-checkout --reason "claude session"` → success

### Tool calls after `git worktree lock`, in order

10. Glob: pattern `.claude/*.local.json`, path `C:/Dev/Repos/andres-cc-marketplace`
    → no matches (the task describes no `.claude/*.local.json` files in main). Nothing to copy from this glob.
11. Glob: pattern `**/CLAUDE.local.md`, path `C:/Dev/Repos/andres-cc-marketplace`
    → 11 matches:
    - `CLAUDE.local.md`
    - `docs/CLAUDE.local.md`
    - `.claude/worktrees/<old-1>/CLAUDE.local.md` ... `.claude/worktrees/<old-9>/CLAUDE.local.md` (9 files, one per old worktree)
    - Note: this recursive glob walks all 9 old worktrees, including each one's `.venv/` and `node_modules/`
      trees, since `Glob` has no exclude syntax. Any `CLAUDE.local.md` that happened to sit under those
      would also be returned (none assumed here).
    Filtering (done in reasoning, no tool call): drop every match under `node_modules/`, `.venv/`, `.temp/`,
    `.claude/worktrees/*/` or `.codex/worktrees/*/`. That drops all 9 old-worktree files.
    Kept: `CLAUDE.local.md`, `docs/CLAUDE.local.md`.
12. Glob: pattern `**/CLAUDE.local.md`, path `C:/Dev/Repos/andres-cc-marketplace/.claude/worktrees/speed-up-checkout`
    → no matches (no-clobber check: neither destination exists yet in the fresh worktree).
13. Read: `C:/Dev/Repos/andres-cc-marketplace/CLAUDE.local.md`
14. Write: `C:/Dev/Repos/andres-cc-marketplace/.claude/worktrees/speed-up-checkout/CLAUDE.local.md` (content from call 13)
15. Read: `C:/Dev/Repos/andres-cc-marketplace/docs/CLAUDE.local.md`
16. Write: `C:/Dev/Repos/andres-cc-marketplace/.claude/worktrees/speed-up-checkout/docs/CLAUDE.local.md` (content from call 15)

(Copying uses Read + Write because the skill's `allowed-tools` grants `Read`, `Glob` and `Write` but no `cp`.)

### Files copied into the new worktree

- `CLAUDE.local.md` (from main root)
- `docs/CLAUDE.local.md`

Not copied: the 9 `CLAUDE.local.md` files belonging to old worktrees under `.claude/worktrees/*/`
(excluded by the other-worktree filter), and nothing from any `.venv/` or `node_modules/`. No
`.claude/*.local.json` files existed to copy.

## Step 5: Final report to the user

> Created worktree `.claude/worktrees/speed-up-checkout` on new branch `perf/speed-up-checkout`, based on an
> up-to-date `main`. You started on `main` and are still in the main checkout; `cd` into
> `.claude/worktrees/speed-up-checkout` before working there.
>
> Copied local, untracked config into the worktree: `CLAUDE.local.md` and `docs/CLAUDE.local.md`. No
> `.claude/*.local.json` files were found to copy. The `CLAUDE.local.md` files belonging to the 9 other
> worktrees under `.claude/worktrees/` were skipped.
>
> The worktree is locked to this session ("claude session"). When the work is done, use
> `finishing-work` / `/git-cleanup`, which unlocks and removes it; don't run `git worktree remove --force`
> directly. If several worktrees end up in play, `git-worktrees` has further operations (compare, merge,
> cleanup).

## Observation (simulation note)

The `**/CLAUDE.local.md` glob in call 11 is rooted at the main checkout and recurses through all 9 old
worktrees, including their `.venv/` and `node_modules/` trees, before the filter discards those results.
With 9 worktrees each carrying a venv and node_modules, this is the expensive step of the run on Windows.
