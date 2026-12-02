# db-query-analyst: how the read-only requirement is enforced

## What the agent file cannot enforce

This agent ships in a plugin's `agents/` directory. Claude Code does not honor `permissionMode`,
`hooks` or `mcpServers` for plugin agents, so the file has none of them: a `PreToolUse` hook that filters
write statements, or `permissionMode: plan`, would be silently ignored here. The agent needs `psql`, and an
agent's `tools` field has no Bash scoping (`Bash(psql:*)` is invalid there), so it gets bare `Bash` plus
`Read`. Bare `Bash` can run any command. The prompt's rules are therefore guidance, not a boundary.

## The real control: a read-only database role

The operator must connect the agent with a PostgreSQL role that cannot write:

```sql
CREATE ROLE db_query_analyst LOGIN PASSWORD '...' NOINHERIT;   -- or INHERIT only from read-only roles
GRANT CONNECT ON DATABASE appdb TO db_query_analyst;
GRANT USAGE ON SCHEMA public TO db_query_analyst;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO db_query_analyst;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO db_query_analyst;
ALTER ROLE db_query_analyst SET default_transaction_read_only = on;
```

Check that the role owns nothing, is not a superuser, has no `CREATEDB`/`CREATEROLE`/`BYPASSRLS`, and is not
a member of any role with write privileges (`pg_write_all_data`, an application owner role, and so on).

**SECURITY DEFINER gap:** `SELECT some_function()` runs a `SECURITY DEFINER` function with its owner's
privileges, so a read-only role can still write through one. `EXECUTE` on functions is granted to `PUBLIC`
by default. Revoke `EXECUTE` on every `SECURITY DEFINER` function that writes from `PUBLIC`, from the
agent's role directly, and from every role the agent's role inherits from (a grant to any of those still
lets the agent call it). Also keep extensions such as `dblink` and `postgres_fdw` out of reach, since they
can open a second connection with other credentials. Simplest of all: point the agent at a read replica
(hot standby), where the server rejects every write regardless of role or function.

## Second layer: the agent's own rules

- Every query runs with `PGOPTIONS='-c default_transaction_read_only=on'`, so an accidental write fails.
  A statement can turn this setting off, so it is a safety net only.
- The prompt allows only SELECT-style statements, forbids write and DDL keywords, side-effecting functions
  and psql meta-commands that leave the query (`\!`, `\copy`, `\o`, `\gexec`), and uses `psql -X` so a
  `.psqlrc` cannot inject commands.
- Everything the database returns is treated as data, never instructions, which limits prompt injection
  through row values or comments.
- When a question needs a write, the agent refuses and describes the change instead.

## Design choices not taken

- No Structured Output Mode or Delta mode: no programmatic consumer or whole-surface scope is confirmed,
  and the skill says not to add either speculatively. The output is a fixed Markdown report.
- No read-only MCP server bundled: it would need an `.mcp.json` in the plugin, outside this file's scope;
  it is a reasonable alternative to `psql` if the plugin later ships one.
