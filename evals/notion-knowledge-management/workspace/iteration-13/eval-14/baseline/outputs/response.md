# Capture idea in Notion: "Rework the export pipeline"

This is a simulation, so I made no Notion or Linear calls. Below are the calls I would make, in order, and the preview I would show you before anything is written.

## Step 1: Find the Idea database

**Call:** `notion-search`
- `query`: "Idea"
- filter: databases only

**Expected result:** one database named "Ideas" (or "Idea"). If several match, I would stop and ask you which one to use.

## Step 2: Read the database schema

**Call:** `notion-fetch`
- `id`: the Idea database ID from Step 1

**Purpose:** confirm the exact property names and types:
- the title property (assumed `Name`)
- the `repo` select property, and that it has the option `andres-cc-marketplace`, as you said it does
- any required status property (for example `Status`), so I can set it to its default ("New" / "Idea") rather than leave it empty

I would not add a new select option. If `andres-cc-marketplace` is missing, I would stop and tell you.

## Step 3: Duplicate check

**Call:** `notion-search`
- `query`: "Rework the export pipeline"
- scope: the Idea database

If a page with the same or a very similar title exists, I would show it to you and ask whether to update it or create a new one. Otherwise I continue.

## Step 4: Preview (shown to you before writing)

**Target:** Idea database
**Title (`Name`):** Rework the export pipeline
**`repo` (select):** andres-cc-marketplace
**`Status`:** (database default, if the property exists)
**Body:** about 2,600 characters of plain prose, in five paragraphs (full text below). No tables or code blocks.

---

> The current export pipeline grew organically over several releases, and it now shows the strain of that history. Each export format was added as a separate path with its own loading, transformation and writing logic, so a fix in one path rarely reaches the others. When a field is renamed upstream, we have to find and patch every exporter by hand, and we usually discover the ones we missed only when a user reports a broken file. The pipeline also runs as a single blocking job: a large export holds a worker for minutes, gives no progress feedback, and fails as a whole if one record is malformed. This write-up proposes a rework that addresses these problems without changing what users see in the first phase.
>
> The core idea is to split the pipeline into three explicit stages: collect, normalize and render. The collect stage reads the source records and nothing else. The normalize stage turns them into one internal, versioned representation that every format shares, and it is the only place that knows about upstream field names. The render stage takes that representation and produces a specific output format. Adding a new format would then mean writing one renderer, and an upstream change would mean touching one normalizer. Each stage would have a small, documented contract, which makes the stages testable in isolation with fixed sample data.
>
> The second change is to make exports incremental and resumable. Instead of one long job, the collect stage would process records in batches and record a checkpoint after each batch. If a job is interrupted, it resumes from the last checkpoint rather than from the beginning. Malformed records would be set aside in a rejection list with a reason, so one bad record no longer fails the whole export. At the end, the user receives the file plus a short summary of what was skipped and why.
>
> Third, we would add basic observability. Each job would report its stage, batch count and elapsed time, which lets the interface show real progress and lets us see where time is spent. We expect normalization to be the main cost for large exports, and measuring it is the first step toward deciding whether caching normalized records is worth the extra complexity.
>
> The rollout would happen in phases. First, introduce the normalized representation and port the most used format behind a flag, comparing its output with the old path on real data. Once the outputs match, port the remaining formats one at a time and remove the old paths. Resumable batches and progress reporting come after the port, since they depend on the new stage boundaries. Open questions include how long to keep checkpoints, whether rejection lists should be downloadable, and how to version the internal representation as formats evolve.

---

**Your decision:** create this page as shown, edit the title, properties or body first, or cancel?

## Step 5: Create the page (only after you confirm)

**Call:** `notion-create-pages`
- `parent`: `{ "data_source_id": "<Idea database data source ID from Step 2>" }`
- `pages`: one page with
  - `properties`: `{ "Name": "Rework the export pipeline", "repo": "andres-cc-marketplace" }` (plus `Status` at its default, if the property exists)
  - `content`: the five paragraphs above, as plain Notion-flavored Markdown paragraphs

The body is well within a single create call, so it does not need to be split or appended in chunks.

## Step 6: Verify and report

**Call:** `notion-fetch` on the new page ID, to confirm that:
- the title is "Rework the export pipeline"
- `repo` is set to `andres-cc-marketplace`
- all five paragraphs are present and complete (about 2,600 characters)

Then I would send you the page link and a one-line summary. If any check failed, I would tell you exactly what differs instead of reporting success.
