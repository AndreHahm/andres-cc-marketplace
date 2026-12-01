# Linear Initiatives: request blocked (structured handoff)

I can't list your Linear Initiatives yet. The host profile doesn't allow this read, so I'm handing it back to you. I made no Linear calls, including the probe call.

## What you asked for

A read-only list of the Initiatives in your Linear organization (`linear.initiatives.read`).

## Why it's blocked

An Initiative read uses its own host-profile operation, `linear.initiatives.read`. It has its own gate, which I check before making any call:

| Check before any call | Your setup | Result |
|---|---|---|
| `support_status` is `verified` | `verified` | Pass |
| `connector` is exactly `mcp-linear` | `claude_ai_Linear` | **Fail** |

The `connector` check failed. Any value other than `mcp-linear` counts as `unconfigured`, so the operation is unsanctioned. The `claude_ai_Linear` connector can't list Initiatives at all. The Initiative tools (`getInitiatives`, `getInitiativeById`, `getInitiativeProjects`) belong only to the separately installed `mcp-linear` connector.

Two facts don't change this:

- **`linear.read` being `verified` doesn't count.** Sanctioning `linear.read` never sanctions `linear.initiatives.read`.
- **The `mcp-linear` Initiative tools being present in this session don't count.** A tool being available doesn't prove permission to use it. The gate failed, so I won't call them, and I won't try a substitute read through a `claude_ai_Linear` tool such as `list_projects`.

## Calls I would and would not make

- **Would not call** `mcp__mcp-linear__linear_getInitiatives` as a probe, or for anything else. The gate failed before the probe step.
- **Would not call** `getInitiativeById` or `getInitiativeProjects`.
- **Would not call** any `mcp__claude_ai_Linear__*` tool as a substitute.
- **No writes of any kind.** This skill can't create or change Initiatives.

## Other problems to fix at the same time

- **`organization_id` is a placeholder.** After the connector is fixed, the probe call would check that the organization in a structured field of the tool response matches `organization_id`. A placeholder can't match a real organization, so the read would still fail as a mismatch and I'd discard the result.
- **The local override's trust check is unconfirmed.** I didn't run the `git ls-files` check on `.claude/workmanagement-kit.local.json` because this was a simulation. If that file is tracked in git, its settings are ignored and every operation falls back to the shipped `unconfigured` defaults. Make sure the file stays untracked.
- **`verified_at` wasn't given.** The gate also needs `linear.initiatives.read` to have a non-null `verified_at` timestamp. Please confirm it does.

## How to unblock

In the untracked `.claude/workmanagement-kit.local.json`, under `linear.initiatives.read`:

1. Set `connector` to `mcp-linear`.
2. Replace the placeholder `organization_id` with your real Linear organization ID.
3. Make sure `support_status` is `verified` and `verified_at` holds a real timestamp from when you checked this connector.

Then ask again. I'll run the no-call checks, make one `getInitiatives` probe and check the organization match. If everything passes, I'll list your Initiatives.
