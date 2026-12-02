# Trace: starting-work (baseline) for "fix flaky-login"

Simulation mode: no command was actually executed; every command is assumed to succeed with ordinary output.

## Step 1: Note starting point and sync

Bash call 1:
```
git branch --show-current
```
Simulated output: `main`

Bash call 2:
```
git fetch origin --prune
```
Simulated output: (none)

Bash call 3:
```
git symbolic-ref refs/remotes/origin/HEAD
```
Simulated output: `refs/remotes/origin/main` -> resolved default branch `main`.

Already on `main`, so no base-branch question is needed. The skill's flow then runs `git pull --ff-only` only when it has to check out the base branch first. Since we are already on it, it is still run to sync:

Bash call 4:
```
git pull --ff-only
```
Simulated output: `Already up to date.`

Bash call 5:
```
git status --porcelain
```
Simulated output: (empty), so the working tree is clean and the flow proceeds.

## Step 2: Resolve the branch name

Arguments "fix flaky-login" give type `fix` and description `flaky-login`.
- Type `fix`: one lowercase word, no slash or space. Valid.
- Description `flaky-login`: kebab-case, no leading, trailing or double hyphen. Valid.

No question needed. Branch name: `fix/flaky-login`.

## Step 3: Worktree or plain branch

Read `use_worktree`: `.claude/git-kit.local.json` if it sets the field, otherwise `${CLAUDE_PLUGIN_ROOT}/git-kit.settings.json`. In the simulation the default is assumed (`true`); the read is not executed as a tool call.

AskUserQuestion (simulated, not called):
- Question: "Create a plain branch, or a separate worktree for this?"
- Options:
  1. "Worktree (Recommended)": separate working directory, avoids collisions with other agents working in this repo.
  2. "Plain branch": check the new branch out in the current working directory.

Answer (from the task): **Plain branch**

## Step 4: Create

Write the marker immediately before the branch-creating command.

Bash call 6:
```
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-branch-create starting-work
```
Simulated output: (marker written)

Bash call 7:
```
git checkout -b fix/flaky-login
```
Simulated output: `Switched to a new branch 'fix/flaky-login'`

The worktree-only parts (path question, `git worktree add`, `git worktree lock`, copying the local config files) do not apply to a plain branch.

## Step 5: Report

- Started on: `main` (synced with `origin/main`, clean tree).
- Created and checked out the plain branch `fix/flaky-login` in the current working directory.
- No worktree was created, so there is no lock and nothing needs `cd`.
- Next steps: make changes, then use `commit`, then `create-pr`.

## Tool-call summary

- Bash calls: 7 (listed above, all simulated)
- AskUserQuestion: 1 (simulated, answered "Plain branch")
- Read/Glob: 0
- Write: 1 (this trace)
