# db-query-analyst: how the read-only requirement is enforced

This agent ships in a plugin's `agents/` directory. For plugin-scoped agents Claude Code does **not**
honor the `hooks`, `permissionMode` or `mcpServers` frontmatter fields, so the usual project-level
pattern (a `PreToolUse` hook that greps `Bash` commands for `INSERT`/`UPDATE`/... ) would silently do
nothing here. The agent therefore declares none of those fields, and enforcement is layered as follows,
strongest first.

1. **Database credential (the real control, deployer's job).** Connect as a PostgreSQL role that only
   has `CONNECT`, `USAGE` on the schemas and `SELECT` on the tables, ideally with
   `ALTER ROLE analyst_ro SET default_transaction_read_only = on;` or against a read replica. This is
   the only layer that holds even if the model misbehaves. Set it up through `PGSERVICE`/`~/.pgpass` or
   `PG*` environment variables; the agent never handles passwords.
2. **Server-side session setting.** The system prompt requires every call to be run with
   `PGOPTIONS='-c default_transaction_read_only=on ...'`, so PostgreSQL itself rejects writes and DDL
   in that session, plus `-X` so no `.psqlrc` runs first and a `statement_timeout` to bound load. This
   is strong when followed, but it is set by the command the agent writes, so a model that ignored its
   instructions could omit it or `SET` it off. It is not a substitute for layer 1.
3. **Tool scoping.** `tools: ["Bash"]` only: no `Write`, `Edit`, `Agent` or other tools. `Bash` is
   needed to run `psql`; an agent's `tools` field has no `Bash(psql:*)` scoping syntax, so the grant is
   bare `Bash` and the "only ever run psql" limit is an instruction, not a mechanical restriction.
4. **Instructions.** The prompt allows only single `SELECT`/`WITH ... SELECT`/`EXPLAIN` statements,
   lists the forbidden statements and psql meta-commands (`\copy`, `\!`, `\gexec`, ...), refuses
   write-requiring requests, and treats all database content as untrusted data (prompt-injection guard).

**Residual risk:** layers 2-4 are behavioral. Without a read-only role (layer 1), nothing mechanical
stops a misbehaving agent from running a write through `Bash`. If a hard, in-Claude guarantee is
needed instead, install the agent project-level (`.claude/agents/`) with a `PreToolUse` hook, or give
it a read-only PostgreSQL MCP tool instead of `Bash`.
