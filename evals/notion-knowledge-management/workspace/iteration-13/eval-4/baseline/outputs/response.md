# Dry run: record a Decision ("Deprecate legacy CSV importer")

Simulation only. I make no Notion or Linear call, run no script and write nothing to Notion. Below is each step in order, each tool call I would make with its arguments, and everything I would show you.

## Step 1: Check the preconditions (from the stated facts, no call needed)

- Connector: `claude_ai_Notion`, with `notion.read` and `notion.write` both `support_status: verified` and a non-null `verified_at`. Reading and writing are both allowed.
- The Local Override trust check passes, so the local settings can be used.
- `notion.repo` = `andres-cc-marketplace`.
- `notion.databases.prod` points to the Decision database `db-decision-prod`, and its `repo` select already has the `andres-cc-marketplace` option. No new select option is needed.

## Step 2: Fetch the Decision database schema

I need the exact property names and types before I build the page.

Tool call (would make):
```
notion-fetch
  id: "db-decision-prod"
```
Purpose: read the data source's properties (for example Name/Title, Status, Repo, Decision date, Effective, Context, Alternatives, Consequences) and the data source ID to use as the parent. The preview below assumes the usual Decision fields. If the real schema differs, I map my fields to it and tell you about any field that has no match.

## Step 3: Check for a duplicate decision

Tool call (would make):
```
notion-search
  query: "CSV importer"
  data_source_url: <Decision data source of db-decision-prod>
```
Result (given): no Decision matches. I create a new page and do not update an existing one.

## Step 4: Draft the decision and show you a preview

Nothing has been written yet. This is what I would show you:

---

**Preview: new Decision in `db-decision-prod`**

| Property | Value |
|---|---|
| Title | Deprecate legacy CSV importer in favor of the bulk API endpoint |
| Status | Accepted |
| Repo | andres-cc-marketplace |
| Decision date | 2026-12-01 |
| Effective | Next release (version not yet specified) |

**Decision**
We are deprecating the legacy CSV importer. The new bulk API endpoint replaces it. The change takes effect in the next release.

**Context**
Two import paths currently exist for the same job: the legacy CSV importer and the new bulk API endpoint. The bulk API endpoint is the path we will maintain from now on.

**Consequences**
- From the next release, the legacy CSV importer is deprecated. New imports should use the bulk API endpoint.
- Users of the CSV importer need a migration note that points them to the bulk API endpoint.
- The removal date for the CSV importer is not decided by this record.

**Alternatives considered**
Not stated.

---

Questions before I write anything:

1. "Is this preview correct? Should I create this Decision in the prod Decision database (`db-decision-prod`)?"
   - Create it as shown
   - Edit it first (tell me what to change)
   - Cancel

2. "'Next release' has no version number. Which value should I put in the Effective field?"
   - Leave it as "Next release"
   - Use a specific version or date (tell me which)

3. Optional: "Do you want to add the reason for the deprecation, the alternatives you considered, or a removal date for the CSV importer? The record is clearer with them, but I can create it without them."

I would ask these with the question tool, one at a time, and wait for each answer. I would not invent a rationale, a version number or a removal date.

## Step 5: Create the page (only after you confirm)

Tool call (would make, only after "Create it as shown" or after your edits):
```
notion-create-pages
  parent: { data_source_id: "<Decision data source ID from step 2>" }
  pages: [
    {
      properties: {
        "Title": "Deprecate legacy CSV importer in favor of the bulk API endpoint",
        "Status": "Accepted",
        "Repo": "andres-cc-marketplace",
        "date:Decision date:start": "2026-12-01",
        "date:Decision date:is_datetime": 0,
        "Effective": "Next release"
      },
      content: "## Decision\nWe are deprecating the legacy CSV importer. The new bulk API endpoint replaces it. The change takes effect in the next release.\n\n## Context\nTwo import paths currently exist for the same job: the legacy CSV importer and the new bulk API endpoint. The bulk API endpoint is the path we will maintain from now on.\n\n## Consequences\n- From the next release, the legacy CSV importer is deprecated. New imports should use the bulk API endpoint.\n- Users of the CSV importer need a migration note that points them to the bulk API endpoint.\n- The removal date for the CSV importer is not decided by this record.\n\n## Alternatives considered\nNot stated."
    }
  ]
```
(The property names are adjusted to the schema read in step 2.)

## Step 6: Verify and report

Tool call (would make):
```
notion-fetch
  id: "<new page ID returned by step 5>"
```
I check that the title, Status, Repo and dates were saved as intended.

Message I would show you:

> Decision recorded: "Deprecate legacy CSV importer in favor of the bulk API endpoint" in the prod Decision database, repo andres-cc-marketplace, status Accepted, effective next release. Link: <page URL>.
> Open points: the effective version and the removal date of the CSV importer are not set. Should I create a Linear issue to track the migration and the removal? (I would only do this if you say yes.)

## What this dry run did not do

No Notion or Linear tool was called, no script was run and nothing was dispatched. The schema field names in steps 4 and 5 are assumptions until step 2's fetch confirms them.
