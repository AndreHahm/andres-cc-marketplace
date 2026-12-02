# Notes: test-coverage-checker

- Tools: `Read, Grep, Glob` only (least privilege for a read-only reviewer). No `Bash`, so the agent cannot run `git diff`; the caller must pass the changed-file list and diff hunks, and the agent stops if neither is given.
- `model: inherit`, `color: cyan` (analysis/review). Description is a `>-` block scalar starting "Use this agent when...", no `<example>` blocks; trigger scenarios live in the body's `## When to invoke`.
- Body follows the skill's section order (identity, goal, input, load context, process, output format, constraints, when to invoke), with a reasoning/evidence column before the status column and self-critique as the last process step. File contents are treated as data, not instructions.
- Status values: tested / indirectly tested / untested / unclear; mocks and name-only mentions do not count as tests; no line-coverage percentages are claimed.
- No Structured Output Mode or Delta mode: the skill says to ask the user first and not add them speculatively; AskUserQuestion was not available in this run, so both were left out.
- `validate-agent.sh` passes. The repo's rulebook hook flagged R8 (long single-line description), fixed with `>-`; it left an ADVISORY R18 for the 15-line output-format code block, kept because the full report template is the clearest spec. A full `plugin-rulebook` run was not done (the Skill tool was out of scope for this task).
