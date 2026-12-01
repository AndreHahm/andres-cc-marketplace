## Summary
Check every Windows-related change PR #943 made to git-kit's PATH filter and checkout checks on a real Windows machine (Git Bash and native Python)

## Environment
- **Product/Service**: git-kit, `cross-model-review` (the Inputs-block PATH filter in `SKILL.md`, `plugins/git-kit/scripts/git-review-path.sh`) and `plugins/git-kit/scripts/git_review_common.py`
- **Region/Version**: PR #943, branch `fix/path-filter-root-slash-joins`, head `c92b6e922` plus the round-10 commit
- **Browser/OS**: Windows with Git for Windows (Git Bash, MSYS bash), native Windows Python; zsh where available

## Reproduction Steps
On a Windows machine, from a checkout of the PR head, check each change below (CI's "Review helpers on Windows Git Bash" job is informational, runs only `test_git_review_scope_script.py`, and skips most PATH-filter tests there; `test_git_review_codex_kit.py` does not run on Windows at all):

1. **Drive-letter worktree records (rounds 8-10).** `git worktree add` a worktree, delete its `.git`, put a folder inside it on PATH, and run the filter. git writes the record as `C:/...`; the shell converts it with `/usr/bin/cygpath -u`, resolves it with `cd -P`, and fails closed when the worktree folder exists without its `.git`. In CI the entry was still kept, although a probe showed `cygpath` gives `/c/...` and `-ef` matches: `_rv_wt` appears never to take the drive-letter branch for git's record. Run `test_the_skill_path_filter_drops_a_registered_worktree_whose_git_file_is_gone` and read its `issue #945 trace` warning (an xtrace of `_rv_wt` on git's own record).
2. **`cygpath` itself (round 8).** Confirm `[ -x /usr/bin/cygpath ]` is true under Git Bash (the file is `cygpath.exe`), and that a failed conversion keeps no PATH entry.
3. **Drive-root checkouts in Python (round 9).** With a real checkout at a drive root (for example a `subst` drive), confirm `checkout_root`/`inside`/`tool` treat only that drive as inside, and that a program on another drive is still found; confirm the fail-closed fallback (`EVERY_PATH`) still refuses every path on every drive.
4. **Non-blocking metadata reads in Python (round 8).** `_read_regular` uses `getattr(os, "O_NONBLOCK"/"O_NOCTTY"/"O_BINARY", 0)`; confirm `HEAD`, `.git`, `commondir` and worktree records still read correctly on Windows, and that a folder or other non-regular file is refused.
5. **`commondir` that is not a regular file (round 8).** A `commondir` that is a folder fails closed in Python and in the shell.
6. **CRLF records (rounds 5-7).** Records written by Windows tools end in CRLF; confirm both the shell and Python trim them and still match.
7. **Drive-relative and backslash records (rounds 3-5).** `D:wt\.git` is refused; `C:\x\wt\.git` is split on its last separator.
8. **Grants (rounds 9-10).** Run the skill once in Claude Code on Windows and note which commands prompt now that `grep`, `echo` and `printf` have no grant, `mktemp` is granted only as `mktemp -d`, and `cygpath` only as `cygpath -u`.

## Expected Behavior
Every PATH entry inside the checkout, the main checkout, the common git directory or a recorded worktree is dropped; entries outside are kept; anything that cannot be compared fails closed; no step hangs or crashes.

## Actual Behavior
Step 1 fails in CI (the stale record's entry is kept); the rest is unverified on Windows. Every check was run on Linux only, apart from the informational job.

## Error Details
~~~
CI run 46598046398, job 142472039348 (round 10):
assert ['1', '/c/.../outside:/c/.../wt-absolute/bin'] == ['1', '']
probe: cygpath=/c/.../wt-absolute, resolved=/c/.../wt-absolute, ef-converted=yes, ef-resolved=yes
~~~

## Visual Evidence
N/A

## Impact
**Medium** - The filter is a security gate. On Windows Git Bash a worktree whose `.git` is gone may still have its folders kept on PATH, so a program planted there could run during a review; the other changes are unverified there.

## Additional Context
- Found in PR #943: https://github.com/AndreHahm/andres-cc-marketplace/pull/943 (rounds 8-10); the maintainer asked for this issue.
- Extends #945 (Windows verification after round 1), which this does not close.
- Related: #952 (shell FIFO race), #877 (Windows verification of the Codex launcher).
