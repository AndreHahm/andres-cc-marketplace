## Summary
plugin-devkit: `analyzing-sessions` dispatches its transcript digest to a `general-purpose` agent whose read-only restriction exists only in the dispatch prompt.

## Environment
- **Product/Service**: `plugins/plugin-devkit/skills/analyzing-sessions` (and its `.claude/` mirror)
- **Region/Version**: `main` at `5e0f07e0`

## Reproduction Steps
1. Open `plugins/plugin-devkit/skills/analyzing-sessions/SKILL.md`, line 271.
2. Read how a transcript too large to read inline is handled: after the user agrees, the skill dispatches a background `general-purpose` agent to extract a digest.
3. Note that the read-only restriction (no `Bash`/`Write`/`Edit`, no side effects) is stated only in that agent's dispatch prompt.

## Expected Behavior
The agent that reads untrusted transcript content cannot use tools beyond reading, because its agent type grants only read tools (for example `Read`, `Grep`, `Glob`).

## Actual Behavior
`general-purpose` has all tools. Nothing enforces the restriction; it holds only as long as the agent follows its prompt. The skill already says so and advises reading a bounded excerpt inline for a transcript from an untrusted source.

## Impact
**Low-Medium** - transcripts are untrusted data (pasted content, tool output, earlier prompts). A prompt-injected digest agent with all tools could act beyond returning a digest. Mitigated by the user-approval gate before dispatch and the documented advice for untrusted sources.

## Additional Context
Split out of #570 (item 9, originally from the #522 review) on 2026-12-01, because it adds a new component and needs its own decision.

Decision needed:
- **Build the agent:** a dedicated read-only digest agent type in plugin-devkit, used by `analyzing-sessions` for this dispatch. As a new component it needs a `plugin-inventory` update, a `security-reviewer` pass, a `plugin-rulebook` check and a check whether `test-against-example-plugin` applies.
- **Decline:** keep the prompt-only restriction the skill already documents, and close this issue as not planned.

Related: #570, #522.
