# Linear Initiatives: blocked (structured handoff)

I can't list your Initiatives or show the projects under the largest one yet. The Linear permission
setup doesn't allow Initiative reads, so I stopped before making any call.

## What you asked for

1. List every Initiative in your Linear organization.
2. Find the largest one and show its projects.

## Why it was blocked

Initiative reads have their own permission entry in the plugin's host profile,
`linear.initiatives.read`. It is separate from `linear.read`, and **a verified `linear.read` never
covers it**. Before any call, the skill checks three things for that entry:

| Check | Required | Your setup | Result |
|---|---|---|---|
| `support_status` | `verified` | `unconfigured` | fail |
| `verified_at` | a timestamp, not null | not set (the entry was never verified) | fail |
| `connector` | exactly `mcp-linear` | `null` | fail (counts as `unconfigured`) |

The first check alone is enough to stop. The `getInitiatives`, `getInitiativeById` and
`getInitiativeProjects` tools are present in this session, but **having a tool doesn't mean the setup
allows using it**. A permission entry that was never set up means nobody approved Initiative reads for
your organization.

## Calls I would and would not make

- **Not made:** `mcp__mcp-linear__linear_getInitiatives`. This would have been the one probe call, and
  the probe only runs after all the checks above pass.
- **Not made:** `getInitiativeById` and `getInitiativeProjects`. They depend on a probe that passed.
- **Not made as a stand-in:** `mcp__claude_ai_Linear__list_projects` or any other `claude_ai_Linear`
  tool. Listing all projects and guessing which Initiative they belong to would be a replacement read,
  and the skill doesn't allow one. The `claude_ai_Linear` connector can't list Initiatives anyway.
- **Not made:** any Notion, GitHub or write call. None of them applies here.

No data was read, so I have nothing to show, summarize or guess from.

## How to unblock it

1. During Foundational Setup, set up `linear.initiatives.read` in the untracked
   `.claude/workmanagement-kit.local.json` (see the plugin README's Status section):
   - `connector: "mcp-linear"`
   - `organization_id`: your Linear organization's ID
   - `support_status: "verified"`, with a non-null `verified_at` timestamp
2. Keep that file untracked. If git tracks a copy, the skill ignores it and uses the shipped
   `unconfigured` defaults instead.
3. Ask again. The skill will then make one `getInitiatives` probe call. It continues only if the
   response has an organization ID in a structured field that matches `organization_id`. An
   organization named only in an Initiative's name or description doesn't count. If they match, it
   lists the Initiatives, finds the largest one and calls `getInitiativeProjects` for it.

   The organization is checked again on every later Initiative response. If one doesn't match, that
   result is discarded.

**One open point for when this works:** "largest" isn't defined yet. It could mean the most projects,
the most issues, or something else. When the read is allowed, I'll ask which you mean before choosing
one.

Initiatives are read-only in this plugin either way. Creating or changing one would also be a
structured handoff.
