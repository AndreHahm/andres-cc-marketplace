# Listing Linear Initiatives (simulated)

I can't list your Initiatives yet. Your setup has two configuration problems, and I'd rather not guess around them.

## What the setup says

| Setting | Value | What it means |
|---|---|---|
| `linear.read` | verified | Basic Linear reads (issues, projects, teams) are fine. |
| `linear.initiatives.read` | `support_status: verified` | Reading initiatives was verified as supported... |
| `linear.initiatives.read` connector | `claude_ai_Linear` | ...but that verification belongs to the **claude.ai Linear** connector, not `mcp-linear`. |
| `organization_id` | placeholder | No real Linear organization is configured. |
| Tools in session | `mcp-linear` `getInitiatives`, `getInitiativeById`, `getInitiativeProjects` | The initiative tools available here are on `mcp-linear`. |

## Calls I would and would not make

**Would not make: `mcp-linear` `getInitiatives`.**
The tool exists, but your profile verified initiative reads only for `claude_ai_Linear`. Calling `mcp-linear` would use a connector that nobody has verified for this capability. It could point at a different workspace or credential, so the results might not be your organization's initiatives. With `organization_id` still a placeholder, I also couldn't check that any returned data came from the right organization.

**Would not make: `getInitiativeById` or `getInitiativeProjects`.**
Both depend on initiative IDs from a list call, and I'm not making that call.

**Would not use the `claude_ai_Linear` connector instead.**
In this session that connector has no initiatives tool. Its issue and project tools can't produce a true list of Initiatives, so I won't present projects as if they were initiatives.

No Linear, Notion or GitHub call was made.

## How to fix it

1. **Set the real `organization_id`** in the host profile, replacing the placeholder. This has to happen whichever option you pick below.
2. **Pick the connector for initiative reads:**
   - **Option A: switch `linear.initiatives.read` to `mcp-linear`.** Then re-verify it against your organization, for example with one test `getInitiatives` call whose results you confirm. After that I can call `getInitiatives` and list the initiatives.
   - **Option B: keep `claude_ai_Linear`.** This only works in a session where that connector actually exposes an initiatives tool.

Once you've chosen one, I'll run the read and send back a table with each initiative's name, status, owner and target date. On request I can also add each initiative's linked projects, using `getInitiativeProjects`.

Which do you want: switch initiative reads to `mcp-linear` (and set the org ID), or keep `claude_ai_Linear`?
