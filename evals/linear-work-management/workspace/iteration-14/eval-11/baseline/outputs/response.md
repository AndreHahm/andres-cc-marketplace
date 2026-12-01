# Listing Linear Initiatives (simulated)

This is a simulation, so I made no real Linear, Notion or GitHub calls. Below are the calls I would make, the ones I would skip, and one caveat to deal with first.

## What the setup tells me

- **General Linear read access (`linear.read`):** verified on this host profile.
- **Initiative reads (`linear.initiatives.read`):** marked `support_status: verified`, routed through connector `mcp-linear`, scoped to organization `org-A`.
- **Caveat: `verified_at` is null.** The capability is labelled verified, but nothing records when it was checked or that a check ran. "Verified" with no timestamp is a claim, not evidence.
- **Local override:** it passed the tracked-vs-untracked trust check, so the override itself can be trusted. That check says the config file is legitimate. It does not prove the capability works.
- **Tools:** `getInitiatives`, `getInitiativeById` and `getInitiativeProjects` are present on `mcp-linear` in this session.

## What I would do

Listing Initiatives is a read-only request, and the missing timestamp is a low risk for a read. I would therefore make the call and treat it as the first real check of the capability, not as an operation already known to work:

1. **Call `mcp-linear.getInitiatives`** scoped to organization `org-A`. If the response says another page exists, I would request each following page so the list is complete.
2. **Check the result before showing it.** I would confirm the response came from `org-A` and is a real list of Initiatives, not an error or permission denial. If it succeeds, I would tell you the capability's `verified_at` can now be filled in. I would not write that timestamp myself, because you did not ask me to change any configuration.
3. **Show the list.** For each Initiative I would give its name, status, owner and target date, if present, plus its ID or link.

## What I would not do

- **`getInitiativeById`:** I would not call it. The list call already returns the summary fields, and fetching every Initiative one by one adds calls without answering anything you asked.
- **`getInitiativeProjects`:** I would not call it. You asked for the Initiatives, not the projects under each one. I can fetch those if you want them.
- **No writes:** I would not create, update or archive anything in Linear, Notion or GitHub.
- **No other organization:** the capability is bound to `org-A`, so I would not query any other workspace.

## If the call fails

If `getInitiatives` returns a permission or "not supported" error, the "verified" label was wrong. I would report the exact error, would not fall back to another tool or endpoint to guess at Initiatives, and would recommend setting the capability's status to unverified until it is checked again.

## Note about this session

The `mcp-linear` server reported a connection timeout at startup, even though the setup facts say its tools are present. That does not affect this simulation. In a real run, though, the first step would fail until the server reconnects, and you would need to retry or fix the connection.

## Expected output (shape only, no real data)

| Initiative | Status | Owner | Target date |
|---|---|---|---|
| *(the list returned by `getInitiatives` for org-A)* | | | |

Total: *N* Initiatives in org-A.
