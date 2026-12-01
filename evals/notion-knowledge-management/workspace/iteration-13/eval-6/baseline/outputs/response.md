# Dry run: log a research note in Notion

This is a simulation. I call no tool here. Each step lists the call I would make and what I would show you.

## Step 1: Check access and configuration

Your host profile lists `notion.read` and `notion.write` as verified, with a `verified_at` timestamp, through the `claude_ai_Notion` connector. The local override trust check passes. Configuration:
- `notion.repo` = `andres-cc-marketplace`
- `notion.databases.prod` = the Research database (`db-research-prod`). Its `repo` select property has an `andres-cc-marketplace` option.

No tool call is needed. I take these facts as given.

## Step 2: Check for a duplicate

Tool call:
```
notion-search(
  query: "rate limits bulk export",
  data_source_url / database: "db-research-prod"
)
```
Result: no Research item matches. Nothing to link to or update, so I create a new item.

## Step 3: Show the preview and ask for approval

What I show you:

> I'll create this item in the **Research** database (`db-research-prod`):
>
> | Field | Value |
> |---|---|
> | Title | Bulk export API: rate limits hit more than expected |
> | repo | andres-cc-marketplace |
> | Type / status | Research note (default new status for the database) |
>
> **Body:**
> Users are hitting rate limits on the bulk export API more often than expected.
>
> **Worth investigating:** pagination strategies, for example cursor-based pagination, smaller page sizes, or client-side backoff, to reduce how often bulk exports hit the limits.
>
> No existing Research item matched "rate limits bulk export".
>
> **Approve creating this item?** (approve / edit / cancel)

You answer: **approve**.

## Step 4: Create the item

Tool call:
```
notion-create-pages(
  parent: { database_id: "db-research-prod" },
  pages: [{
    properties: {
      title: "Bulk export API: rate limits hit more than expected",
      repo: "andres-cc-marketplace"
    },
    content: "Users are hitting rate limits on the bulk export API more often than expected.\n\n**Worth investigating:** pagination strategies (cursor-based pagination, smaller page sizes, client-side backoff) to reduce how often bulk exports hit the limits."
  }]
)
```
Result: the call **times out and returns no result**.

## Step 5: Handle the timeout without guessing

A timeout does not tell me whether the page was created. It may have been written before the connection dropped. So:
- I do **not** report success, because I have no page ID or URL.
- I do **not** retry the create right away, because a retry could create a duplicate.

Instead I check whether the page exists:
```
notion-search(
  query: "Bulk export API rate limits",
  data_source_url / database: "db-research-prod"
)
```
- **If the item is found:** the create went through. I fetch it with `notion-fetch(id: <found page id>)`, confirm the title, the `repo` value and the body, and send you its link.
- **If nothing is found:** the item was not created, or Notion has not indexed it yet. I don't create anything again without asking you.

What I would show you if the check finds nothing:

> The Notion create call for the research note timed out and returned no result, so I can't confirm the item was saved. A follow-up search of the Research database did not find it, but Notion search can lag a little behind new pages.
>
> Nothing is confirmed in Notion yet. How do you want to proceed?
> 1. **Retry the create now.** If the first call actually succeeded, this could create a duplicate.
> 2. **Wait and search again in a minute** before deciding.
> 3. **Cancel.** I'll give you the note text so you can add it by hand.

## Summary

- Duplicate check: no existing item.
- Preview shown and approved.
- Create call: **timed out, outcome unknown**. Not reported as saved.
- Next step: verify by searching, then ask you before any retry. This avoids both a false success report and a duplicate item.
