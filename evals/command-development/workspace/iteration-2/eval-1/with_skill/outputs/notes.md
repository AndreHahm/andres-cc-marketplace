# Design notes: /deploy <environment>

- **Argument handling.** `$0` is validated in the body against a strict token pattern before anything else runs. There is no `!` command that takes the argument, and no `@` include built from it: both expand at load time, before any check. The config file is read with the Read tool after validation.
- **Environment names are not allowlisted.** The task names no fixed set of environments, so the check is a character-set rule, and the real gate is that `config/<environment>-deploy.json` must exist. If the plugin has a fixed set (e.g. dev, staging, prod), tighten step 1 to that list.
- **Tool grants.** `Read` is unscoped, as the skill's guidance recommends, since the config path is built from the argument. Bash is scoped to `deploy.sh` only. The deploy script is run with `bash`, matching the grant.
- **Confirmation and manual-only.** A deploy changes a live environment, so step 3 asks through AskUserQuestion before the script runs, and `disable-model-invocation: true` keeps Claude from starting a deploy on its own.
- **Assumption to confirm.** The command passes only the environment name to `scripts/deploy.sh`, assuming the script reads its own config. If the script needs the config path, change step 4 to pass it as a second, single-quoted, validated argument.
- **Not verified.** The skill's bundled `validate-command.sh` and `validate-frontmatter.sh` were not run, because this task forbids shell commands. The frontmatter was checked by hand: description is under 60 characters, `argument-hint` matches `$0`, and `allowed-tools` is narrow.
