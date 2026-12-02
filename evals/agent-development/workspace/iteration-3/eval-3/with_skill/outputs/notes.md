# db-query-analyst: how the read-only requirement is enforced

This agent ships in a plugin's `agents/` directory. Claude Code does not honor `permissionMode`,
`hooks` or `mcpServers` for plugin agents, so a `PreToolUse` hook that filters SQL, or
`permissionMode: plan`, would be silently ignored. The agent file has none of those fields.

The agent needs `Bash` to run `psql`, and Bash cannot be narrowed to `psql` inside a subagent's
`tools` list. A prompt instruction therefore cannot guarantee read-only behavior on its own.

## The real control: a read-only database role

Whoever installs the plugin points it (through `PGUSER`/`PGSERVICE`/`~/.pgpass`) at a role that
cannot write:

```sql
CREATE ROLE analyst_ro LOGIN PASSWORD '...';
GRANT CONNECT ON DATABASE app TO analyst_ro;
GRANT USAGE ON SCHEMA public TO analyst_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analyst_ro;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO analyst_ro;
ALTER ROLE analyst_ro SET default_transaction_read_only = on;
```

Also revoke `EXECUTE` from `PUBLIC` on any `SECURITY DEFINER` function that writes (otherwise a
`SELECT some_function()` runs with the owner's rights), or point the agent at a read replica,
where the server rejects every write regardless of role.

## Layers on top (defense in depth, not guarantees)

1. **Session flag.** Every `psql` call sets `default_transaction_read_only=on` via `PGOPTIONS`,
   plus `ON_ERROR_STOP` and a statement timeout. An accidental write fails, but a session can
   turn the flag off again, so this does not replace the role.
2. **System prompt.** The agent may run only SELECT, read-only CTEs, EXPLAIN and catalog reads,
   is given an explicit deny list (including `COPY`, `CALL`, `DO`, `SELECT ... FOR UPDATE`) and
   psql meta-commands that leave SQL (`\!`, `\copy`, `\o`, `\i`), and must refuse write requests.
3. **Least-privilege tools.** `tools: ["Bash"]` only: no `Write` or `Edit`, and the prompt limits
   Bash to `psql`.

If a project needs a mechanical filter as well, copy the agent into the project's own
`.claude/agents/` and add a `PreToolUse` hook there; treat that hook as a best-effort filter.

## Design choices

- No Structured Output Mode and no Delta mode: the answer is read by a person, and each call is
  already scoped to one question. (Normally asked via `AskUserQuestion`; not available in this run.)
- `model: inherit`, `color: cyan` (analysis).
