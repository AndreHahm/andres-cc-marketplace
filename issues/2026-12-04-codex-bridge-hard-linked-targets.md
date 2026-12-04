## Summary
codex-review-bridge accepts a hard-linked target and checks targets before Codex reads them

## Environment
- **Product/Service**: codex-kit, `codex-review-bridge` (`plugins/codex-kit/skills/codex-review-bridge/scripts/bridge-invoke.mjs`)
- **Region/Version**: main at the time of PR #1005
- **Browser/OS**: any; hard links exist on NTFS and POSIX file systems

## Reproduction Steps
1. Inside a repository, create a hard link to a file outside the repository (for example `ln /outside/file repo/notes.md`).
2. Dispatch the bridge with `--target-paths notes.md` under the `read-only` execution profile.
3. The containment check resolves the path with `realpath`, sees a regular file inside the repository root and passes it.

## Expected Behavior
A target that shares its content with a file outside the repository is refused, and the file Codex reads is the
one the bridge checked.

## Actual Behavior
`realpath` reveals symlinks but not hard links, so a hard-linked target passes. The bridge checks each target
once and Codex opens it later by path, so a file replaced between the check and the read is not re-checked.
The read-only sandbox limits writes, not reads.

## Error Details
~~~
None: the dispatch succeeds.
~~~

## Visual Evidence
None.

## Impact
Low. Exploiting it needs write access to the working tree, which already compromises the machine, so this is
defence in depth. workmanagement-kit's caller (`wmgt_bridge_caller.py`) now refuses hard-linked evidence on
its side; other bridge callers are not covered.

## Additional Context
Found in PR #1005 (https://github.com/AndreHahm/andres-cc-marketplace/pull/1005), head 4f4e3a27f4d11232b03c5de54776f5e8d5c96b14,
by the CI Codex delta review (plugin-validator pass), severity Major, on
`plugins/workmanagement-kit/scripts/wmgt_bridge_caller.py:433` (fingerprint `1f3017a95d3f6cdcf0fe9d967d8571cb`).
The finding has no inline thread; it is in that run's job summary. The caller-side half was fixed in
33b1a7159; this issue tracks the bridge-side half, which is outside that PR's scope (codex-kit).
Possible fix: refuse a target whose link count is above one, and hash or snapshot each target at check time
so a later swap is detected.
