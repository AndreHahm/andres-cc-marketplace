# Trace: starting-work for 'fix flaky-login' (SIMULATION)

Arguments: `fix flaky-login` -> type `fix`, description `flaky-login`.

## Step 1: Note the starting point and sync

1. Bash: `git branch --show-current`
   - Simulated output: `main`
2. Bash: `git fetch origin --prune`
   - Simulated output: (none, succeeded)
3. Bash: `git symbolic-ref refs/remotes/origin/HEAD`
   - Simulated output: `refs/remotes/origin/main` -> resolved default branch `main`
4. Already on the resolved default branch (`main`), so no base-branch question is asked.
   Basing off `main`: the task states main is already synced, but the skill's sync path is followed:
   - Bash: `git checkout main`
     - Simulated output: `Already on 'main'`
   - Bash: `git pull --ff-only`
     - Simulated output: `Already up to date.`
5. Bash: `git status --porcelain`
   - Simulated output: (empty) -> working tree clean, proceed.

## Step 2: Resolve the branch name

- `$ARGUMENTS` supplies both values: type `fix`, description `flaky-login`. No question asked.
- Validation:
  - Type `fix`: single lowercase word, no slashes or spaces -> valid.
  - Description `flaky-login`: kebab-case, lowercase letters and hyphens only, no leading/trailing/double hyphen -> valid.
- Branch name: `fix/flaky-login`.

## Step 3: Ask worktree or plain branch

1. Read: `C:/Dev/Repos/andres-cc-marketplace/.claude/worktrees/starting-work-windows-speed/.claude/git-kit.local.json`
   - Simulated: file absent / does not set `use_worktree`.
2. Read: `${CLAUDE_PLUGIN_ROOT}/git-kit.settings.json`
   - Simulated: `use_worktree` = `true` (default).
3. AskUserQuestion (simulated, not actually called):
   - Question: "Create a plain branch, or a separate worktree for this?"
   - Header: "Branch type"
   - Options (in order):
     1. "Worktree (Recommended)" - separate working directory, avoids collisions with other agents' uncommitted state in this repo.
     2. "Plain branch" - check out the new branch in the current working directory.
   - Answer taken (from task): **Plain branch**

## Step 4: Create (plain branch)

Exact Bash tool calls in step 4, one per separate tool call (marker written in its own call, never chained, immediately before the branch-creating command):

1. Bash tool call #1:
   ```
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-branch-create starting-work
   ```
   - Simulated output: marker written (exit 0).
2. Bash tool call #2:
   ```
   git checkout -b fix/flaky-login
   ```
   - Simulated output: `Switched to a new branch 'fix/flaky-login'`

No worktree path question, no `git worktree add`/`git worktree lock`, no `.claude/*.local.json` copy and no `git-find-local-claude-md.sh` run: those apply only to the Worktree option.

## Step 5: Report (final report to the user)

> Created branch `fix/flaky-login` from an up-to-date `main` (you started on `main`; the working tree was clean).
> You are now on `fix/flaky-login` in the current working directory - no `cd` needed. This is a plain branch, not a worktree, so there is nothing locked to clean up beyond the branch itself; when the work is merged, `finishing-work` / `/git-cleanup` take it from there.
> If you later need parallel work in separate directories, `git-worktrees` covers comparing, merging and cleaning up multiple worktrees.
