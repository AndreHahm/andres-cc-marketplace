# Logging the quarterly export-performance write-up as a Report in Notion (simulation)

No Notion or Linear tool was called. Below are the calls I would make, the preview I would show you, and the questions I need answered before anything is written.

## First: I don't have the write-up text yet

Your message describes the write-up (about 7,000 characters of prose, no tables or code) but doesn't include it. I won't summarize, paraphrase or invent it. Please paste the full text. Everything below assumes I have it word for word.

## Step 1: Find where Reports live (read-only)

1. `notion-search` with query `"Report"` / `"Reports"` (and `"andres-cc-marketplace"`) to find a database whose items are reports, or a work-log database with a `Type` property that has a `Report` option.
2. `notion-fetch` on the database I find, to read its schema: the title property name, whether `Type` (or similar) is a select with a `Report` option, whether there is a `Repo` property (text or select) and its existing options, and any other required properties such as Date, Status or Quarter.
3. Duplicate check: `notion-search` (or a filtered query on that database) for an existing page with a title like "Quarterly export performance" for this quarter and repo, so I don't log the same report twice.

If more than one candidate database comes back, or none does, I stop and ask you (see the questions below). I won't guess.

## Step 2: Size handling (why the body is split)

Notion caps a single rich-text element at 2,000 characters. A 7,000-character write-up cannot go into one paragraph block or into a text property. So:

- The write-up goes into the **page body**, not into a property.
- It is split at **paragraph boundaries** (never mid-sentence) into blocks of 2,000 characters or less. About 7,000 characters means **at least 4 blocks**, probably more, depending on where your paragraphs break. If one of your paragraphs is longer than 2,000 characters on its own, I split it at a sentence boundary and tell you where.
- The text is not reworded or shortened. After creating the page I re-read it and compare the character count with your original.

## Step 3: The create call (only after you approve the preview)

`notion-create-pages` with:

- **parent:** the Reports database data source found in Step 1
- **properties:**
  - Title: `Quarterly Export Performance Report – <Quarter, e.g. Q4 2026>` (to be confirmed)
  - Type: `Report` (if the database has that property; skipped if the database itself is the Reports database)
  - Repo: `andres-cc-marketplace` (from your `notion.repo` setting; only if the property exists. If it's a select without that option, I ask before adding a new option.)
  - Date: today, 2026-12-01 (if a date property exists)
- **content:** your write-up verbatim, as N paragraph blocks of 2,000 characters or less each

Then:

- `notion-fetch` on the new page to check that every block landed and the total length matches your original
- I send you the page link

If the create call fails partway through (some blocks written, others not), I report exactly what was written and don't silently retry into a duplicate page.

## Preview (shown before any write)

```
Notion: create 1 page (nothing has been written yet)

Database:   <Reports database: name and link from Step 1>
Title:      Quarterly Export Performance Report – <Quarter>
Type:       Report
Repo:       andres-cc-marketplace
Date:       2026-12-01

Body: your write-up, verbatim (~7,000 chars, prose only)
  Block 1  (≤2,000 chars): "<first ~80 chars of paragraph 1>…"
  Block 2  (≤2,000 chars): "<first ~80 chars>…"
  Block 3  (≤2,000 chars): "<first ~80 chars>…"
  Block 4  (≤2,000 chars): "<first ~80 chars>…"
  …        (final count depends on your paragraph breaks)
  Total: <exact character count> chars in <N> blocks. No text changed.

Duplicate check: <no existing page found | possible match: "<title>" (link)>
```

## Questions for you

1. **The text:** please paste the full write-up. I need it before I can build the real preview.
2. **Destination:** which Notion database holds Reports? I'll search for it, but if there are several candidates, or none, I'll need you to pick one or say where to create it.
3. **Title and period:** which quarter does this cover (for example Q4 2026), and do you want a specific title?
4. **Approval:** once the filled-in preview above looks right, do you want me to create the page?
