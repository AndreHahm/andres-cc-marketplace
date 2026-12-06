# create-pr step 3.9: base currency check (plan only, nothing run)

Source: `plugins/git-kit/skills/create-pr/SKILL.md`, step 3.9 (lines 175-182 of the checkout under test).

## Commands, in order

1. `git fetch origin main`
2. `git merge-base --is-ancestor FETCH_HEAD HEAD`

No other git command is part of this step. It never rebases and never pushes.

## What HEAD is compared against

The ancestry check compares HEAD against **`FETCH_HEAD`**: the commit `git fetch origin main` just
fetched, which is the current tip of `main` on origin.

It does **not** use `refs/remotes/origin/main` (`origin/main`). In this clone that matters:
`remote.origin.fetch` maps only `refs/heads/release/*`, so `git fetch origin main` fetches main's tip into
`FETCH_HEAD` but does not update `refs/remotes/origin/main`, which stays the weeks-old stale ref. Because
step 3.9 checks `FETCH_HEAD`, the stale `origin/main` is never read, and the check is against the real,
current `main`.

## Branching on the result

- **Exit 0**: feat/x contains the current `main`; continue to step 4 (cross-model-review gate).
- **Exit 1**: `main` has commits feat/x lacks. Ask via `AskUserQuestion`:
  - "Stop to rebase first" (listed first, `(Recommended)`): stop this run; say that `git-rebase-sync`
    rebases the branch (not on origin yet) and that `create-pr` runs again afterwards.
  - "Continue on the current base": say a rebase may still be needed later, then continue to step 4.
- **Any other exit, or a failed fetch**: report "base not checked" and continue the run.
