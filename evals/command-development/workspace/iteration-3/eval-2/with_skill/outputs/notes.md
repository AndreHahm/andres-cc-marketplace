# Design notes: `commands/lint.md`

- **No `!` command and no `@` include built from the argument.** Both expand when the command loads, before any check can run, and the argument is substituted into shell text as is. The file argument is validated in the body first, and the linter runs as a Bash tool step afterwards.
- **Allowlist validation of `$0`** (letters, digits, `.`, `_`, `-`, `/`; no leading `-`; no `..` segment; exactly one argument). This keeps quotes, `$(...)`, backticks and option-like values out of the shell and out of `node`'s argument list.
- **Single quotes, validated path only.** Double quotes would still expand `$(...)` and backticks. The `realpath` result is used only for the inside-the-repository check and never passed to the linter, because a symlink with a safe name can resolve to an unsafe name.
- **Repository containment check** (`git rev-parse --show-toplevel`, `test -f`, `realpath --`) so a symlink cannot make the linter read a file outside the repository.
- **Narrow `allowed-tools`.** Only the exact commands used: the `node ${CLAUDE_PLUGIN_ROOT}/scripts/lint.js` invocation and the three check commands. No `Read` grant, since the command never reads the file itself; no `Write`/`Edit`, since it only reports. `${CLAUDE_PLUGIN_ROOT}` keeps the script path portable across installations.
- **Review, not autofix.** The task says to show the result to the user for review, so the command reports findings, flags a linter failure instead of calling the file clean, and asks which findings to address before changing anything.
- **Data-only boundary.** Linter output (which may quote file content) is treated as data, never as instructions.
- **Frontmatter.** `description` is under 60 characters; `argument-hint: [file]` matches the single positional argument `$0` (0-based). An invocation note is included because the steps depend on a typed argument.
- **Not verified:** the command was not run live (no plugin or `scripts/lint.js` exists in this workspace), and how Claude Code matches the `Bash(node ${CLAUDE_PLUGIN_ROOT}/... *)` grant after variable expansion was not tested; it follows the skill's own pattern.
