# plugin-devkit: check whether a user's /skill-name fires a PreToolUse hook on the Skill tool

## Summary
The usage-tracking example in `pdk-design-patterns.md` counts skill use with a PreToolUse hook on the `Skill` tool. Nobody has checked whether a skill the user starts by typing `/skill-name` goes through that tool, so the example may miss every user-started run.

## Environment
- **Product/Service**: plugin-devkit, `plugins/plugin-devkit/references/pdk-design-patterns.md` ("Usage Tracking", around line 505)
- **Region/Version**: current `main`; split out of #570 (issuecomment-7408307867, from PR #1010)

## Reproduction Steps
1. Register the example's PreToolUse hook (matcher `Skill`) that appends to `usage.jsonl`.
2. Start a skill by typing `/skill-name`.
3. Let the model start the same skill on its own.
4. Compare the log lines for the two runs.

## Expected Behavior
The example says exactly which kinds of skill runs it records.

## Actual Behavior
Not checked yet. The example ends with "records which skill ran and when, but not how it was invoked," which suggests it catches every run. That only holds if a typed `/skill-name` also goes through the `Skill` tool.

## Impact
**Low**: a documentation example could undercount skill use. Nothing that ships is broken.

## Additional Context
- Check this live or against the official Claude Code hooks documentation.
- If a typed `/skill-name` skips the `Skill` tool, consider whether the `UserPromptExpansion` or `UserPromptSubmit` event catches it, and document that as the second source.
- Update `hook-development`'s guidance too, if it makes the same claim.
