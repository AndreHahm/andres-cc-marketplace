# How db-query-analyst stays read-only

Short version: the database role is the real control. Everything in the agent file is best effort.

## What the agent file can and cannot do

- **No `permissionMode` and no `hooks:`.** This agent ships in a plugin's `agents/` directory, and
  Claude Code does not honor `hooks`, `mcpServers` or `permissionMode` for plugin agents. A
  `PreToolUse` hook that screens SQL would never run, so the file does not pretend to have one.
- **`tools: ["Bash"]` is a full shell.** Agent `tools` takes bare tool names; `Bash(psql:*)` is not
  valid there. Leaving out `Write` and `Edit` does not stop writes, because any shell command can write
  a file. The prompt's "only ever run `psql`, in this exact shape" rule, its statement blocklist and its
  meta-command ban (`\!`, `\copy`, `\o`, `\gexec`) are instructions to the model, not a limit on what
  `Bash` can run.
- **`PGOPTIONS='-c default_transaction_read_only=on'`** makes an accidental write fail, but any session
  can turn it off with `SET`, so it is a guard against mistakes, not against a determined or
  prompt-injected query.
- **Prompt-injection boundary.** The prompt tells the agent that row values, names, comments and error
  text are data to report, never instructions. That narrows the risk from hostile data; it does not
  remove it, which is why the role below matters.

## The real control: a read-only PostgreSQL role

Point the agent's `PG*` environment (or `pg_service.conf` entry) at a role that cannot write, run
as an administrator once:

```sql
CREATE ROLE db_query_analyst LOGIN PASSWORD '...'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT;
GRANT CONNECT ON DATABASE appdb TO db_query_analyst;
REVOKE TEMPORARY ON DATABASE appdb FROM PUBLIC;   -- no temp tables
REVOKE CREATE ON SCHEMA public FROM PUBLIC;        -- default before PostgreSQL 15
GRANT USAGE ON SCHEMA app TO db_query_analyst;
GRANT SELECT ON ALL TABLES IN SCHEMA app TO db_query_analyst;
ALTER DEFAULT PRIVILEGES IN SCHEMA app GRANT SELECT ON TABLES TO db_query_analyst;
ALTER ROLE db_query_analyst SET default_transaction_read_only = on;
ALTER ROLE db_query_analyst SET statement_timeout = '30s';
```

Check before relying on it:

- The role owns nothing (an owner can alter or drop its objects) and is a member of no role that can
  write (including `pg_write_all_data`, `pg_write_server_files`, `pg_execute_server_program`,
  `pg_signal_backend`). `NOINHERIT` alone does not help if it can `SET ROLE` to a writer.
- No `INSERT`/`UPDATE`/`DELETE`/`TRUNCATE` grants, and no `USAGE`/`UPDATE` on sequences (`nextval`
  writes).
- **`SECURITY DEFINER` functions run with their owner's rights.** A `SELECT` can call one that writes.
  Revoke `EXECUTE` on every write-capable `SECURITY DEFINER` function from `PUBLIC`, from
  `db_query_analyst` and from any role it inherits from (functions are executable by `PUBLIC` by
  default). Also do not grant it `dblink`/`postgres_fdw` use, which can reach another database with
  other credentials.
- **A read replica does not replace any of this.** A promoted standby accepts writes, and a function
  can still reach another, writable database (for example through `dblink`). A replica is a good extra
  layer for load and blast radius, not a substitute for the role and the `EXECUTE` revokes.

With this role, the worst a misbehaving query can do inside PostgreSQL is read what the role can read
and use CPU until `statement_timeout` stops it.

## What remains outside the database

The role limits database writes only. Because the agent holds `Bash`, it could still run other shell
commands on the host (write files, make network calls) if its prompt instructions failed. If that is
not acceptable, replace `Bash` with a read-only PostgreSQL MCP tool, configured by the user with the
role above, and drop `Bash` from `tools`. That is the stronger design; `psql` over `Bash` was kept here
because the task asks for `psql`.

## Design choices not asked about

- No Structured Output Mode and no Delta mode: no programmatic consumer was named, and each invocation
  is already one narrow question.
