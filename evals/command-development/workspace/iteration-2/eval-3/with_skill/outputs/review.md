# Review of draft `build-env.md`

Skill applied: command-development (plugins/plugin-devkit/skills/command-development/SKILL.md, with references/plugin-features-reference.md, references/frontmatter-reference.md, references/testing-strategies.md and examples/plugin-commands.md, example 9).

## Problems found and fixes

1. **Argument passed into a `!` command (validation).** The first line is `` !`echo "$0" | grep -E ... || echo "INVALID"` ``. A `!` command runs when the command loads, and `$0` is substituted into its shell text as is, so the raw argument reaches the shell unchecked (for example `prod; ...` or `$(...)`). SKILL.md says never to pass a command argument to a `!` command. **Fix:** removed the `!` validation. Validation is now Step 1 in the body, before anything uses the argument.

2. **Validation does not gate anything.** `!` commands and `@` includes all run at load time, before Claude reads the body. The build `!` command and the config `@` include therefore run even when the value is invalid. The "If the validation passed:" line is prose that Claude only reads after those commands have already run, so an invalid environment still triggers a build. **Fix:** every argument-dependent step now runs in the body, after Step 1 stops on invalid input.

3. **Argument in the `@` include.** `@${CLAUDE_PLUGIN_ROOT}/config/$0.json` expands at load, before any check, and an unvalidated `$0` (for example one containing `../`) is used as a path. **Fix:** replaced with a Read-tool step that uses the validated enum value (Step 2).

4. **Argument in the `!` build command.** `` !`bash ${CLAUDE_PLUGIN_ROOT}/scripts/build.sh $0` `` substitutes the raw argument into shell text at load time. **Fix:** replaced with a Bash-tool step (Step 3) that passes the validated value in single quotes.

5. **Unused grant `Bash(echo:*)`.** Only the removed validation used `echo`. **Fix:** removed from `allowed-tools`. The grant is now `Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/build.sh:*)` and `Read`, which are the only tools the body uses.

6. **No handling of a missing or invalid argument.** The draft never says what happens when `$0` is empty or not one of the three values. **Fix:** Step 1 stops and reports the allowed values, and does nothing else.

7. **Missing invocation note.** SKILL.md's quality gates require a multi-step command that depends on typed arguments to say how it is run. **Fix:** added `> **Invocation:** Run as /build-env <environment> in the Claude Code prompt.`

8. **Argument-hint does not state accepted values.** `[environment]` does not tell the user which values are valid, and the validation rule lives only in the body. **Fix:** changed to `[dev|staging|prod]`, the pattern the reference uses (frontmatter-reference.md, Pattern 4). The hint still matches `$0`, the first argument (R22 order).

9. **Missing failure path for the build.** The draft ends with "Report the build status." with no instruction about what to report on failure. **Fix:** the report step now names the exit status and any errors from Step 3.

## Considered and not changed

- **Description** `Build for an environment` is under 60 characters and accurate, so it was kept.
- **`Bash(bash ${CLAUDE_PLUGIN_ROOT}/scripts/build.sh:*)` wildcard.** The `:*` form still allows any arguments to `build.sh`. It was kept because the body passes only one of three validated literals, and the reference's examples use the same form. Narrowing to three exact grants would be stricter, but the exact-match grant form is not documented in the reference, so I did not rely on it.
- **`Read` is unscoped.** The reference documents no path-scoped form for `Read`, so it was kept as the bare tool name.
- **No confirmation for `prod`.** SKILL.md requires confirmation only for destructive operations. A build is not one, so no prompt was added.
- **Output-file update policy.** The draft does not say whether the build writes output files, and the script is not in the repository. This is unverified and was left alone.

## Not verified

No live invocation was run. The fixed command was checked against SKILL.md's rules and the reference examples by reading, not by running `/build-env`. The scripts `build.sh` and `config/*.json` were not present to check.
