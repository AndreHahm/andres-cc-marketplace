# Bootstrap for `prod` (simulation, no Notion calls made)

**Inputs:** environment = `prod`, `notion.repo` = `andres-cc-marketplace`.

## What I found (from your search and query)

| Layout database | State | Action |
|---|---|---|
| Note | Found only at the **old repository-level path** `AndreHahm / andres-cc-marketplace / prod / Note`. Its data source already has a `repo` select with the option `andres-cc-marketplace`, but all 12 rows have an empty `repo` value. | Needs attention: reuse it, backfill `repo`, and decide about its location |
| All other layout databases | Fine | None, reused as-is |

So Bootstrap should **not** create a second Note database. Creating one would orphan the 12 existing notes and leave two Note databases in `prod`. The gap is that the 12 rows carry no `repo` tag yet, so any view or query that filters on `repo = andres-cc-marketplace` would miss all of them.

## Calls I would make (in order)

1. **Re-verify, read-only:**
   - `notion-search` for "Note" under the `prod` area, to confirm there is still exactly one Note database (the legacy one) and no other Note database at the current layout path.
   - `notion-fetch` on the Note database, to confirm the data source ID, that `repo` is a select property, and that the option `andres-cc-marketplace` exists. I would not add a select option, because it is already there.
   - Query the data source for rows where `repo` is empty, to confirm the count is still 12 and to capture their page IDs and titles for the preview.
2. **Write (only after you approve the preview below):**
   - For each of the 12 rows, `notion-update-page` with properties `{ "repo": "andres-cc-marketplace" }`. Only that property changes. Titles, bodies and other properties stay as they are.
3. **Location (only if you choose to relocate, see question 2):**
   - Move the Note database from the old repository-level path to the current `prod` layout location. Notion keeps the database ID and its rows when a database is moved, so links continue to work.
4. **Verify after writing:**
   - Query again: expect 0 rows with an empty `repo` and 12 rows with `repo = andres-cc-marketplace`.
   - Record the Note database's ID as the `prod` Note database in the Bootstrap result, next to the other layout databases.

## Preview (shown before any write)

```
Bootstrap plan: prod (repo: andres-cc-marketplace)

Layout databases
  Note     REUSE   AndreHahm / andres-cc-marketplace / prod / Note  (legacy repo-level path)
  <others> REUSE   unchanged, already correct

Schema changes
  none (repo select and option 'andres-cc-marketplace' already exist)

Row backfill: Note.repo  (empty -> 'andres-cc-marketplace')
  12 rows
  1.  <title 1>   (page id ...)
  2.  <title 2>   (page id ...)
  ...
  12. <title 12>  (page id ...)
  Only the 'repo' property changes. Nothing is deleted or created.

Location
  Option A: leave Note at the legacy path (no move)
  Option B: move Note to the current prod layout location (same database, same rows)

Not done
  no new Note database is created
  no rows outside these 12 are touched
```

I would fill in the real titles and page IDs from step 1's query. They are placeholders here because this is a simulation.

## Questions for you before anything is written

1. **Backfill:** should all 12 empty-`repo` notes be tagged `andres-cc-marketplace`? This assumes every note in that database belongs to this repository. That is likely, given where the database sits, but if any belong to another repository, tell me which ones to leave out.
2. **Location:** leave the Note database at the legacy repository-level path (Option A), or move it to the current `prod` layout location (Option B)?
3. **Go-ahead:** after those two answers, should I run the writes?

Until you answer, Bootstrap for `prod` stays at the read-only plan stage. No Notion page, database or property has been changed.
