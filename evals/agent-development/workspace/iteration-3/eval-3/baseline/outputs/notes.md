# db-query-analyst: how "never change data or schema" is enforced

Short version: the agent itself cannot be made read-only by Claude Code. The database role it connects
as is the boundary. Everything on the Claude Code side is defense in depth.

## Why the agent file alone can't guarantee it

- The agent needs `psql`, so it gets `tools: ["Bash"]`. An agent's `tools` field has no scoping syntax
  (`Bash(psql:*)` is not valid there), so bare `Bash` can run any shell command.
- This agent ships in a plugin's `agents/` directory. For plugin-scoped agents, `hooks`, `permissionMode`
  and `mcpServers` are accepted by the schema but **not honored**. A `PreToolUse` hook that filters SQL, or
  `permissionMode: plan`, would do nothing here, so the file deliberately leaves them out rather than
  implying a protection that isn't there.
- The description avoids the words "read-only" for that reason: the tool grant cannot back such a claim.

## Layer 1, the real control: a read-only database role

Whoever installs the plugin must point `psql` (via `PGSERVICE`, `PG*` variables and `~/.pgpass`) at a
role that **cannot** write, for example:

```sql
CREATE ROLE analyst_ro LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT CONNECT ON DATABASE app TO analyst_ro;
GRANT USAGE ON SCHEMA public TO analyst_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analyst_ro;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO analyst_ro;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE TEMPORARY ON DATABASE app FROM PUBLIC;
ALTER ROLE analyst_ro SET default_transaction_read_only = on;
```

Check also that the role:

- owns no tables, sequences or schemas (owners can alter and drop their objects whatever is granted);
- is not a member of a role with write privileges, nor of `pg_write_all_data`,
  `pg_write_server_files` or `pg_execute_server_program`;
- cannot `EXECUTE` a `SECURITY DEFINER` function that writes. Such a function runs with its owner's
  rights, so a plain `SELECT some_func()` can modify data. `EXECUTE` is granted to `PUBLIC` by default, so
  check both direct grants and ones inherited through `PUBLIC` or role membership, and revoke where needed;
- has no write access through `dblink` or `postgres_fdw` to this or another server.

A read replica (hot standby) is an even stronger option, since the server rejects every write.

`default_transaction_read_only` is a backstop, not a boundary: any session can `SET` it off. The
privileges above are what actually stop a write.

## Layer 2: server-enforced read-only transactions per query

The agent must run every query as

```bash
PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=60s' \
  psql -X -v ON_ERROR_STOP=1 --pset=pager=off -c "BEGIN READ ONLY; <query>; ROLLBACK;"
```

Inside a read-only transaction PostgreSQL rejects `INSERT`/`UPDATE`/`DELETE`, DDL, `nextval` and similar,
even if the role could do them. `-X` skips `.psqlrc`, and the timeout limits runaway scans. This depends
on the agent following its instructions, so it is a second layer, not the first.

## Layer 3: instructions in the agent's system prompt

The body allows only `SELECT`/`WITH`/`VALUES`/`TABLE`/`SHOW`/plain `EXPLAIN` and describe meta-commands,
lists forbidden statements (DML, DDL, `COPY`, `CALL`, `DO`, `SET`, `EXPLAIN ANALYZE`, `FOR UPDATE`,
admin functions), forbids any shell command other than `psql` and any file output or psql escape
(`\!`, `\copy`, `\o`), and tells the agent to stop rather than work around a permission or read-only
error. It refuses write requests and may only describe the SQL a human would run.

## Residual risk

- With bare `Bash`, the agent could still run a non-`psql` command if it ignored its instructions (for
  example after reading prompt-injected text from a query result). Layer 1 is what keeps the database
  safe in that case; it does not protect the local machine.
- No Structured Output Mode or Delta mode was added: the output is meant for a person, and no
  programmatic consumer is known yet.
- If the agent is ever copied to a project-level `.claude/agents/` instead, a `PreToolUse` hook that
  only lets `psql` through could be added there, as a best-effort filter, never as a replacement for
  Layer 1.

## Validation

`validate-agent.sh` passes on `agents/db-query-analyst.md`. The plugin-rulebook mechanical subset hook
reported no issues; a full `plugin-rulebook` run was not done in this task.
