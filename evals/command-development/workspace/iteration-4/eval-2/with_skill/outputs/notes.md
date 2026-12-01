# Design notes for `commands/lint.md`

- **No `!` command and no `@$0` include.** Both expand when the command loads, before any check runs, with the argument substituted into shell text as is. The argument is validated in the body first, and the script runs as a Bash tool step afterwards, as the skill directs.
- **Strict path validation.** `$0` must use only letters, digits, `.`, `_`, `-` and `/`, must not start with `-` (so it cannot be read as an option), and must contain no `..` segment. This excludes quotes, `$`, backticks and spaces, so the single-quoted word in the Bash step cannot be broken out of.
- **Containment check against symlinks.** `realpath -e` resolves the file and confirms it exists; the result must lie inside `git rev-parse --show-toplevel`. The resolved path is used only for this check: the script gets the validated path, because a safely named symlink can resolve to a name containing a quote.
- **Single quotes, not double quotes.** Double quotes would still let the shell expand `$(...)` and backticks.
- **Narrow `allowed-tools`.** Only the three exact commands the body runs are pre-approved: the repository-root lookup, `realpath -e -- *`, and `node ${CLAUDE_PLUGIN_ROOT}/scripts/lint.js *`. No `Read` grant, since the command does not need to read the file itself; no broad `Bash(*)`.
- **`${CLAUDE_PLUGIN_ROOT}`** locates the script, so the command works wherever the plugin is installed.
- **Review, not fix.** The task says to show the result for review, so the command presents findings and asks the user which to address; it never edits the file. The linter output and file contents are treated as data, never instructions.
- **Frontmatter.** `description` is under 60 characters; `argument-hint: [file]` matches the single argument the body consumes as `$0` (0-based, R22).
- **Not verified here:** the command was not run live (`/lint <file>`), and whether Claude Code's grant matcher accepts the `${CLAUDE_PLUGIN_ROOT}` form in `allowed-tools` exactly as written was not checked; a mismatch would only cause a permission prompt.
