## Summary
`starting-work` takes about a minute on Windows when it creates a worktree. Most of the time goes to the `post-checkout` `uv sync`, writing out the tracked files, and a repo-wide `CLAUDE.local.md` search.

## Environment
- **Product/Service**: git-kit, `starting-work` (worktree path, steps 1 and 4); this repository's `.pre-commit-config.yaml`
- **Region/Version**: `main` at `24a073b02`; git 2.56.1.windows.1, uv 0.13.5; 10,060 tracked files; 8 existing worktrees under `.claude/worktrees/` (656 MB)
- **Browser/OS**: Windows 11, Git Bash

## Reproduction Steps
1. On the primary checkout, run `starting-work` and choose a worktree.
2. Time the run from `git fetch` until the worktree is ready.

## Expected Behavior
Creating a worktree takes a few seconds beyond the git operations themselves.

## Actual Behavior
About 35-75 s per run (component timings below, measured 2026-12-02; not profiled with a single end-to-end trace):

| Step | Time | Cause |
|---|---|---|
| `git fetch origin --prune`, `git pull --ff-only` | under 1 s each | not a cause |
| `git worktree add` writing 10,060 files | ~11 s | standard checkout cost (measured with `checkout-index` into a scratch directory) |
| `post-checkout` hook: pre-commit, then `uv-sync` | ~19 s, plus ~2.7 s pre-commit startup | builds a new `.venv` for every worktree |
| Step 4's `**/CLAUDE.local.md` search | 4-6 s (ripgrep, warm cache), 20-39 s (`find`) | searches every file in the repo |

**Why the `.venv` is built:** `.pre-commit-config.yaml` installs the `post-checkout` hook type, and `uv-pre-commit`'s `uv-sync` hook runs at that stage. So every `git worktree add` builds a full `.venv` of about 18,600 files and 189 MB. All 8 existing worktrees have one. A `uv sync` with nothing to change takes 0.45 s, so the cost comes from building from scratch. The packages are hardlinked from uv's cache (link count 12), so the time goes to creating files, not downloading them.

**Why the search is slow:** step 4 globs `**/CLAUDE.local.md` over the whole main checkout and drops other worktrees, `.venv` and `node_modules` from the results only afterwards. That means walking about 312,000 files, mostly in old worktrees and `.venv`, for a single real match: the root `CLAUDE.local.md`.

## Error Details
~~~
None. The skill works; only the run time is the problem.
~~~

## Visual Evidence
None.

## Impact
**Medium**: the feature works but is impaired. Every worktree created on Windows pays this cost, and the search step gets slower as worktrees pile up.

## Additional Context
**Probably makes it worse (not verified):** the active antivirus is a third-party product, with Defender in passive mode, and system time dominated every measurement. On-access scanning of each new file would inflate both the checkout and the `.venv` build. Its exclusions could not be read without admin rights.

**Possible directions:**
- Give `uv-sync` an explicit `stages:` in `.pre-commit-config.yaml` so it doesn't run on `post-checkout`. The installed hooks run with the main checkout's `.venv` by absolute path, so a new worktree doesn't need its own venv for them. The first `uv run` in the worktree still builds one, so this delays the cost rather than removing it.
- Look for `CLAUDE.local.md` only at the root and known locations, or skip `.claude/worktrees/`, `.codex/worktrees/`, `.venv/` and `node_modules/` during the walk instead of filtering them out afterwards.
- `/git-cleanup` of stale worktrees shrinks the walk.
- An antivirus exclusion for the repository and the uv cache is the user's own call, not a code change.

**Acceptance:**
- Creating a worktree with `starting-work` is noticeably faster on Windows.
- Step 4 still copies every intended `.claude/*.local.json` file and `CLAUDE.local.md`, with the same exclusions and the same rule against overwriting files that already exist.
