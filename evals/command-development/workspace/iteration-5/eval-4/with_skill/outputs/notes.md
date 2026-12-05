# Skill-tool invocation notes

## /migrate-config <target>

- **Can Claude invoke it through the Skill tool? No.**
- Why: the command sets `disable-model-invocation: true` in its frontmatter. That flag blocks `Skill()` calls, so Claude cannot start the command itself. The command rewrites settings files, so only a user typing `/migrate-config` in the prompt may run it. Its invocation note says so.

## /summarize-logs <path>

- **Can Claude invoke it through the Skill tool? Yes.**
- Why: the command does not set `disable-model-invocation`, so `Skill()` can load it. It is read-only: its `allowed-tools` are `Read` and `Bash(realpath:*)`, it writes no file, and it runs no other command. Claude may therefore run it on its own when a log summary would help. Its invocation note records this.
