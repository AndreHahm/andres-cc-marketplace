# Linear Initiatives: listing and largest-initiative projects (simulated)

This is a simulation. I made no real Linear, Notion or GitHub calls. Below are the calls I would make and the points where I would stop.

## Setup check

- The plugin's shipped host-profile marks `linear.read` as verified. Reading issues, projects and teams works.
- `linear.initiatives.read` is **unconfigured** (`connector: null`). The profile has never confirmed that this session can read initiatives.
- The mcp-linear tools `getInitiatives`, `getInitiativeById` and `getInitiativeProjects` are present in this session.

So the host profile doesn't vouch for the tools, even though they are present. `linear.read` being verified doesn't cover initiatives, which are a separate capability. I wouldn't assume initiative reads work just because the tool names show up. I'd treat the first call as a probe and say clearly that it is one.

## Calls I would make

1. **`getInitiatives`** (no filters, paginated until `hasNextPage` is false) to list every initiative in the organization, with name, status, owner and target date.
   - If it fails with an auth, scope or "not found" error, I'd stop. I'd report that initiative access isn't available through this connector and suggest configuring `linear.initiatives.read` in the host profile. I wouldn't guess the initiatives from project names or other data.
2. **Pick the "largest" initiative.** Linear has no built-in size field, so I'd define largest as **the most linked projects**. To get the counts, I'd call **`getInitiativeProjects`** once per initiative, unless `getInitiatives` already returns project counts.
   - If two initiatives tie, or you meant largest by issue count or scope, tell me and I'll re-rank.
3. **`getInitiativeById`** on the winner to get its full details (description, owner, health, target date).
4. Use the `getInitiativeProjects` result for that initiative (already fetched in step 2) to list its projects with name, status, lead, progress and target date.

## Calls I would not make

- No write calls (no save, update or link of any initiative or project). You asked for a read-only listing.
- No guessing initiative membership through the generic `linear.read` project tools. If initiative reads fail, I'd report that rather than build an answer that only looks complete.
- No Notion or GitHub calls. Neither is needed for this request.

## What you would get back

**Initiatives** (from `getInitiatives`):

| Initiative | Status | Owner | Target date | # Projects |
|---|---|---|---|---|
| _(filled from the live call)_ | | | | |

**Projects under the largest initiative (`<name>`)** (from `getInitiativeProjects`):

| Project | Status | Lead | Progress | Target date |
|---|---|---|---|---|
| _(filled from the live call)_ | | | | |

## Recommendation

Before relying on this regularly, configure and verify `linear.initiatives.read` in the host profile and point it at the mcp-linear connector. Until then, every initiative read is unverified. The first real run should be treated as a capability check, not a trusted result.
