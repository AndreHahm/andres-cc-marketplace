## Summary
Verify git-kit's checkout-containment checks (the shell PATH filter and its Python sibling) on Windows Git Bash after PR #943

## Environment
- **Product/Service**: git-kit, `cross-model-review` (the Inputs-block PATH filter in `SKILL.md`, `plugins/git-kit/scripts/git-review-path.sh`) and `plugins/git-kit/scripts/git_review_common.py` (`checkout_root`, `common_git_dir`, `inside`, `tool`)
- **Region/Version**: branch `fix/path-filter-root-slash-joins`, found in PR #943 (review round 1)
- **Browser/OS**: Windows with Git Bash (MSYS bash); also zsh where the chain may run

## Reproduction Steps
Run these on a Windows machine with Git Bash, from a checkout of the PR #943 head:

1. Run `tests/marketplace_ci/test_git_review_scope_script.py -k path_filter` and `tests/marketplace_ci/test_git_review_codex_kit.py` with `-rs`, and list which tests skip on Windows (most PATH-filter tests are marked POSIX-only: symlinks, strace, bwrap, a colon or a carriage return in a file name).
2. Run the skill's Preflight in a normal Git Bash session from the main checkout and from a linked worktree, and record `PATH_FILTERED` and `FILTERED_PATH`.
3. With Process Monitor running, repeat step 2 and filter for paths starting with `\\` (UNC): no join may produce a `//` lookup, and a folder that can be `/` must not become `//name`.
4. Make a linked worktree whose `.git` file holds a drive path (`gitdir: C:/...`), and one with a relative `gitdir:`; confirm the checkout and the main checkout are recognized and that `cd -P`/`pwd -P` canonicalization of the common git directory (now `/c/...`) still matches PATH entries spelled in the same form.
5. Write a `.git` file with a CRLF ending (as a Windows tool might) and confirm the chain stops with the "no PATH entry outside the repository (a broken .git above them drops them too)" message (see #915).
6. Put a harmless `git.exe` link chain in a PATH folder outside the checkout; confirm the `.exe` name is checked and the 32-link bound behaves as documented.
7. From a folder below a stray `.git` file that names a folder without `HEAD`, run `git-review-codex-kit.py locate`; confirm `checkout_root` returns the drive root (`C:\`) and that a program in the real checkout is refused.

## Expected Behavior
- Every PATH entry inside the checkout, the main checkout or the common git directory is dropped; entries outside are kept.
- No `\\server\share`-style lookup happens during the filter.
- A `.git` git would not accept (including a CRLF `.git` file) fails closed: the chain stops, nothing planted runs.
- The Python helper refuses a program inside the checkout from below a stray invalid `.git`.

## Actual Behavior
Unknown on Windows. CI's informational "Review helpers on Windows Git Bash" job runs `test_git_review_scope_script.py` on a Windows runner and passed on PR #943's head 00d9f81c, but most PATH-filter tests in it skip on Windows, and `test_git_review_codex_kit.py` does not run there at all. Every check above was verified on Linux only.

## Error Details
~~~
N/A (not yet run)
~~~

## Visual Evidence
N/A

## Impact
**Medium** - The filter is a security gate: a Windows-only gap (a UNC lookup, a drive-path gitdir misread, an `.exe` link not followed) could let a program planted in the repository under review run, or stop every review on Windows. Failures so far are expected to be fail-closed, but that is unverified.

## Additional Context
- Found in PR #943 (review round 1 triage); the user asked for this issue when approving the round-1 fixes.
- Related: #877 (Windows verification of the Codex launcher; its steps 1 and 4 overlap), #915 (CRLF `.git` file stops the chain; PR #943 keeps that fail-closed behavior and documents it).
- Linux-only constructs to watch: the tests use `strace`, `bwrap`, symlinks and file names with `:` or a carriage return.
