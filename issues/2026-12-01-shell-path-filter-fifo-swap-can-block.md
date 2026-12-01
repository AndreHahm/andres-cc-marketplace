## Summary
git-kit's shell PATH filter can block forever when a git metadata file is swapped for a FIFO between its type check and its read

## Environment
- **Product/Service**: git-kit, `cross-model-review` (the Inputs-block PATH filter in `SKILL.md`) and `plugins/git-kit/scripts/git-review-path.sh` (`_rv_common`, `_rv_head`, `_rv_wt`, `_rv_read`)
- **Region/Version**: branch `fix/path-filter-root-slash-joins`, head `76d87795fde7de35fc8b85d12047c86a5caf3721`; found in PR #943 (Codex delta review, round 9)
- **Browser/OS**: any POSIX shell the filter runs in (bash in the helpers' strict mode, zsh); Windows Git Bash too

## Reproduction Steps
1. In a checkout, let the filter reach a metadata read: `.git` (a file), `HEAD`, `commondir`, or a `worktrees/*/gitdir` record.
2. Between the filter's `[ -f "$Q" ]` check and `_rv_read`'s `read ... < "$Q"`, replace that file with a FIFO (needs write access to the git directory).
3. The redirect's `open()` waits for a writer that never comes.

## Expected Behavior
The filter refuses a metadata file that is not a regular file when it is opened, without waiting, and fails closed (keeps no PATH entry), as the Python sibling `git_review_common._read_regular` does since PR #943 round 8 (non-blocking open, then `fstat` on the descriptor).

## Actual Behavior
The shell has no portable non-blocking open, so the check and the open are separate steps and the open can block. Round 8 considered the read-write redirect `<>`: verified in bash and zsh that it creates a missing file (it could write an empty record into git's metadata during a concurrent `git worktree prune`) and fails with "Permission denied" on a read-only file (it would refuse every read-only checkout), so it was not used. The residual is disclosed in `references/diff-mechanics-rationale.md`.

## Error Details
~~~
No error: the review chain hangs at the metadata read.
~~~

## Visual Evidence
N/A

## Impact
**Low** - A hang (denial of service of the review chain), not a PATH entry kept inside the repository. Exploiting it needs write access to the git directory, which already allows running code through git hooks.

## Additional Context
- Found in PR #943: https://github.com/AndreHahm/andres-cc-marketplace/pull/943
- Head SHA: `76d87795fde7de35fc8b85d12047c86a5caf3721`
- Source: CI "Codex delta review" job https://github.com/AndreHahm/andres-cc-marketplace/actions/runs/46593640765/job/142458532752 (job summary; no inline thread)
- Reviewers: `dependency-reviewer` (Major, blocking) and `plugin-rulebook-checker` (Minor, same defect)
- Filed instead of fixed in the PR at the maintainer's choice; options left: a watchdog read (a background subshell a timer kills, one extra process per read), zsh's `zsh/system` `sysopen -o nonblock` for zsh only, or accepting the disclosed residual.
- Related: #945 (Windows Git Bash verification of the same filter).
