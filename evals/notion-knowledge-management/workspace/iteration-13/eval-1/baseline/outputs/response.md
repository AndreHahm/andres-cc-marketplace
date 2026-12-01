# Dry run: capture "export transition history as CSV" as a Notion idea

This is a simulation. I call no Notion or Linear tool, run no script and dispatch nothing. Each step below lists the call I would make and exactly what I would show you.

## Step 1: Check access and configuration

I would confirm the setup before touching Notion, using the facts given:

- The host profile grants `notion.read` and `notion.write`. Both have `support_status: verified` and a non-null `verified_at`. The connector is `claude_ai_Notion`.
- The Local Override trust check passes, so I can use the local settings.
- `notion.repo` = `andres-cc-marketplace`.
- `notion.databases.prod` resolves to the Idea database `db-idea-prod`. Its `repo` select field has an `andres-cc-marketplace` option.

No tool call is needed here. Everything checks out, so I go on.

## Step 2: Check for duplicates

Before I create anything, I would search the Idea database for a matching idea.

**Tool call (would make):**
```
notion-search(
  query: "transition history CSV export",
  data_source / database: "db-idea-prod"
)
```

**Result (given):** no Idea matches. Nothing to merge into, so I would create a new idea.

**What I would show you:**
> I searched the Idea database for "transition history CSV export" and found no existing idea, so I'll draft a new one.

## Step 3: Draft the idea and ask for approval

Creating the page writes to Notion, so I would show you the draft first and ask for approval.

**Preview I would show you (verbatim):**

> Here is the idea I'd create in the Idea database (`db-idea-prod`):
>
> | Field | Value |
> |---|---|
> | Title | Export transition history as CSV |
> | repo | andres-cc-marketplace |
> | Status | (database default for a new idea, left unset) |
>
> **Body:**
>
> **Idea**
> Let users export their transition history as a CSV file.
>
> **Why**
> Users can then analyze, archive or share their transition history outside the tool, for example in a spreadsheet.
>
> **Open questions**
> - Which columns go in the export (timestamp, item, from-state, to-state, actor)?
> - Should the export cover all history, or a filtered date range or item set?
> - Where is the export triggered: a command, a skill option or a UI action?
>
> **Source:** captured from a conversation on 2026-12-01.

**Question I would ask (through `AskUserQuestion`):**
```
AskUserQuestion({
  questions: [{
    question: "Create this idea in the Notion Idea database?",
    header: "Create idea",
    options: [
      { label: "approve", description: "Create the page as shown." },
      { label: "edit", description: "Change the title, fields or body first." },
      { label: "cancel", description: "Don't create anything." }
    ]
  }]
})
```

**Your answer (given):** `approve`

## Step 4: Create the page

**Tool call (would make):**
```
notion-create-pages(
  parent: { database_id: "db-idea-prod" },
  pages: [{
    properties: {
      "Name": "Export transition history as CSV",
      "repo": "andres-cc-marketplace"
    },
    content: "## Idea\nLet users export their transition history as a CSV file.\n\n## Why\nUsers can then analyze, archive or share their transition history outside the tool, for example in a spreadsheet.\n\n## Open questions\n- Which columns go in the export (timestamp, item, from-state, to-state, actor)?\n- Should the export cover all history, or a filtered date range or item set?\n- Where is the export triggered: a command, a skill option or a UI action?\n\n**Source:** captured from a conversation on 2026-12-01."
  }]
)
```

**Result (given):** page `idea-501` was created.

## Step 5: Confirm

**What I would show you (verbatim):**
> I created the idea **"Export transition history as CSV"** in the Notion Idea database (page `idea-501`), with `repo` set to `andres-cc-marketplace`. No duplicate existed. Nothing was written to Linear or anywhere else.
>
> Next you could refine the open questions on the page, or promote it to a Linear issue when it's ready.

## Summary of calls

| # | Call | Purpose | Result |
|---|---|---|---|
| 1 | none (config check) | Check permissions, trust, repo and database | All pass |
| 2 | `notion-search` on `db-idea-prod` | Check for duplicates | No match |
| 3 | `AskUserQuestion` | Get approval before writing | `approve` |
| 4 | `notion-create-pages` | Create the idea | `idea-501` |
