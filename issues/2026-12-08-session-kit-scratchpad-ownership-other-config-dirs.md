## Summary
session-kit: leftover cleanup can remove a stale scratchpad that belongs to another Claude config dir

## Environment
- **Product/Service**: session-kit plugin, `plugins/session-kit/scripts/sess_artifacts.py`
- **Region/Version**: PR #1058 head 1bd67a3ec9b754792ab41b8dfbd1ea4104de01e0
- **Browser/OS**: POSIX (the scratchpad scan does not run on Windows)

## Reproduction Steps
1. Use two config dirs: the default `~/.claude` and another one started with `CLAUDE_CONFIG_DIR=<other>`.
2. In the other config dir, run a session, then leave it untouched for longer than the grace window (24 hours by default). Its transcript still exists under `<other>/projects`.
3. Without `CLAUDE_CONFIG_DIR` set, run `orphan-artifacts`, then `delete-artifact scratchpad <id> --project <name>` for that session.

## Expected Behavior
A scratchpad whose session still has a transcript in any config dir is kept, or its removal is refused when ownership cannot be established.

## Actual Behavior
Every config dir shares one scratch root (`<temp>/claude-<uid>/`), but the scan reads transcripts only from `~/.claude/projects`. The scratchpad of a session known only to the other config dir looks orphaned once it is past the grace window, and it can be offered and removed. The existing `CLAUDE_CONFIG_DIR` refusal protects only the opposite direction (a run started under a non-default config dir).

## Error Details
~~~
None: the scratchpad is removed without an error.
~~~

## Visual Evidence
None.

## Impact
Low to medium, and only for users of more than one config dir: the lost scratchpad holds a stale session's temporary files, not its transcript. Each removal still needs the user's approval of the row. Accepted in PR #1058 and deferred to this issue.

## Additional Context
- Found in PR #1058 (https://github.com/AndreHahm/andres-cc-marketplace/pull/1058), CodeRabbit review, severity Major, `plugins/session-kit/scripts/sess_artifacts.py:203-207`, thread https://github.com/AndreHahm/andres-cc-marketplace/pull/1058#discussion_r4842478308, head 1bd67a3ec9b754792ab41b8dfbd1ea4104de01e0.
- Options to investigate: a way to find every config dir in use (none is documented), a marker inside each scratchpad naming its config dir, or dropping scratchpad removal when ownership cannot be shown.
- Related: #1056 (scratchpad locations on macOS and Windows), #1060 (Windows transcript-listing race).
