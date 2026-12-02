# starting-work trace (simulation) — 'fix flaky-login'

Skill read: plugins/git-kit/skills/starting-work/SKILL.md

## Step 1 — Note starting point and sync

Bash call 1:
```
git branch --show-current
```
Simulated output: `main`

Bash call 2:
```
git fetch origin --prune
```
Simulated output: (none, success)

Bash call 3:
```
git symbolic-ref refs/remotes/origin/HEAD
```
Simulated output: `refs/remotes/origin/main` -> resolved default branch `main`.

Already on the resolved default branch, so the "base off `main` or the current branch?" question is not asked
and no `git checkout main` is needed. The task states main is synced; the skill still pulls after the fetch:

Bash call 4:
```
git pull --ff-only
```
Simulated output: `Already up to date.`

Bash call 5:
```
git status --porcelain
```
Simulated output: empty (clean tree) -> proceed.

## Step 2 — Resolve the branch name

From the arguments: type `fix`, description `flaky-login`.
- Type `fix`: single lowercase word, no slash/space -> valid.
- Description `flaky-login`: kebab-case, no leading/trailing/double hyphen -> valid.
No question needed. Branch name: `fix/flaky-login`.

## Step 3 — Worktree or plain branch

`use_worktree`: no `.claude/git-kit.local.json` override assumed; tracked default in
`${CLAUDE_PLUGIN_ROOT}/git-kit.settings.json` is `true` (read via the Read tool, not Bash; simulated).

AskUserQuestion (simulated, not called):
- Question: "Create a plain branch, or a separate worktree for this?"
- Header: "Branch type"
- Options:
  1. "Worktree (Recommended)" — separate working directory, avoids collisions with other agents' uncommitted state
  2. "Plain branch" — check out the new branch in the current working directory

Answer (from task): **Plain branch**

## Step 4 — Create

Marker written in its own Bash call, immediately before the branch-creating command (never chained):

Bash call 6:
```
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-branch-create starting-work
```
Simulated output: success.

Bash call 7:
```
git checkout -b fix/flaky-login
```
Simulated output: `Switched to a new branch 'fix/flaky-login'`

Plain branch path: no worktree path question, no `git worktree add`/`lock`, no `.claude/*.local.json` copy,
and no `git-find-local-claude-md.sh` run (those apply to the worktree path only).

## Step 5 — Report

- Started from: `main` (synced with `origin/main`, clean tree).
- Created plain branch `fix/flaky-login` from `main`; you are now on it in the current working directory.
- No worktree was created, so no `cd` or lock applies. When the work is merged, `finishing-work` brings you
  back to a clean `main` and hands off to `/git-cleanup` for branch deletion.

## Tool call summary

- Read: 1 (SKILL.md)
- Bash: 7 (listed above, full command text)
- AskUserQuestion: 1 (simulated in this trace, not called)
- Write: 1 (this trace)
