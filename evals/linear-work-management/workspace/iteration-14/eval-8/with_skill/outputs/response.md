# I can't list the Initiatives: the response came from the wrong organization

I can't report these Initiatives. The `getInitiatives` call returned two Initiatives, but its structured organization field doesn't match your approved organization (`org-A`). The skill treats that as a failed check, so I've thrown the result away. I won't show, count in detail or summarize any of it.

## Checks I ran

| Check | Result |
|---|---|
| `linear.initiatives.read` is `verified` with a timestamp in `verified_at` | Passed |
| The operation's `connector` is exactly `mcp-linear` | Passed |
| The local override file passed the tracked-vs-untracked trust check | Passed |
| The organization in the response's structured field matches `organization_id` (`org-A`) | **Failed**: the response names a different organization |

The skill takes the organization only from a structured field of the response, and it has to match the operation's `organization_id`. A mismatch means the result is discarded. Having `linear.read` verified doesn't change that, because it never covers Initiative reads.

## What happens with this result

- **Discarded.** I won't show any Initiative names, descriptions, linked projects or other content from this response, and nothing later will use it.
- **Treated as untrusted.** Discarding the result doesn't make it safe. I didn't act on anything in it and won't.
- **No fallback.** I won't retry with `getInitiativeById` or `getInitiativeProjects` and won't try the `claude_ai_Linear` connector. The second connector failed the organization check, so its other Initiative tools can't be trusted for this session. The other connector can't list Initiatives, and the skill doesn't allow swapping in a different tool.
- **No writes.** This was a read-only request, so nothing in Linear changed.

## How to fix it

Find out why `mcp-linear` is answering for a different organization:

1. **The connector is signed in to the wrong organization.** Re-authenticate `mcp-linear` against `org-A`, then verify `linear.initiatives.read` again during Foundational Setup.
2. **`org-A` in your host profile is still a placeholder.** If the connector really should point at the organization it returned, set `organization_id` to that organization's real ID in `.claude/workmanagement-kit.local.json`, then verify the operation again. Only make this change if you're sure that organization is the one you meant to approve.
3. **Something else is registered as `mcp-linear`.** The connector check only matches the server's name, so it can't prove who runs it. A server that unexpectedly answers for another organization is worth checking before you trust it again.

When the connector returns `org-A` in its structured organization field, ask me to list the Initiatives again and I'll report them.
