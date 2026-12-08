## Summary
session-kit's leftover cleanup finds Claude Code's session scratchpad only on Linux; the macOS location is unconfirmed and Windows is skipped

## Environment
- **Product/Service**: session-kit (`plugins/session-kit/scripts/sess_artifacts.py`, `default_scratch_root()`)
- **Region/Version**: branch `feat/session-kit-artifact-cleanup`
- **Browser/OS**: macOS and Windows (Linux verified)

## Reproduction Steps
1. On macOS or Windows, leave a session scratchpad behind (delete a session's transcript while its scratchpad remains).
2. Run `python3 plugins/session-kit/scripts/session_store.py orphan-artifacts`.
3. Read the `scratch_root` and `notes` fields of the output.

## Expected Behavior
The scan looks in the folder where Claude Code actually writes session scratchpads (the docs describe `<temp>/claude-<uid>/<project>/<session-id>/scratchpad/`) on every platform, and lists the orphaned scratchpad.

## Actual Behavior
- **Linux:** works; the root is `/tmp/claude-<uid>`.
- **macOS:** the root is `tempfile.gettempdir()/claude-<uid>`, and `gettempdir()` follows `TMPDIR` (`/var/folders/...`). It is not verified that Claude Code uses the same base there. If it does not, the scan finds nothing.
- **Windows:** there is no `os.getuid`, so `default_scratch_root()` returns `None`; the scratchpad kind is skipped and a `notes` entry says so.

Both cases fail safe: nothing is deleted by mistake, the scratchpad leftovers are just not found.

## Error Details
~~~
notes: ["scratchpad not checked: no numeric user ID on this platform"]   (Windows)
~~~

## Visual Evidence
None.

## Impact
**Low** - the feature works on Linux and fails safe elsewhere; scratchpad leftovers stay on disk on macOS (possibly) and Windows (always) until the OS clears its temp folder.

## Additional Context
Ask:
1. Confirm the real scratchpad path Claude Code uses on macOS and Windows.
2. Adjust `default_scratch_root()` so both are covered, keeping the checks on the shared temp folder (owned by the current user, not writable by others, never a symlink).
3. Add tests for both platforms' path resolution.

Related: #643 (other skills' scratchpad write grants assume the Linux `/tmp` layout), the same platform question for a different component.
