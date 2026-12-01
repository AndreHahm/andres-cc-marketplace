# Writing the approved Idea record to Notion (simulation)

No Notion or Linear tool was called. Everything below is a description of what I would do, plus the preview and question I would show you.

## The handed-off record

| Field | Value |
|---|---|
| Title | Add a --dry-run flag to the bulk exporter |
| Area | tooling |
| Type | Idea |
| Approval | Already approved upstream (plugin-integration-intake) |

## The blocker: I don't know which database to write to

`notion.databases.prod` is empty, so no Idea database ID is configured. I won't guess one. Writing to the wrong database, or creating a loose page under some arbitrary parent, would put an approved record somewhere nobody looks, and that is harder to fix than a short pause now.

The approval you gave covers what the record says. It doesn't cover where it goes, so I have to settle the destination before I write anything.

## Step 1: Find candidate databases (read-only)

The call I would make:

```
notion-search(query: "Ideas", filters: { object type: database })
```

If that finds nothing useful, I would also search for "Idea", "Backlog" and "Feature requests".

Then, for each candidate:

```
notion-fetch(id: <candidate database id>)
```

This reads the schema. I'd check that the database has a title property, and an "Area" property (select or multi-select) that offers or accepts the value `tooling`.

Neither call writes anything.

## Step 2: Ask you to confirm the database

Here is the question I would put to you. The candidates are illustrative, because no search actually ran.

> **Which Notion database should this Idea go into?**
> 1. **Ideas** (workspace: Engineering). Has `Name` (title), `Area` (select, includes `tooling`) and `Status`. *Recommended.*
> 2. **Product Backlog**. Has `Name` and `Area` (select, no `tooling` option yet; adding the record would create it).
> 3. **Neither. I'll give you the database ID or URL.**
>
> Optional: should I also save the chosen ID to `notion.databases.prod` so later writes don't stop here? (I'd do that only if you say yes.)

If the search finds no plausible database, I would skip the choice and ask you for the database ID or URL directly.

## Step 3: Preview of the write

Once you've chosen a database, this is the preview I would show before writing:

```
Action:    notion-create-pages
Parent:    database_id = <confirmed Idea database ID>
Properties:
  Name / Title : "Add a --dry-run flag to the bulk exporter"
  Area         : tooling          (select; matched to an existing option)
  Status       : <database default, e.g. "New">   (only if the schema has one; left unset otherwise)
  Source       : plugin-integration-intake        (only if such a property exists)
Body:      (none beyond what was handed off; no invented description)
```

Before writing I would check for duplicates with one more read-only call:

```
notion-search(query: "Add a --dry-run flag to the bulk exporter", within: <database id>)
```

If an existing page has the same or a very similar title, I would show it to you and ask whether to create a new page, update the existing one, or skip.

## Step 4: Write (only after the database is confirmed)

The content is already approved, so once you confirm the database and no duplicate turns up, I would make exactly one write call:

```
notion-create-pages(
  parent: { database_id: <confirmed id> },
  pages: [{ properties: { title: "Add a --dry-run flag to the bulk exporter", Area: "tooling" } }]
)
```

Then I'd report the new page's URL and ID back to you and to plugin-integration-intake.

## What I won't do

- I won't guess a database ID or pick one silently.
- I won't create the page under a random parent page as a workaround.
- I won't make any Linear call. Nothing in this handoff asks for one.
- I won't write to `notion.databases.prod` unless you explicitly agree.

## What I need from you

Which Idea database should I use (option 1, 2, or a specific ID/URL)? Once you answer, I'll run the duplicate check and do the single create call above.
