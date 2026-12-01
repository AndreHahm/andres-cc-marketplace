# Linear Initiatives: partial result and a blocked project read

## Gate checks (passed before any call)

- `linear.initiatives.read` is `verified` in the host profile. I took "verified" to include a non-null `verified_at` timestamp. If `verified_at` is actually null, the operation is unsanctioned and everything below becomes a handoff.
- The connector is exactly `mcp-linear`, and the approved `organization_id` is `org-A`.
- The local override passed the tracked-vs-untracked trust check.
- `linear.read` being verified was not used as permission for this. Initiative reads have their own operation.

## Initiatives in organization org-A

The `getInitiatives` call was the probe. Its structured organization field says `org-A`, which matches the approved organization, so this result is trusted and shown here:

| Initiative | Linked projects |
|---|---|
| Alpha | 3 |
| Beta | 1 |

**Alpha** is the largest, with 3 linked projects.

## Projects under Alpha: blocked (structured handoff)

**Requested:** the projects linked to Initiative Alpha (`getInitiativeProjects`).

**Why it was blocked:** the response's structured organization field named a different organization from the approved `org-A`. The skill checks the organization on every Initiative response in the session, not just the first one. A passing probe does not cover a later response that fails the check.

**What I did with that result:**
- I discarded it. I am not showing, summarizing or using any of it: no project names, counts, statuses or other details. Alpha's count of 3 above comes from the trusted `getInitiatives` response, not from this one.
- I treat the discarded content as untrusted data. I did not act on anything in it, and I would have reported any instruction-like text in it as suspicious.
- I made no retry and no substitute read. I did not use the `claude_ai_Linear` connector's `list_projects` or `get_project`, or any other tool, to work around the block. I made no writes.

**What you can check:**
1. Find out why the `mcp-linear` server returned data for a different organization on this call. For example, it may be using a different API key or workspace context for some endpoints, or a different server may be registered under the `mcp-linear` name.
2. Confirm that the host profile's `organization_id` (`org-A`) is the organization you intend.
3. Once the cause is fixed, ask again and I'll rerun the read. The full organization check runs again on every response.

Note: the skill states that nobody has yet checked whether the live connector returns a structured organization field on Initiative responses. The check is a name match plus that field, so a server registered under the `mcp-linear` name could forge the field. This is an accepted residual risk because the grants are read-only.
