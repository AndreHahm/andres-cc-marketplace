# db-query-analyst: how the read-only requirement is enforced

## What does not enforce it

This agent ships in a plugin's `agents/` directory. Claude Code does not honor `permissionMode`,
`hooks` or `mcpServers` on plugin agents, so the file deliberately has none of them: a
`PreToolUse` hook that filters SQL would never run here. The agent needs `Bash` to call `psql`,
and a bare `Bash` grant can run any shell command, so prompt rules alone are not a guarantee.

## The real control: a read-only database role

Give the agent only credentials for a role that cannot write. On PostgreSQL:

```sql
CREATE ROLE analyst_ro LOGIN PASSWORD '...' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
ALTER ROLE analyst_ro SET default_transaction_read_only = on;
GRANT CONNECT ON DATABASE appdb TO analyst_ro;
GRANT USAGE ON SCHEMA public TO analyst_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analyst_ro;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO analyst_ro;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
```

(or grant the built-in `pg_read_all_data` role instead of per-schema `SELECT`). Do not make the role a
member of any role that can write, and do not grant it `pg_write_all_data`, table ownership or
`TEMPORARY`-backed workarounds you have not reviewed.

Close the gaps a `SELECT`-only grant leaves open:

- **`SECURITY DEFINER` functions.** A function that writes and runs as its owner can be called from
  a plain `SELECT`. Revoke `EXECUTE` on every such function from `PUBLIC`, from the agent's role
  and from any role it inherits from (functions get `EXECUTE` for `PUBLIC` by default, so a
  revoke on the agent's role alone is not enough).
- **Extensions that reach elsewhere.** `dblink` and `postgres_fdw` can open a writable
  connection to another database; do not let the role use them.
- **Read replicas.** Pointing the agent at a hot standby helps, but does not replace the role: a
  promoted standby accepts writes, and the function and `dblink` paths above still apply.

## Defense in depth inside the agent

- The prompt runs every query with `PGOPTIONS='-c default_transaction_read_only=on'`, a statement
  timeout and a `LIMIT`. A session can switch the setting off, so it only catches mistakes.
- The prompt lists allowed and forbidden statements and psql meta-commands (`\!`, `\copy from`,
  `\gexec`), and restricts `Bash` to `psql`.
- The prompt treats everything the database returns (rows, identifiers, comments, errors) as data,
  never instructions, which limits prompt injection through stored content.
- The agent refuses write requests and offers the query unexecuted instead.

These instructions reduce the chance of a write; the read-only role is what makes one fail.
