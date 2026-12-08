## Summary
session-kit: investigate and test the Windows transcript-listing race in leftover cleanup

## Environment
- **Product/Service**: session-kit plugin, `plugins/session-kit/scripts/sess_artifacts.py`
- **Region/Version**: PR #1058 head 059aa9c675e97ceecab6755d7777fe94428ddcee
- **Browser/OS**: Windows (any filesystem without `O_NOFOLLOW` and descriptor-based `os.listdir`)

## Reproduction Steps
1. On Windows, run the leftover scan (`orphan-artifacts`) or a removal (`delete-artifact`, `delete-session --delete-artifacts`).
2. Between `_list_dir_nofollow`'s path listing and its re-check, swap a project folder in `~/.claude/projects` for another folder (for example a junction to an empty one), then swap it back.
3. Observe that the listing of the swapped-in folder is used.

## Expected Behavior
The transcript scan lists exactly the project folder it checked, or refuses, so no live session's transcripts are left out.

## Actual Behavior
On platforms without descriptor-based listing, `_list_dir_nofollow` lists by path and checks the folder's identity again afterwards. A swap and a swap back between the two checks is not detected, so that project's transcripts can be omitted and its sessions' leftovers could look orphaned. The module docstring discloses this; on POSIX the listing is bound to the checked folder through a no-follow descriptor. The swap needs the user's own write access to `~/.claude/projects`.

## Error Details
~~~
None: the race produces no error, which is the problem.
~~~

## Visual Evidence
None.

## Impact
Low: needs a same-user actor timing two swaps; the 24-hour grace window and the re-check before each removal still apply. Accepted in PR #1058 as a residual risk.

## Additional Context
- Found in PR #1058 (https://github.com/AndreHahm/andres-cc-marketplace/pull/1058), Codex delta review round 4, reviewer `security-reviewer`, severity Major, rule `filesystem-safety`, `plugins/session-kit/scripts/sess_artifacts.py:191`, head 059aa9c675e97ceecab6755d7777fe94428ddcee. The finding came from the CI check's output, so it has no review thread.
- To do: test the current behavior on a real Windows machine (NTFS and, if possible, a network share, where `st_ino` may be 0 and the scan refuses), and look for a handle-based way to pin the folder (for example opening the directory with `FILE_FLAG_OPEN_REPARSE_POINT` and enumerating through that handle). If no such way exists in the standard library, decide whether Windows should refuse leftover cleanup instead.
- Related: #1056 (scratchpad locations on macOS and Windows).
