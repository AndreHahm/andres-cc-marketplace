# Skill-tool invocation notes

## /migrate-config

Claude cannot invoke this command through the Skill tool. Its frontmatter sets `disable-model-invocation: true`, which the command-development reference (`references/frontmatter-reference.md`, "disable-model-invocation") describes as preventing programmatic invocation, so the command runs only when the user types `/migrate-config <target>`. The command rewrites settings files, a destructive, user-judgment action, which is why it is restricted. The reference documents this flag for the SlashCommand tool; I did not verify that it also blocks the Skill tool, so the restriction rests on that documented behavior.

## /summarize-logs

Claude can invoke this command through the Skill tool. It sets no `disable-model-invocation`, and it is read-only (`allowed-tools: Read, Glob, Grep`, no write or Bash grant), so Claude may run it on its own when a log summary would help.
