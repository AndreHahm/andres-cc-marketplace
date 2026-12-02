# finishing-work: git-remap-handoff-shas.py takes minutes on Windows (patch-id index spawns 2 git processes per commit in full history)

## Summary
`finishing-work` step 4 (`git-remap-handoff-shas.py`) took about 8 minutes on Windows to remap the 2 commits of a rebase-merged PR, so the skill looks hung.

## Environment
- **Product/Service**: git-kit, `finishing-work` step 4, `plugins/git-kit/scripts/git-remap-handoff-shas.py` (byte-identical `.claude/scripts/` mirror)
- **Region/Version**: `main` at `24a073b02`; `origin/main` history of 3162 commits
- **Browser/OS**: Windows 11, Git Bash, script run through `uv run python`

## Reproduction Steps
1. Rebase-merge or squash-merge a PR, so its commits are unreachable from `main` (the normal case in this repository).
2. On the primary checkout, run `/finishing-work <PR>`, or directly:
   `uv run python plugins/git-kit/scripts/git-remap-handoff-shas.py --pr <PR> --repo-root . --base main`
3. Time it on Windows.

## Expected Behavior
Step 4 finishes in a few seconds for a typical PR.

## Actual Behavior
Observed 2026-12-02 for PR #970 (2 commits): the script printed nothing past its first progress line for more than the 120 s Bash tool timeout. It was moved to the background and finished about 8 minutes after it started, with exit 0:

~~~
2 of 2 commit(s) from PR #970 are unreachable from main (rebase/squash merge) - resolving replacements...

Remapped 2 commit SHA(s) across 0 report file(s):
~~~

## Error Details
~~~
None: exit code 0. The output above is correct; only the run time is the problem.
~~~

## Visual Evidence
None.

## Impact
**Medium**: the feature works but is impaired. Every post-merge `finishing-work` run on Windows pays this cost, because step 4's quality gate requires the script to run even when nothing will change, and the skill looks stuck while it runs.

## Additional Context
**Likely cause (from reading the code, not profiled):** as soon as one PR commit is unreachable from the base, `build_patchid_index()` (around line 76) runs `git log origin/main --format=%H` over the **full history** and calls `patch_id()` for every commit. Each `patch_id()` call starts two subprocesses (`git show <sha>`, then `git patch-id --stable`). With 3162 commits, that is roughly 6300 process launches, and process creation is costly on Windows. The index grows with repository history, not with PR size, so it will keep getting slower.

`find_by_message()` already limits its search with `--since=<mergedAt minus buffer>`; the patch-id index has no such limit. The apply phase also walks `.claude/output/**/*.md` (763 files today), but that should be cheap by comparison.

**Possible directions:**
- Limit the patch-id index to the same `--since` window that `find_by_message()` uses, and fall back to full history only if nothing matches.
- Compute all patch-ids in one pipeline (`git log -p --since=... origin/main | git patch-id --stable`) instead of two process launches per commit.

**Acceptance:**
- Step 4 finishes in seconds on Windows for a typical rebase-merged PR.
- Remap correctness stays the same: patch-id match first, commit-message match as fallback, the ambiguous-prefix guard, and idempotent re-runs.
