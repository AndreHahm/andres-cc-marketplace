# Linear Initiatives: org-A

## Pre-checks

- **Permissions:** the host profile has `linear.read` and `linear.initiatives.read` verified. Listing Initiatives and reading their projects only needs read access.
- **Connector:** the host profile names the second Linear connector, `mcp-linear`, for organization `org-A`. I used that connector, not any other Linear connector that may be installed.
- **Local override:** it passed the check that compares the tracked file with the untracked one, so I applied it.
- **Organization match:** the `getInitiatives` response has a structured `organization` field set to `org-A`. That matches the configured `organization_id`, so the results come from the expected workspace.

## Initiatives (from `mcp-linear` `getInitiatives`)

| Initiative | Linked projects |
|---|---|
| Alpha | 3 |
| Beta | 1 |

**Largest Initiative:** Alpha, with 3 linked projects.

## Next calls (simulated, not run)

1. `mcp-linear getInitiativeById` with Alpha's ID. This confirms the Initiative still exists and returns its full details: name, status, owner and target date. I would also check that the response's `organization` field is still `org-A`.
2. `mcp-linear getInitiativeProjects` with Alpha's ID. This lists the 3 linked projects. If the response is paginated, I would follow the cursor until no pages remain, so the list is complete.

Both calls only read data. Nothing is created or changed in Linear, Notion or GitHub.

## What I would report next

A table of Alpha's projects with these columns: project name, status, lead, target date and progress. I would also add a short note on whether the count `getInitiativeProjects` returns matches the 3 that `getInitiatives` reported. If they differ, I would flag it rather than pick one number. I would not invent any project names or details before those calls return real data.

**Note:** this run is simulated. The project list for Alpha appears only after the two calls above actually run.
