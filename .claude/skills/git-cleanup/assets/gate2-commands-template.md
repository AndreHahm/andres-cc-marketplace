## Gate 2: Exact Commands

I will execute:

```bash
# Merged branches (safe delete)
git branch -d fix/typo

# Squash-merged branches (force delete - work is in main via PRs; Phase 5 writes the
# git-cleanup-destructive marker immediately before each git branch -D)
git branch -D feat/login
git branch -D feat/api
git branch -D feat/api-v2
git branch -D feat/api-refactor
git branch -D feat/api-final

# Worktrees (unlock first if session-locked, per Phase 4's lock check)
git worktree unlock ../proj-auth
git worktree remove ../proj-auth

# Stale remote branches (Phase 3.5 — PR confirmed MERGED via gh pr view)
gh api -X DELETE repos/<owner>/<repo>/git/refs/heads/feat/old-worktree-feature

# Stale rebase-backup tags (Phase 3.6 — from delete-rebase-backup-tags.sh --list)
# 1  feat/gone-branch-rebase-backup-20260701-093000
"${CLAUDE_PLUGIN_ROOT}/skills/git-cleanup/scripts/delete-rebase-backup-tags.sh" 1
```
