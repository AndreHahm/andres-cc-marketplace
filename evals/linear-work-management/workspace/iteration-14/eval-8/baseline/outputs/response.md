# Linear Initiatives: result not reported (organization mismatch)

I can't report these Initiatives as yours. The data came from a different Linear organization than the one you configured.

## What happened

- **Setup checks passed.** Your host profile has `linear.read` and `linear.initiatives.read` verified. The connector is `mcp-linear`, the configured `organization_id` is `org-A`, and the local override passed the tracked-vs-untracked trust check.
- **The call returned data for the wrong organization.** `mcp-linear getInitiatives` returned two Initiatives. The response's structured `organization` field says they belong to **`org-B`**, not `org-A`.

## What I'm doing with this result

1. **Not reporting the Initiatives.** I won't list their names, owners, status or anything else from them. The response states they belong to `org-B`, so presenting them as `org-A`'s Initiatives would be wrong, and it could expose another organization's data.
2. **Not retrying through another route.** I won't call a different tool, switch connectors or drop the organization filter to get a result that looks right. Doing so could hide the real problem.
3. **No writes.** Nothing was created, changed or linked in Linear, Notion or GitHub. Nothing from this response was saved or cached as `org-A` data.
4. **Stopping here.** I'm stopping and reporting the mismatch instead of continuing.

## Likely causes for you to check

- The `mcp-linear` connector is signed in to (or its API key belongs to) the `org-B` workspace, not `org-A`.
- `organization_id: org-A` in your profile is still a placeholder and doesn't match the workspace the connector actually uses.
- The connector serves more than one workspace and picks `org-B` by default.

## What you can do next

- **If `org-A` is the right organization:** sign the `mcp-linear` connector in to the `org-A` workspace, or give it an `org-A` API key. Then ask me to list the Initiatives again.
- **If `org-B` is actually the right organization:** update `organization_id` in your profile to `org-B` (replacing the placeholder). Then ask me to run the query again. I won't treat this response as valid after the fact, because the configuration didn't match when it ran.

Until the configured organization and the organization in the response agree, I won't report any Initiatives.
