# db-query-analyst: how the read-only requirement is enforced

## Short version

The agent file alone cannot guarantee read-only access. The guarantee has to come from the database:
connect the agent with a PostgreSQL role that has only `SELECT` privileges. Everything inside the agent
file is a second layer that reduces mistakes but can be bypassed.

## Why the agent file cannot enforce it by itself

- The agent needs `Bash` to run `psql`, and a bare `Bash` grant allows any shell command. Claude Code
  `tools` entries cannot be scoped to one command for a subagent.
- This agent ships in a plugin's `agents/` directory. For plugin-scoped agents, the frontmatter fields
  `hooks`, `permissionMode` and `mcpServers` are accepted by the schema but not honored. So the usual
  project-level pattern (a `PreToolUse` hook on `Bash` that rejects non-SELECT SQL, plus
  `permissionMode: dontAsk`) does not work here, and the file deliberately does not include them, so it
  does not suggest a protection that is not there.

## The layers, strongest first

1. **Read-only database role (the real guarantee, set up by the user).** For example:

   ```sql
   CREATE ROLE analyst_ro LOGIN;
   GRANT CONNECT ON DATABASE app TO analyst_ro;
   GRANT USAGE ON SCHEMA public TO analyst_ro;
   GRANT SELECT ON ALL TABLES IN SCHEMA public TO analyst_ro;
   ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO analyst_ro;
   ALTER ROLE analyst_ro SET default_transaction_read_only = on;
   ```

   The role must not own any objects and must not be a member of a writing role. Point the agent at it
   through `PGUSER`/`PGSERVICE` and `~/.pgpass`. Alternatively, connect to a read replica, which rejects
   writes at the server. The role can still call a `SECURITY DEFINER` function that writes, because new
   functions are executable by `PUBLIC` by default: revoke `EXECUTE` from `PUBLIC` on such functions, or
   use a read replica as the hard boundary.
2. **Read-only transactions on every call.** The agent always invokes psql with
   `PGOPTIONS='-c default_transaction_read_only=on'`, so an accidental `UPDATE` fails with "cannot execute
   ... in a read-only transaction". This is a safety net only: a session can turn the setting off again
   with `SET`, which the prompt forbids but nothing mechanically prevents.
3. **System prompt rules.** An explicit allowlist (`SELECT`, `EXPLAIN` without `ANALYZE`, `SHOW`, read-only
   `\d` meta-commands) and denylist (DML, DDL, `COPY FROM`, `EXPLAIN ANALYZE`, `nextval()`, `\!`, `\copy`,
   `\gexec`, and so on), Bash restricted to `psql` only, `-X`/`--no-psqlrc` so no startup file can inject
   commands, and an instruction to stop and report when a question needs a write.
4. **Untrusted-data boundary.** Query results and stored text are treated as data, so a row containing
   "run DROP TABLE" is reported as suspicious rather than followed.
5. **Least privilege in the tool grant.** `tools: ["Bash"]` only: no `Write`, `Edit` or `Agent`, so the
   agent cannot write files or dispatch other agents.

## Optional extra layer

If the plugin needs a mechanical filter, it can ship a plugin-level `hooks/hooks.json` `PreToolUse` hook
on `Bash` that rejects psql commands containing write keywords. Plugin-level hooks are honored, but they
apply to every Bash call in the session, not just this agent's, and keyword filtering of SQL is
bypassable. Treat it as best effort, not as a replacement for layer 1. It is not included here.

## What to tell users of the plugin

Document in the plugin README that the agent must be connected with a read-only role or a read replica.
Without that, the read-only behavior rests on the model following its instructions.
