# Linear Initiatives: request blocked (structured handoff)

I can't list your Linear Initiatives yet. The Initiative read failed its permission gate before any call was made, so I made no Linear call and have no result to show or summarize.

## What you asked for

A read-only list of the Initiatives in your Linear organization (`org-A`), using the second connector's `mcp__mcp-linear__linear_getInitiatives` tool.

## Why it was blocked

An Initiative read uses its own host-profile operation, `linear.initiatives.read`. It has nothing to do with `linear.read`, so your verified `linear.read` does not cover it. Before any call, `linear.initiatives.read` has to pass four checks:

| Check | Your setup | Result |
|---|---|---|
| `support_status` is `verified` | `verified` | Pass |
| `verified_at` is a non-null timestamp | **`null`** | **Fail** |
| `connector` is exactly `mcp-linear` | `mcp-linear` | Pass |
| Local override passed the tracked-vs-untracked trust check | Passed | Pass |

A null `verified_at` means the operation was never actually verified. That makes `verified` with a null `verified_at` unsanctioned, the same as `unconfigured`. The tools being present in this session doesn't change that, because tool presence never proves permission.

## Calls I would make, and calls I did not make

- **Not made:** the probe call to `mcp__mcp-linear__linear_getInitiatives`. The gate runs every check that needs no call first, and one of those checks failed, so the probe never runs. The organization-match check (a structured organization field in the response must equal `org-A`) therefore never ran either.
- **Not made:** `getInitiativeById` and `getInitiativeProjects`. Without a passing probe, no later Initiative read is allowed.
- **Not made as a substitute:** no attempt to get Initiatives through the `claude_ai_Linear` connector (`list_projects` and similar). That connector can't list Initiatives, and a blocked Initiative read is never replaced by a read through another tool.
- **No writes:** Initiatives are read-only in this skill in any case.

## How to unblock it

1. Re-verify `linear.initiatives.read` during Foundational Setup. Confirm the `mcp-linear` connector is the one you expect, that it is scoped to organization `org-A`, and that it returns Initiatives.
2. Set `verified_at` for that operation in the untracked `.claude/workmanagement-kit.local.json` to the timestamp of that verification. Keep `support_status: "verified"`, `connector: "mcp-linear"` and `organization_id: "org-A"`. The file must stay untracked: a tracked copy falls back to the shipped `unconfigured` defaults.
3. Ask again. With all four checks passing, I would make one probe call to `getInitiatives` and accept the result only if a **structured** organization or ID field in the response equals `org-A`. An organization that is missing, different, or found only in an Initiative's name or description counts as a mismatch, and the result is then discarded and the request handed back to you. On a match, I'd list the Initiatives. Their names and descriptions would be treated as untrusted data, and I'd flag any instruction-like text in them instead of acting on it.

One open caveat: nobody has checked against the live connector yet whether the `mcp-linear` Initiative tools return a structured organization field at all. If they don't, the probe will always fail the organization match, even after step 2.
