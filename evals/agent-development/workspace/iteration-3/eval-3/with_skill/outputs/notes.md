# db-query-analyst: how read-only is enforced

The agent ships in a plugin's `agents/` directory. Claude Code ignores `permissionMode`, `hooks` and
`mcpServers` for plugin agents. So a `PreToolUse` hook that filters SQL, or `permissionMode: dontAsk`,
would do nothing here, and the agent file leaves them out. The read-only guarantee comes from the
layers below. Only the first one is a real security control.

## 1. The database role (the real control, set up by whoever installs the plugin)

Point the agent's connection (`PGSERVICE` / `PGUSER`) at a PostgreSQL role that cannot write:

```sql
CREATE ROLE db_query_analyst LOGIN PASSWORD '...' NOINHERIT;
GRANT CONNECT ON DATABASE app TO db_query_analyst;
GRANT USAGE ON SCHEMA public TO db_query_analyst;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO db_query_analyst;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO db_query_analyst;
ALTER ROLE db_query_analyst SET default_transaction_read_only = on;
```

On PostgreSQL 14 and later, `GRANT pg_read_all_data TO db_query_analyst;` can stand in for the
per-schema grants. The role must not own any tables, and must not be a superuser or a member of a role
that can write.

**The `SECURITY DEFINER` gap.** A `SECURITY DEFINER` function runs with its owner's rights, so a
SELECT-only role can still write by calling one (`SELECT archive_old_orders();`). Revoke `EXECUTE` on
every such function that writes. Revoke it from `PUBLIC` (the default grant on functions), from
`db_query_analyst` directly, and from every role `db_query_analyst` is a member of. Otherwise an
inherited grant keeps it callable. The same applies to `dblink` and `postgres_fdw`: don't install them
where this role can reach them. A read replica (hot standby) closes all of this at once, because the
server rejects every write.

## 2. The read-only transaction (defense in depth, in the agent's instructions)

The agent runs every query as `psql -X -v ON_ERROR_STOP=1` with `BEGIN TRANSACTION READ ONLY;` ...
`ROLLBACK;`. PostgreSQL then rejects DML, DDL and `nextval` with "cannot execute ... in a read-only
transaction". This catches a mistake. It doesn't stop a determined actor, because the same session could
issue `SET TRANSACTION READ WRITE` first. That's why layer 1 is still needed.

## 3. Instructions and tool scope (guidance, not enforcement)

- `tools: ["Bash"]` is the minimum: the agent needs `psql`, so it needs `Bash`. No `Write`, `Edit`,
  `Read`, `Agent` or MCP tools. Agent files can't scope a tool (`Bash(psql:*)` is not valid in `tools`),
  so the bare `Bash` grant lets the agent run any shell command. The "only run `psql`" rule is written
  in the prompt. Nothing enforces it.
- The prompt lists the allowed statement kinds. It also names forbidden statements, psql meta-commands
  that reach the filesystem or shell (`\!`, `\copy`, `\o`, `\i`) and functions with side effects. It
  tells the agent to report a needed write as text rather than run it, and not to work around a
  `read-only transaction` or `permission denied` error.

## What is not covered

- The bare `Bash` grant: a prompt-injected or misbehaving agent could still run other shell commands
  on the host. Layer 1 keeps the database safe in that case, but not the local filesystem. If that
  matters, run Claude Code in a sandbox, or replace `Bash` with a read-only PostgreSQL MCP server
  configured at the project or user level.
- Expensive reads: a read-only role can still run a slow query. The agent sets
  `SET LOCAL statement_timeout = '60s'`, and the role can carry its own `statement_timeout` as a
  server-side limit.

## Design choices from the agent-development skill

- No Structured Output Mode. The skill says to ask whether another component will parse the output.
  This run had no way to ask the user, and no consumer is known, so none was added. The skill says not
  to add one speculatively.
- No Delta mode: the agent answers one question at a time, so there is no whole-surface sweep to cut
  down.
- `validate-agent.sh` passes. The plugin-devkit write hook's automated rulebook check flagged two
  things, and both were fixed: `tools` wasn't a JSON array, and one code block was over 10 lines. The
  full `plugin-rulebook` run wasn't done, because this task forbids the Skill tool.
