# Notes

- Tools are `["Read", "Grep", "Glob"]` only (least privilege): no Write/Edit/Bash, so the agent is read-only by its tool list, not by `permissionMode`, which plugin agents do not honor.
- Without Bash it cannot run git/gh, so the caller must pass the changed-file list or diff; the agent stops if neither is given.
- `model: inherit`, `color: cyan` (analysis/review); the description is in `>-` form with trigger phrases, and the scenarios sit in the body's `## When to invoke`.
- The body follows the skill's section order: role, goal, input (with a data-only boundary against instructions in PR content), load context, process ending in self-critique, fixed output tables (reasoning before verdict), and When to invoke.
- No Structured Output Mode was added. The skill says to ask the user about it, but this run could not ask. `validate-agent.sh` passes; the rulebook hook leaves one ADVISORY (R18: the output-format code block is longer than 10 lines), kept because the template is needed. The full `plugin-rulebook` skill was not run, because this task forbids the Skill tool.
