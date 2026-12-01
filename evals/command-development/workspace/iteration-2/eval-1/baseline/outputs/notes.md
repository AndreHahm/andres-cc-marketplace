# Design notes: /deploy

- **Argument handling.** `$0` is validated in the body before anything uses it, and the
  check is a charset rule (letters, digits, `-`, `_`, no leading `-`), not a fixed list,
  because the task names no set of environments. The charset also rules out `/` and `.`,
  so the name cannot escape `config/`. Nothing is passed to a `!` command.
- **Config load.** The config is read with the Read tool using the validated name, not an
  `@` include built from the argument, since an `@` include expands before validation.
  `Read` is unscoped in `allowed-tools`, as the skill's examples recommend.
- **Script run.** `Bash` is granted only for `scripts/deploy.sh` via
  `${CLAUDE_PLUGIN_ROOT}`, and the environment is passed as one single-quoted value.
- **Confirmation.** The command asks through AskUserQuestion before deploying, because a
  deploy changes a live environment. This is my choice, not something the task asked for;
  drop step 3 if deploys should run without a prompt.
- **Not verified.** I assumed `scripts/deploy.sh` takes the environment as its only
  positional argument, and that `config/<env>-deploy.json` exists per environment. Neither
  is in the repo I checked. The bundled validators and plugin-rulebook were not run (this
  session was limited to file reads and writes, and no Skill calls were allowed).
