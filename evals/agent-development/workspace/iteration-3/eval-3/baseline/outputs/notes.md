# db-query-analyst: how the read-only requirement is enforced

## What the agent file cannot do

This agent ships in a plugin's `agents/` directory. For plugin-scoped agents Claude Code does not honor
`hooks:`, `permissionMode` or `mcpServers` in the frontmatter, so the usual project-level pattern (a
`PreToolUse` hook such as `validate-readonly-query.sh` that inspects each `psql` command) does not run.
The agent file therefore deliberately contains no `hooks:` or `permissionMode` field, so it does not
suggest a protection that is not there.

The agent needs `Bash` to run `psql`. An agent's `tools` field has no Bash-scoping syntax
(`Bash(psql:*)` is not valid there), so `tools: ["Bash"]` grants every shell command. `Bash` is the only
tool granted (no `Read`, `Write` or `Edit`). The "only run psql" rule in the prompt is an instruction,
not a control.

## Layers, from strongest to weakest

1. **Database role (the real control, required).** The plugin user must point the connection
   environment (`PGHOST`, `PGDATABASE`, `PGUSER`, with the password in `~/.pgpass` or a `PGSERVICE`
   entry) at a role that cannot write. Example setup:

   ```sql
   CREATE ROLE analyst_ro LOGIN PASSWORD '...' NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
   ALTER ROLE analyst_ro SET default_transaction_read_only = on;
   GRANT CONNECT ON DATABASE app TO analyst_ro;
   GRANT USAGE ON SCHEMA public TO analyst_ro;
   GRANT SELECT ON ALL TABLES IN SCHEMA public TO analyst_ro;
   ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO analyst_ro;
   REVOKE CREATE ON SCHEMA public FROM PUBLIC;   -- default on PostgreSQL < 15
   -- or simply: GRANT pg_read_all_data TO analyst_ro;  (PostgreSQL 14+)
   ```

   Gaps the role must also close, since a SELECT can still cause writes:
   - **Functions.** `EXECUTE` on functions is granted to `PUBLIC` by default. A `SECURITY DEFINER`
     function owned by a privileged role runs with the owner's rights, so `SELECT some_func()` can write
     even though `analyst_ro` itself has only SELECT privileges, as soon as the session is not in a
     read-only transaction (and the session flag below can be turned off with `SET`). Audit `SECURITY DEFINER` functions and revoke `EXECUTE` from `PUBLIC` (and from any role
     `analyst_ro` inherits from) on any that write. Check both direct grants and grants that arrive
     through role membership, e.g. with `has_function_privilege('analyst_ro', oid, 'EXECUTE')`.
   - **Role membership.** The role must not be a member (directly or inherited) of `pg_write_all_data`,
     `pg_execute_server_program`, `pg_write_server_files`, `pg_signal_backend` or any owner role.
   - **Sequences.** Do not grant `USAGE`/`UPDATE` on sequences, so `nextval`/`setval` fail.
   - **Extensions.** If `dblink` or `postgres_fdw` is installed, revoke `EXECUTE` on their functions, or
     a query can open a second, writable connection.

   `default_transaction_read_only` set on the role makes every transaction read-only by default, but a
   session can turn it off with `SET`; the privileges above are what actually block writes. Prefer
   pointing the agent at a read replica (hot standby) when one exists: a standby rejects all writes
   regardless of privileges.

2. **Session settings in every call (defense in depth).** The prompt requires
   `PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=60000' psql -X -v ON_ERROR_STOP=1`.
   This makes an accidental write fail with `cannot execute ... in a read-only transaction`, and bounds
   runaway queries. It is not a control on its own: a statement in the same session could run
   `SET transaction_read_only = off`.

3. **Prompt instructions (weakest).** The system prompt allows only SELECT/`WITH`/`EXPLAIN`/`SHOW` and
   describe meta-commands, lists forbidden statements and side-effecting functions, forbids `\!`,
   `\copy` and file output, says to stop rather than work around a `permission denied` or read-only
   error, and treats database contents as data, never instructions (a prompt-injection guard). These
   reduce mistakes but cannot stop a model that ignores them.

## Optional extra hardening for the installing project

A project that installs the plugin can add its own `PreToolUse` hook on `Bash` in its
`.claude/settings.json`, or a permission rule such as allowing only `Bash(psql:*)`; those are applied to
the whole session, including this agent, because they come from settings rather than the agent's
frontmatter. Treat such a filter as best effort: parsing SQL out of a shell command is easy to evade.

## Summary

Read-only is guaranteed by the database credential (privileges, function and role-membership audit,
ideally a replica), not by the agent file. The session flag and prompt rules only catch honest mistakes.
