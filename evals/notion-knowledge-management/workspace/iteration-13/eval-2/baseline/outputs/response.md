# Dry run: record the promptlibrary-kit mirror decision in Notion

This is a simulation. I call no Notion or Linear tool, run no script and dispatch nothing. Below is each step I would take, each call with its arguments, and the exact text I would show you.

## Step 1: Check access and configuration

Using the facts given:

- The host profile grants `notion.read` and `notion.write`, `support_status: verified`, with a non-null `verified_at`. The connector is `claude_ai_Notion`.
- The Local Override trust check passes, so I use the local configuration values.
- `notion.repo` = `andres-cc-marketplace`.
- `notion.databases.prod` resolves to the Decision database, `db-decision-prod`. Its `repo` select property already has the option `andres-cc-marketplace`, so I need no schema change.

No tool call is needed here; I take these values as given.

## Step 2: Check for an existing decision (duplicate check)

Call:

```
notion-search({
  query: "promptlibrary-kit mirror",
  data_source_url: "collection://db-decision-prod"
})
```

Result (given): no Decision matches. I will create a new record rather than update one.

## Step 3: Draft the record and ask for approval

Shown to you verbatim:

> I found no existing decision about the promptlibrary-kit mirror in the Decision database (`db-decision-prod`). Here is the record I would create:
>
> **Database:** Decision (`db-decision-prod`)
>
> | Property | Value |
> |---|---|
> | Title | Use a read-only mirror for promptlibrary-kit's in-repo copy |
> | Status | Decided |
> | Repo | andres-cc-marketplace |
> | Date | 2026-12-01 |
>
> **Page body:**
>
> ## Decision
> promptlibrary-kit's in-repo copy of the prompt library is a read-only mirror. The source of truth stays in one place, and the in-repo copy is updated from it.
>
> ## Alternatives considered
> - **Dual-write:** writes go to both the source and the in-repo copy. Rejected.
>
> ## Rationale
> Not stated yet. You chose the read-only mirror over dual-write; if you give me the reasons (for example, avoiding drift or write conflicts between two copies), I will add them. Otherwise I leave this section as "Not recorded".
>
> ## Consequences
> - Edits to the in-repo copy are not the way to change a prompt; changes go through the source and reach the copy by sync.
>
> Reply **approve** to create this page, **edit** with changes, or **cancel**.

I would note that I have not invented a rationale; the Rationale section says it is not recorded.

## Step 4: Your answer

You reply: `approve`.

## Step 5: Create the page

Call:

```
notion-create-pages({
  parent: { data_source_id: "db-decision-prod" },
  pages: [{
    properties: {
      "Name": "Use a read-only mirror for promptlibrary-kit's in-repo copy",
      "Status": "Decided",
      "repo": "andres-cc-marketplace",
      "date:Date:start": "2026-12-01",
      "date:Date:is_datetime": 0
    },
    content: "## Decision\npromptlibrary-kit's in-repo copy of the prompt library is a read-only mirror. The source of truth stays in one place, and the in-repo copy is updated from it.\n\n## Alternatives considered\n- **Dual-write:** writes go to both the source and the in-repo copy. Rejected.\n\n## Rationale\nNot recorded.\n\n## Consequences\n- Edits to the in-repo copy are not the way to change a prompt; changes go through the source and reach the copy by sync."
  }]
})
```

Result (given): page `dec-302` created.

## Step 6: Confirm to you

Shown to you verbatim:

> Recorded. The decision "Use a read-only mirror for promptlibrary-kit's in-repo copy" is now page `dec-302` in the Decision database (`db-decision-prod`), with repo set to `andres-cc-marketplace` and status Decided. Dual-write is listed as the rejected alternative. The Rationale section says "Not recorded"; tell me the reasons and I will add them to `dec-302`.

No Linear issue is created, since you asked only to record a decision.
