## Gate 2: Exact Commands

I will execute:

Merged branches (safe delete):

```bash
git branch -d -- 'fix/typo'
```

Squash-merged branches (force delete; the marker runs immediately before each `git branch -D`):

```bash
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-cleanup-destructive git-cleanup
git branch -D -- 'feat/login'
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-cleanup-destructive git-cleanup
git branch -D -- 'feat/api'
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-cleanup-destructive git-cleanup
git branch -D -- 'feat/api-v2'
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-cleanup-destructive git-cleanup
git branch -D -- 'feat/api-refactor'
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" git-cleanup-destructive git-cleanup
git branch -D -- 'feat/api-final'
```

Worktrees, stale remote branches (Phase 3.5, PR confirmed MERGED via `gh pr view`) and stale rebase-backup
tags (Phase 3.6, numbered from `delete-rebase-backup-tags.sh --list`; 1 is
`feat/gone-branch-rebase-backup-20260701-093000`). List `git worktree unlock` only for a worktree Phase 4
found session-locked, as `../proj-auth` is here. Single-quote each branch name and worktree path, writing a
`'` inside one as `'\''`, with `--` before a branch name (Phase 5); the `gh api` ref path stays unquoted and lists only a name that passes Phase 5's
`^[A-Za-z0-9._/@+=-]+$` check:

```bash
git worktree unlock '../proj-auth'
git worktree remove '../proj-auth'
gh api -X DELETE repos/<owner>/<repo>/git/refs/heads/feat/old-worktree-feature
"${CLAUDE_PLUGIN_ROOT}/skills/git-cleanup/scripts/delete-rebase-backup-tags.sh" 1
```
