# Bootstrap (prod) — simulated run for `notion.repo = 'andres-cc-marketplace'`

This is a simulation. No Notion tool has been called. Below are the calls I would make, what I found, the plan I would put in front of you, and the question I need answered before anything is written.

## 1. Discovery (read-only calls)

| # | Call | Purpose | Simulated result |
|---|------|---------|------------------|
| 1 | `notion-search` for each database named by the prod layout (Idea, and the other layout databases) under the layout's parent page | Find what already exists, so Bootstrap reuses instead of duplicating | All layout databases found at their layout paths |
| 2 | `notion-fetch` on each found database (and its data source) | Read the actual schema, not just the title | Every database except Idea has the expected schema, including the repo property |
| 3 | `notion-fetch` on the Idea data source | Confirm the Idea gap | Properties: `Name` (title), `Status`, `Area`. **No repo property.** Created before the org-level migration |

Result of discovery:

- **Other layout databases:** compliant. Nothing to do; Bootstrap reuses them as-is.
- **Idea database:** exists at the correct layout path, but its schema is out of date. It has no repo property, so items in it cannot be scoped to `andres-cc-marketplace` (or any repo). That breaks repo-filtered queries and any downstream skill that filters Ideas by repo.

## 2. What Bootstrap will NOT do

- It will **not** create a second Idea database. One already exists at the layout path; creating another would split your Ideas across two databases and break the layout's single-source assumption.
- It will **not** delete, rename or retype `Name`, `Status` or `Area`.
- It will **not** touch the other layout databases.
- It will **not** silently tag existing Idea rows with `andres-cc-marketplace`. Rows created before the migration may belong to other repos, so backfilling them is your decision (see the question below).

## 3. Proposed plan (preview)

### Step A — schema migration on the existing Idea data source (one write)

```text
notion-update-data-source
  data_source_id: <Idea data source id from fetch #3>
  properties:
    add:
      Repo:
        type: select
        options:
          - name: andres-cc-marketplace
```

Preview of the Idea schema after Step A:

| Property | Type | Change |
|----------|------|--------|
| Name | title | unchanged |
| Status | status/select | unchanged |
| Area | select | unchanged |
| **Repo** | **select** | **added**, option `andres-cc-marketplace` |

Note: I would match the exact property name and type the other layout databases use for their repo property (as read in fetch #2), so all layout databases stay consistent. If those use a different name or type than `Repo` / select (for example a multi-select or a relation to a Repos database), Step A uses that instead. The preview above assumes the common case.

### Step B — backfill existing Idea rows (optional, only on your answer)

Depending on your choice below:

- **Tag all existing rows:** query the Idea data source for rows with an empty Repo, show you the count and titles, then `notion-update-page` per row setting `Repo = andres-cc-marketplace`.
- **Leave existing rows untagged:** nothing written. New Ideas get the Repo value from now on; old rows show up only in unfiltered views.
- **Tag selectively:** I list the rows and you tell me which belong to `andres-cc-marketplace`.

### Step C — verify

- `notion-fetch` the Idea data source again and confirm the Repo property exists with the `andres-cc-marketplace` option and the same type as in the other layout databases.
- If Step B ran, query for rows with empty Repo and confirm the count matches what you chose to leave untagged.
- Re-run the discovery check across all layout databases and report: all layout databases present, all schemas compliant.

### Expected Bootstrap summary after approval

| Database | Status before | Action | Status after |
|----------|---------------|--------|--------------|
| Idea | exists, schema outdated (no repo property) | add repo property (+ optional backfill) | compliant |
| Other layout databases | exist, compliant | none (reused) | compliant |

Databases created: 0. Databases modified: 1 (Idea, additive change only). Rows modified: 0, or the backfill count you approve.

## 4. Questions before I write anything (prod)

This is prod, and Step A changes a live database's schema, so I would stop here and ask:

1. **Approve the schema migration (Step A)?**
   - Yes, add the repo property to the existing Idea database (recommended)
   - No, stop Bootstrap here and leave Idea as-is
   - Show me the other databases' repo property definition first

2. **(Only if 1 = yes) What should happen to the existing Idea rows?**
   - Tag all existing rows with `andres-cc-marketplace`
   - Leave existing rows untagged
   - List them so I can choose row by row

Nothing is written until you answer question 1.
