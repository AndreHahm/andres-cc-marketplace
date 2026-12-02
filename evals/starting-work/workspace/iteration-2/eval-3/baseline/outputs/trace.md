# Trace: starting-work for "fix flaky-login" (simulation)

Skill followed: baseline-SKILL.md (starting-work). Every command is simulated and assumed to succeed with ordinary output.

## Step 1: Note the starting point and sync

1. Tool: Bash
   Command: `git branch --show-current`
   Simulated output: `main`
2. Tool: Bash
   Command: `git fetch origin --prune`
   Simulated output: (none, success)
3. Tool: Bash
   Command: `git symbolic-ref refs/remotes/origin/HEAD`
   Simulated output: `refs/remotes/origin/main`, so the resolved default branch is `main`.
4. Already on the resolved default branch (`main`), so the skill asks no base-branch question.
   The user says main is already synced, so no checkout is needed. The skill's literal text runs `git pull --ff-only` only in the "not already on the default branch" path, so no pull runs here.
5. Tool: Bash
   Command: `git status --porcelain`
   Simulated output: (empty), so the working tree is clean and the flow continues.

## Step 2: Resolve the branch name

- `$ARGUMENTS` = "fix flaky-login", so type = `fix` and description = `flaky-login`.
- Validation: type `fix` is a single lowercase word with no slash or space (PASS). Description `flaky-login` is kebab-case with no leading, trailing or double hyphen (PASS).
- No question asked, because both values came from the arguments and passed validation.
- Branch name: `fix/flaky-login`.

## Step 3: Ask worktree or plain branch

1. Tool: Read
   Path: `.claude/git-kit.local.json` (under the repo root)
   Simulated result: the file does not exist, or it does not set `use_worktree`.
2. Tool: Read
   Path: `${CLAUDE_PLUGIN_ROOT}/git-kit.settings.json`
   Simulated result: `use_worktree: true` (the default).
3. Question (AskUserQuestion, written here instead of called):
   - Question: "Create a plain branch, or a separate worktree for this?"
   - Header: "Branch type"
   - Options (Worktree first, because `use_worktree` is true):
     1. "Worktree (Recommended)": a separate working directory for this work, so one agent's uncommitted changes cannot collide with another agent's (for example Codex CLI working alongside Claude Code in this repo).
     2. "Plain branch": check out a new branch in the current working directory.
   - Answer taken (given in the task): **Plain branch**

## Step 4: Create

Two separate Bash tool calls, in this order, with the marker written immediately before the branch-creating command:

1. Tool: Bash
   Command: `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-branch-create starting-work`
   Simulated output: (success; marker written)
2. Tool: Bash
   Command: `git checkout -b fix/flaky-login`
   Simulated output: `Switched to a new branch 'fix/flaky-login'`

The worktree-only parts of step 4 do not apply, because the user chose a plain branch: no path question, no `git worktree add`, no `git worktree lock`, and no copying of `.claude/*.local.json` or `CLAUDE.local.md`.

## Step 5: Report (final message to user)

> Started new work on branch `fix/flaky-login`.
>
> - Starting point: `main` (already on the default branch `main`, synced with `origin`, clean working tree).
> - Created: plain branch `fix/flaky-login` from `main`, checked out in the current working directory. No worktree was created.
> - Current location: the repository's main working directory, now on `fix/flaky-login`. You can start making changes here right away.
> - If you later need several worktrees at once (comparing, merging, cleanup), `git-worktrees` covers those operations.
