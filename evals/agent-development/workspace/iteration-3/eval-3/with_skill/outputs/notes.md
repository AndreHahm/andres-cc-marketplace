# db-query-analyst: how the read-only requirement is enforced

## What the agent file cannot do

This agent ships in a plugin's `agents/` directory. Claude Code does not honor `hooks`,
`permissionMode` or `mcpServers` for plugin agents, so the usual project-level pattern (a
`PreToolUse` hook running `validate-readonly-query.sh`, or `permissionMode: plan`) would be silently
ignored here. The file therefore declares neither. The agent needs bare `Bash` to run `psql`. An
agent's `tools` field has no `Bash(psql:*)` scoping syntax, so `Bash` can technically run any command.

## Layers, strongest first

1. **Read-only database role (the real control, deployed outside the plugin).** Connect the agent
   with a PostgreSQL role that has only `CONNECT`, `USAGE` on the schemas and `SELECT` on the tables
   (for example, a member of the built-in `pg_read_all_data` role on PostgreSQL 14+). Give it no
   ownership, no `CREATE`, and no write grants. Pass it through `PG*` variables or a `pg_service.conf`
   entry, never in the prompt. If possible, set `ALTER ROLE ... SET default_transaction_read_only = on`
   too, or point the agent at a read replica. This is the only layer the server enforces regardless of
   what the model does, with one gap: the role can still call a `SECURITY DEFINER` function that writes,
   because new functions are executable by `PUBLIC` by default. Revoke `EXECUTE` from `PUBLIC` on such
   functions, or use a read replica as the hard boundary.
2. **Read-only transaction on every call (defense in depth).** The prompt requires every query to run
   as `PGOPTIONS='-c default_transaction_read_only=on ...' psql ... -c "BEGIN READ ONLY; ...;
   ROLLBACK;"`. PostgreSQL then rejects writes and DDL inside that transaction. A session can turn the
   setting off with `SET`, so this protects against mistakes, not against a determined or
   prompt-injected model. That is why `SET` is on the forbidden list and layer 1 is still needed.
3. **Instructions in the system prompt (policy only).** The prompt allows only `psql`, lists the
   allowed statements and an explicit deny list (including `EXPLAIN ANALYZE`, `SELECT ... INTO`,
   `FOR UPDATE`, `nextval`, `\copy`, `\!`), and tells the agent to report, not retry, a read-only or
   permission error.
4. **Untrusted data boundary.** Row values, comments and error text are data to report, never
   instructions. This reduces the risk of stored text steering the agent into a write.
5. **No file tools.** `tools` is `["Bash"]` only: no `Write`, `Edit` or `Read`.

## Optional extra

If a mechanical command filter is wanted, the plugin can ship a plugin-level `hooks/hooks.json`
`PreToolUse` hook on `Bash`. Note that it applies to every `Bash` call in the session, not only to this
agent's calls, and that a regex SQL filter is best-effort. It does not replace layer 1.

## Residual risk

Without layer 1, a misbehaving model could still run a non-`psql` command or a write via `Bash`. Do
not point this agent at a database with a read-write credential.

## Not added

Structured Output Mode and Delta mode were not added. No programmatic consumer is known, and the
agent's scope is a single question, not a whole-surface sweep. The skill says to ask the user about
both; that question could not be asked in this run.

Validation: `validate-agent.sh` passes. The automatic rulebook hook check (deterministic subset)
reported no issues. A full `plugin-rulebook` run has not been done.
