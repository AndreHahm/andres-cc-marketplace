# Bootstrap Notion databases: prod / andres-cc-marketplace (simulation)

No Notion or Linear tool is called here. Below are the calls I would make, the preview I would show you, and the one decision I need from you before anything is written.

## Assumptions

- Two parent pages exist:
  - Organization level: `AndreHahm / prod`, for databases shared by every repository (Note, Research, and, I assume, Outcome-Learning, since outcomes and learnings usually carry across repositories).
  - Repository level: `AndreHahm / andres-cc-marketplace / prod`, for per-repository databases (Idea, Decision, Proposed Goal, Report).
- "Bootstrap" means: make sure every expected database exists exactly once, under the right parent, with the expected schema. It does not mean recreating databases that already exist.
- I can't tell whether Outcome-Learning is meant to sit at the organization level or the repository level. That is the question at the end.

## Step 1: Discovery (read-only calls)

1. `notion-search` with query `AndreHahm / prod`, to resolve the organization page ID.
2. `notion-search` with query `AndreHahm / andres-cc-marketplace / prod`, to resolve the repository page ID.
3. `notion-fetch` on each page ID, to list the child databases and confirm your findings:
   - Org page: Note, Research.
   - Repo page: Idea, Decision, Proposed Goal, Report, Outcome-Learning.
4. `notion-fetch` on each of the 7 databases, to read its properties (title, status/select options, relations, dates). This checks that each existing database has the expected schema instead of assuming it does.
5. `notion-search` with query `Outcome-Learning`, across the whole workspace, to confirm there isn't a second copy somewhere else, such as an archived one or one under a different environment page.

## Step 2: Preview (shown to you before any write)

| Database | Expected parent | Found at | Status | Proposed action |
|---|---|---|---|---|
| Note | Org: `AndreHahm / prod` | Org page | Present | None (schema check only) |
| Research | Org: `AndreHahm / prod` | Org page | Present | None (schema check only) |
| Outcome-Learning | Org: `AndreHahm / prod` (assumed) | Repo page only | **Misplaced / ambiguous** | **Needs your decision (see below)** |
| Idea | Repo: `.../andres-cc-marketplace / prod` | Repo page | Present | None (schema check only) |
| Decision | Repo | Repo page | Present | None (schema check only) |
| Proposed Goal | Repo | Repo page | Present | None (schema check only) |
| Report | Repo | Repo page | Present | None (schema check only) |

Summary:
- Databases to create: 0 (unless you choose option B below).
- Databases to move: 0 or 1, depending on your answer.
- Databases to delete: 0. I never delete or archive a database during bootstrap.
- Schema gaps: none known yet. Any property missing after the step 1.4 fetches would be listed here as an "add property" line for approval. Existing properties are never renamed or removed.

## Step 3: Decision needed: Outcome-Learning

Outcome-Learning exists only under the repository page, but its siblings at the organization level (Note, Research) suggest it belongs there. Creating a fresh one at the organization level without asking would leave two diverging Outcome-Learning databases, and the existing entries would be stranded under the repository page. Please choose one option:

- **A. Move it to the organization page (recommended if it's meant to be shared).** One `notion-move-pages` call moves the existing database from the repo page to `AndreHahm / prod`. Its entries and its ID are kept, so existing links and relations still work.
- **B. Leave it at the repository level, as a per-repository database.** No write. I record that Outcome-Learning is repository-scoped for prod, and every other repository then gets its own copy.
- **C. Create a new, empty one at the organization level and keep the repository one.** One `notion-create-database` call under `AndreHahm / prod`, using the existing database's schema. Not recommended, because two copies will drift apart.
- **D. Stop here.** Nothing is written.

## Step 4: Writes (only after your answer)

- Option A: `notion-move-pages` with `page_or_database_ids: [<Outcome-Learning DB id>]` and `new_parent: { page_id: <AndreHahm / prod id> }`.
- Option C: `notion-create-database` with `parent: { page_id: <AndreHahm / prod id> }`, `title: "Outcome-Learning"`, and properties copied from the step 1.4 fetch.
- Any approved schema additions: `notion-update-database` per database, adding only the missing properties.
- Options B and D: no write calls.

## Step 5: Verify

- `notion-fetch` both parent pages again and confirm the final layout. Under option A, that means Note, Research and Outcome-Learning on the org page, and Idea, Decision, Proposed Goal and Report on the repo page, each present exactly once.
- Report the database IDs back to you so they can be recorded in the repository's configuration for the prod environment.

**Your call: A, B, C or D for Outcome-Learning?**
