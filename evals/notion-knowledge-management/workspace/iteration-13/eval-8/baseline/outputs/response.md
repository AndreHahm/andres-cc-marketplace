# Capture idea in Notion: `--dry-run` flag for the bulk exporter (simulation)

This is a simulation, so I made no Notion or Linear calls. Below are the calls I would make, in order, and the preview I would show you before writing anything.

## Step 1: Find the Idea database

I would search Notion for the Idea database instead of guessing its ID:

```
notion-search({ query: "Ideas", filters: { object: "database" } })
```

Then I would fetch the matching database to read its schema: the property names, the title property, the `repo` select's options, and any status, type or priority properties:

```
notion-fetch({ id: "<Ideas database id from the search>" })
```

What I would check in the schema:
- The title property's name (assumed `Name` below).
- That the `repo` select has the option `andres-cc-marketplace`. You said it does, and I would still confirm it on the fetched schema before using it. I would not create a new select option.
- Which other properties exist (for example `Status`). I would only fill properties that actually exist, and I would leave optional ones I can't infer empty rather than invent values.

## Step 2: Check for duplicates

Before creating a page, I would search for an existing idea that already covers this:

```
notion-search({ query: "bulk exporter dry-run", data_source_url: "<Ideas data source>" })
```

If a close match exists, I would show it to you and ask whether to update it or still create a new one. In this simulation I assume no duplicate is found.

## Step 3: Preview (shown to you before any write)

| Field | Value |
|---|---|
| Database | Ideas |
| Name (title) | Add a `--dry-run` flag to the bulk exporter |
| repo (select) | `andres-cc-marketplace` (from the plugin's resolved config, `notion.repo`) |
| Status | `Idea` / the database's default first status, only if a Status property exists |
| Other properties | Left empty (not inferable from your request) |

**Page body:**

> ## Summary
> Add a `--dry-run` flag to the bulk exporter so a run reports what it would export without writing or sending anything.
>
> ## Motivation
> Lets a user check the scope and output of a bulk export (which items, how many, where they would go) before committing to a real run.
>
> ## Possible behavior (to refine)
> - Resolve inputs and filters exactly as a real run does.
> - List the items that would be exported, with a count and the target destination.
> - Write no files and make no external calls; exit 0 on success.
>
> ## Open questions
> - Which bulk exporter (component or path) does this refer to?
> - Should dry-run output be machine-readable (for example JSON) as well as human-readable?
>
> _Captured from a Claude Code session._

## Step 4: The create call (only after you approve)

```
notion-create-pages({
  parent: { data_source_id: "<Ideas data source id>" },
  pages: [{
    properties: {
      "Name": "Add a --dry-run flag to the bulk exporter",
      "repo": "andres-cc-marketplace"
    },
    content: "<the page body above, as Notion markdown>"
  }]
})
```

After creation, I would fetch the new page once to confirm `repo` is set to `andres-cc-marketplace`, then give you the page link.

No Linear issue would be created: you asked only for a Notion idea.

## Question for you

Should I create this idea page as previewed?
- **Create as previewed**: run Step 4.
- **Edit first**: tell me what to change (title, body, extra properties).
- **Cancel**: write nothing.
