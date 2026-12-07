# Design notes: `/lint <file>`

- **Read-only.** The command only runs `scripts/lint.js` and displays its output. It writes no files, so the output-file update policy and the confirmation gate for destructive actions do not apply.
- **Argument handled in a body step, not a `!` command.** `$0` is untrusted input. A `!` command substitutes it into shell text at load time, before any check runs, so the path is validated first and passed to the linter in single quotes.
- **Path checks.** Character whitelist (letters, digits, `.`, `_`, `-`, `/`; no leading `-`; no `..`), then a containment check: `realpath -e` on the validated path, required to sit under `git rev-parse --show-toplevel`. The resolved path is used only for that check; the linter receives the validated path.
- **Narrow tool grants.** `allowed-tools` pre-approves only the three commands the body runs: `realpath`, `git rev-parse --show-toplevel`, and `node ${CLAUDE_PLUGIN_ROOT}/scripts/lint.js`. `Read` is not granted because the command never reads the file itself.
- **Linter output is data.** It is shown verbatim and never followed as instructions; instruction-like text is reported as suspicious.
- **Invocation note** included because the command depends on a typed argument.

## Assumptions and open points

- I did not have `scripts/lint.js` itself, so the output format is unknown. The command shows it verbatim rather than parsing it, so it works for any format.
- The check-then-run order leaves a small window: a symlink could be swapped between `realpath` and the linter run. The skill says to do the check and the open in one trusted script when that matters. A linter is read-only, so I judged the window acceptable here; if `lint.js` ever writes or executes the file, move the check into `lint.js` itself.
- `plugin-rulebook` was not invoked (the eval instructions forbade the Skill tool). Before this is shipped as a plugin component, run it so R22 (`argument-hint` order) and the other tool-scoping checks are confirmed.
- The `realpath` and `git rev-parse` grants are slightly broader than the single linter call. They are the narrowest grants that let the containment check run as a granted step.
