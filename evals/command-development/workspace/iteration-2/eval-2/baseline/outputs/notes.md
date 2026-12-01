# Design notes for /lint

- **Argument handled in body steps, not `!`.** The skill (SKILL.md, Plugin Features; examples/plugin-commands.md #1) says a `!` command runs at load time with the argument substituted as-is, so validation cannot protect it. The file path is therefore validated in step 1 and only then used by the Bash tool.
- **Scoped grants.** `allowed-tools` pre-approves only `node ${CLAUDE_PLUGIN_ROOT}/scripts/lint.js *` and `realpath:*`. No `Read` grant is added: the Read in step 1 is a normal tool call, and `Read` is unscoped if pre-approved, so it is left to the normal permission settings.
- **Path restrictions.** Letters, digits, `.`, `_`, `-`, `/`; no leading `-`; no `..`. Passed in single quotes, since double quotes still expand `$(...)` and backticks.
- **Symlink check.** `realpath -e` resolves the path and the command checks it is still under the repository root. This needed the extra `realpath` grant; I chose that over skipping the check because a symlink could otherwise lead the linter outside the repo.
- **Report, don't fix.** The task says "show the result for review", so the command never edits the linted file. It states that explicitly, which also documents that it writes no files (the output-file policy in SKILL.md).
- **Invocation note.** The command takes an argument and is multi-step, so it includes the `> **Invocation:**` line the quality gates require.
- **Frontmatter.** `description` is 57 characters (under the ~60 limit). `argument-hint: [file]` matches `$0`, the only argument. No `model` override: the linting is mechanical, but the command reports output to the user, so the conversation default is kept.
- **Not verified live.** I did not run `/lint`; the file was checked against the skill's guidance by reading, not by invoking the command.
