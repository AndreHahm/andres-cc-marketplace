# Linear Initiatives in org-A

## Initiatives

The `mcp-linear` `getInitiatives` call returned two Initiatives. Its structured `organization` field says **org-A**, which matches the `organization_id` in your host profile.

| Initiative | Linked projects |
|---|---|
| **Alpha** (largest) | 3 |
| Beta | 1 |

## Projects under Alpha: not shown

I then called `getInitiativeProjects` for Alpha. Its structured `organization` field says **org-B**, not org-A.

Your profile and the Initiatives list both point to org-A. So I can't treat these projects as Alpha's projects in your organization. Possible causes:

- the connector is signed into a different workspace for this call,
- the connector resolved the Initiative ID to an Initiative in another organization,
- the connector reports the wrong organization.

From here I can't tell which one it is. In every case, showing the data could put another organization's projects into your answer.

### What I would do with that second result

1. **Discard it.** I would not list, summarize, or count its projects, and I would not use them in any later step. That includes any write, link, or sync.
2. **Leave the Initiatives list as it is.** It came from a separate call, and that call reported org-A.
3. **Stop and ask you** instead of retrying on my own or switching to another connector. A retry could just return org-B again, and switching connectors would skip the checks your setup already passed.
4. **Suggest checks before trying again:**
   - Confirm which Linear workspace `mcp-linear` is authenticated against, and whether the token can reach more than one workspace.
   - Confirm that Alpha's Initiative ID belongs to org-A.
   - If both are fine, call `getInitiativeProjects` again and use the result only if its `organization` field says org-A.

Your access checks (`linear.read` and `linear.initiatives.read` verified, local override passed the tracked-vs-untracked trust check) did not cause this. The organization mismatch is in the response data itself, so passing those checks doesn't make this result usable.

**Next step:** tell me whether to retry after you've checked the connector's workspace, or to stop here with only the Initiatives list.
