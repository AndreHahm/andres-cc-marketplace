# Design notes for commands/lint.md

- **Argument handling.** `$0` is validated in the body, never in a `!` command, because a `!` command runs at load time with the argument spliced into its shell text. The path rule is the skill's: letters, digits, `.`, `_`, `-`, `/`; no leading `-`; no `..`.
- **Containment.** `realpath -e` plus `git rev-parse --show-toplevel` checks that the resolved file sits inside the repository, so a symlink cannot point the linter outside it. The validated path, not the resolved one, is what gets passed on.
- **Scoped grants.** `allowed-tools` pre-approves only `node ${CLAUDE_PLUGIN_ROOT}/scripts/lint.js *`, `realpath -e -- *` and `git rev-parse --show-toplevel`. No `Read` grant: the linter reads the file itself, so the command has no need to read it.
- **No `disable-model-invocation`, no `model` override.** The command is read-only and cheap, so it can run with the caller's model and remain available to the Skill tool.
- **Output is shown, not acted on.** The linter output is shown verbatim, treated as data, and no fixes are applied, matching the request to show results for review.
- **Assumption.** The plugin's `scripts/lint.js` is assumed to take a file path as its argument and print results to stdout. I did not verify this against a real script; the command should be re-checked once that script's interface is known.
- **Checks run.** Not run here; the bundled `validate-command.sh` and `validate-frontmatter.sh` are the intended mechanical checks.
