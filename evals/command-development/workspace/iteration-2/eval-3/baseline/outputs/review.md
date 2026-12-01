# Review of the draft build-env command

Reviewed against `plugins/plugin-devkit/skills/command-development/SKILL.md` (Dynamic Arguments, File References, Bash Execution, Plugin Features, Quality gates) and `references/plugin-features-reference.md` (Validation Patterns, Pattern 4). The skill's `scripts/` validators were not run (no shell commands were allowed for this task).

## Problems found

1. **Argument substituted into a `!` command (security).** The validation line `` !`echo "$0" | grep ...` `` and the build line `` !`bash ... build.sh $0` `` both place `$0` into shell text as-is. A quote or `$(...)` in the argument is executed. The skill forbids passing a command argument to a `!` command, because quoting does not protect it. Fix: no `!` command takes `$0`. Validation happens in the body, and the build runs as a Bash tool step with the validated value in single quotes.

2. **The validation does not gate the build.** `!` commands run when the command loads, before Claude reads anything. The build `!` therefore runs even when `$0` is invalid. The body's "If the validation passed:" is read only after the build has already executed. Fix: move the build into a numbered body step that runs only after the validation step passes.

3. **`@` include built from an argument.** `@${CLAUDE_PLUGIN_ROOT}/config/$0.json` expands when the command loads, before any check, so an argument such as `../x` reads an arbitrary file. Fix: validate first, then read the fixed path `${CLAUDE_PLUGIN_ROOT}/config/<environment>.json` with the Read tool, treating its contents as data.

4. **No failure path.** "If the validation passed:" has no matching instruction for an invalid value. Claude had only an `INVALID` sentinel string to interpret. Fix: an explicit "otherwise stop and report" with the allowed values, and "do not run any later step".

5. **Validation in a `!` command is the wrong mechanism.** The skill's Validation Patterns say to validate in the body, not with `echo ... | grep` in a `!` command. Fix: plain-language validation of the exact allowed set (`dev`, `staging`, `prod`).

6. **Stale grant `Bash(echo:*)`.** It existed only to run the validation `!` command, which is removed. Fix: dropped from `allowed-tools`.

7. **`allowed-tools` now matches what the body uses.** `Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/build.sh:*)` covers the build step and `Read` covers the configuration step. Both are kept. The `:*` form follows the skill's own examples; I did not narrow it further.

8. **Missing invocation note.** The command is multi-step and takes a typed argument, which the Quality gates require to carry an invocation note. Fix: added `> **Invocation:** Run as /build-env <environment> ...`.

9. **Vague report step (minor).** "Report the build status" does not say what to report. Fix: the report step names the exit status and the output.

## Checked and left unchanged

- `argument-hint: [environment]` matches the single argument, consumed as `$0` (R22 position check passes).
- `description: Build for an environment` is under 60 characters and starts with a verb. It is somewhat generic, but changing it was not needed for a defect, so I left it.
- The draft's frontmatter placement, blank-line layout and the body-as-directives style were already correct.
- No `model`, `disable-model-invocation`, or destructive-action confirmation was needed: the build is not destructive, and the skill does not require a model override.
