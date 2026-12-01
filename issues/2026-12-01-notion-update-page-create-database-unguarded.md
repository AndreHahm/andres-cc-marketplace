## Summary
`notion-knowledge-management` pre-approves `notion-update-page` and `notion-create-database`, but no hook guards those two tools.

Follow-up split out of #252.

## Environment
- **Product/Service**: `plugins/workmanagement-kit/skills/notion-knowledge-management/SKILL.md` frontmatter
- **Region/Version**: branch `test/workmanagement-kit-full-pipeline` at `b0a956f9c`, checked 2026-12-01

## Reproduction Steps
1. Read `allowed-tools`: it includes `mcp__claude_ai_Notion__notion-update-page` and `mcp__claude_ai_Notion__notion-create-database`.
2. Read the skill's `PreToolUse` hook matcher: it covers only `notion-update-data-source` and `notion-move-pages`.

## Expected Behavior
Every pre-approved Notion write either passes a guard or prompts the user.

## Actual Behavior
Page updates and database creation run without a prompt and without a guard while the skill is active.

## Impact
**Medium** - unprompted writes to the user's Notion workspace are possible.

## Additional Context
Options:
- (a) Add a `PreToolUse` guard for the two tools. This is a new security-relevant gate, so `security-reviewer` must review it before it ships (`.claude/rules/require-security-review-before-new-gate.md`).
- (b) Drop the two tools from `allowed-tools` so each call prompts.
