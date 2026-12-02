# Notes

- Tools are an explicit least-privilege `["Read", "Grep", "Glob"]`: no Write/Edit, and no Bash (the skill bars Bash for read-only reviewers), so the caller must pass the changed-file list and diff; the agent stops if none is given.
- The description has three sentences ("Use this agent when ...", "Typical triggers include ...", a read-only scope sentence) and no `<example>` blocks; trigger scenarios sit in the body's `## When to invoke`.
- `model: inherit`, `color: cyan` (analysis/review); no `permissionMode` or `hooks`, since plugin agents do not honor them and containment comes from `tools` alone.
- The body follows the skill's section order (identity, goal, input, load context, process, output, when to invoke), uses a reasoning-before-verdict table, puts self-critique last, and adds a data-only boundary for PR content.
- Structured Output Mode and Delta mode were not added: the skill says to ask the user first and not add either speculatively, and AskUserQuestion was unavailable in this run.
- `validate-agent.sh` passes; the rulebook hook flagged ADVISORY R18 (the output-format code block is over 10 lines), which was left as is. The full `plugin-rulebook` skill was not run.
