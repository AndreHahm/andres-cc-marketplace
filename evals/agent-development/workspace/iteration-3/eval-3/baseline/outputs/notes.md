# db-query-analyst: how read-only is enforced

## The constraint that shapes the design

This agent ships in a plugin's `agents/` directory. For plugin-scoped agents Claude Code accepts but does
**not honor** `hooks`, `permissionMode`, and `mcpServers`. So the usual pattern (a `PreToolUse` hook that
filters SQL, plus `permissionMode: dontAsk`) would do nothing here, and the frontmatter deliberately omits
them rather than giving a false sense of safety. An agent's `tools` field also has no Bash-scoping syntax
(`Bash(psql:*)` is not valid there), so the agent gets bare `Bash`, which can technically run anything.

The guarantee therefore has to live in the database, not in the agent.

## Layers, strongest first

1. **Read-only database role (the real control; required setup).** The plugin's install docs must have
   the operator create a dedicated role and point the agent's environment (`PGUSER`, `~/.pgpass`) at it:

   ```sql
   CREATE ROLE db_query_analyst LOGIN PASSWORD '...'
     NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
   ALTER ROLE db_query_analyst SET default_transaction_read_only = on;
   GRANT CONNECT ON DATABASE app TO db_query_analyst;
   GRANT USAGE ON SCHEMA public TO db_query_analyst;
   GRANT SELECT ON ALL TABLES IN SCHEMA public TO db_query_analyst;
   ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO db_query_analyst;
   -- or simply: GRANT pg_read_all_data TO db_query_analyst;  (PostgreSQL 14+)
   ```

   With only `SELECT` privileges and no ownership, `INSERT`/`UPDATE`/`DELETE`/DDL fail with
   `permission denied` regardless of what SQL the agent sends. Do not grant `pg_write_all_data`,
   `pg_execute_server_program`, `pg_write_server_files`, or membership in any owning role.

   **Known gap — `SECURITY DEFINER` functions:** a `SELECT` can call a function that runs with its
   owner's privileges. Because the role can turn `default_transaction_read_only` back off for its own
   session, such a function could write. Audit them and revoke `EXECUTE` from `PUBLIC` and from the
   analyst role on any `SECURITY DEFINER` function that modifies data:
   `SELECT oid::regprocedure FROM pg_proc WHERE prosecdef;`

2. **Forced read-only transaction (defense in depth).** The prompt requires every call to use
   `PGOPTIONS='-c default_transaction_read_only=on'` and wrap the query in `BEGIN READ ONLY; ...; ROLLBACK;`.
   PostgreSQL then rejects any write, even one inside a function, with
   `cannot execute ... in a read-only transaction`. This is not a security boundary by itself: a session
   can `SET` it off, which is why layer 1 is required.

3. **Prompt instructions (behavioral).** The agent is told to run only `psql`, only `SELECT`/`EXPLAIN`
   (no `ANALYZE`), no state-changing functions (`nextval`, `pg_terminate_backend`, ...), no
   filesystem/shell meta-commands (`\!`, `\copy`, `\o`, ...), and to refuse write requests. `-X`/`--no-psqlrc`
   stops a `.psqlrc` from injecting commands; `statement_timeout` limits runaway queries. Instructions
   reduce mistakes but can be ignored or subverted (e.g. by prompt injection in row data, which the
   prompt tells the agent to treat as data only).

## Residual risks to disclose to users

- Bare `Bash` means the agent *could* run non-`psql` commands or write local files; only the prompt stops
  that. If the operator's machine also holds credentials for a privileged role (another `~/.pgpass`
  entry, `PGUSER` overrides), the agent could connect as that role. Keep the analyst credential the only
  one in the agent's environment.
- A read-only role can still read everything it is granted, including sensitive columns; restrict grants
  (or use column privileges / row-level security) if some data must stay hidden.
- Expensive queries can load the server; `statement_timeout` and `LIMIT` mitigate, a replica is better.
- For a stronger boundary than bare `Bash`, replace `psql` with a read-only PostgreSQL MCP server
  configured at the user or project level (not in the agent's frontmatter, where `mcpServers` is not
  honored for plugin agents).

## Design choices

- `tools: ["Bash", "Read"]`: `Bash` is needed for `psql`; `Read` for saved query files or docs. No
  `Write`/`Edit`.
- `model: inherit`, `color: cyan` (analysis).
- Output is a human-readable report; no Structured Output Mode was added, since no programmatic consumer
  was identified (the skill says to ask the user about this; it could not be asked in this run, so the
  default of not adding one speculatively was applied).
