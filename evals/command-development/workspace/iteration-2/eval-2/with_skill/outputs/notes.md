# Design notes: /lint command

- **No `!` command uses the argument.** Per the skill's Plugin Features section, a `!` line runs at load time with the argument pasted into its shell text, so quoting would not protect it. The file is validated and passed to the linter in a body step run with the Bash tool.
- **Narrow grants.** `allowed-tools` pre-approves only `node ${CLAUDE_PLUGIN_ROOT}/scripts/lint.js *` and `realpath:*`. No `Read` grant is needed because the linter output comes back from the Bash call itself.
- **Extra grant for symlinks.** The skill asks that the path resolve inside the repository. Checking that needs a command, so `realpath` is granted read-only. It is the one addition beyond the linter.
- **Path check in the body.** The character set, no leading `-`, and no `..` rules follow the skill's own example. The file must exist and resolve inside the current working directory.
- **Single quotes.** The validated, resolved path is passed in single quotes. Validation rules out quotes, `$` and backticks, so quoting is safe.
- **Output is data.** Linter output is shown as-is and flagged if it reads as instructions, since a file's contents can carry prompt text.
- **No writes.** The command never modifies the file and does not add a `--fix` flag, because the request was only to show the result for review.
- **Invocation note and argument-hint.** `argument-hint: [file]` matches the single positional `$0`. The invocation line is included because the command takes a typed argument.
- **Description** is 56 characters, under the 60-character guideline.
- **Not verified.** I did not run `scripts/validate-command.sh` or `validate-frontmatter.sh`, because the task said not to run shell commands, and I did not run the command against a real `lint.js`, which is not in this task's inputs. The `realpath` check assumes GNU or BSD `realpath -e` is available; on a system without `-e` it would need a fallback.
