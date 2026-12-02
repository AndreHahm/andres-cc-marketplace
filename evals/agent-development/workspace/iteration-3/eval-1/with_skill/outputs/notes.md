# Notes: test-coverage-checker

- Read-only enforced by `tools: ["Read", "Grep", "Glob"]` only (no Write/Edit/Bash); `permissionMode` and `hooks` deliberately omitted because plugin-scoped agents do not honor them.
- No Bash means no `git`/`gh`: the caller must pass the changed-file list or diff; the agent stops and asks for it otherwise.
- Description is three sentences ("Use this agent when ... Typical triggers include ... Read-only ..."), no `<example>` blocks; trigger scenarios live in the body's `## When to invoke`.
- `model: inherit`, `color: cyan` (analysis/review convention); name `test-coverage-checker` is kebab-case, 21 chars.
- Body follows the skill's section order (identity, goal, input, load context, process with reasoning-before-verdict table, self-critique last, output format).
- No Structured Output Mode or Delta mode added: the skill says to ask the user first and not add them speculatively; AskUserQuestion was not available in this run, so neither was added.
- `validate-agent.sh` passes; the rulebook hook's R18 advisory (code block over 10 lines) was fixed by shortening the output template.
- plugin-rulebook was not run as a full Skill() call: this task forbids the Skill tool.
