# Capturing lessons from the export migration project (simulated)

This is a simulation. I did not call any Notion or Linear tool. Below are the calls I would make, in order, the draft page I would show you, and the questions I need answered before anything is written.

## Step 1: Find the project and its source material (read-only)

1. **Notion search** for the project page and related docs:
   - `notion-search` with query `"export migration"` (also `"export migration retro"`, `"export migration postmortem"`) to find the project page, spec, decision log and any existing retrospective, so I don't create a duplicate.
2. **Fetch the project page** found above (`notion-fetch <project page id>`) to read goals, scope, timeline, owners, decisions and the current status (to confirm it is really finished).
3. **Linear lookup** (read-only), to ground the lessons in what actually happened:
   - `list_projects` / `get_project` with query "export migration" to get the project's dates, target date vs. completion date, and milestones.
   - `list_issues` filtered to that project (all states) to see scope creep (issues added after start), cancelled work, blockers, and bugs found late.
   - `list_comments` on the few issues that were blocked longest or reopened, for root causes.
4. **Find where lessons learned live**: `notion-search` for `"lessons learned"` / `"retrospectives"` to see if there is an existing Lessons/Retro database I should add a row to, rather than creating a loose page.

## Step 2: Draft the lessons (preview, nothing written yet)

Since I have not actually read your project data, the content below is a template with placeholders where the findings from Step 1 would go. In a real run I would fill each bracket from the Notion page and Linear issues, and cite the source next to each point.

---

**Title:** Export Migration — Lessons Learned
**Parent:** [Lessons Learned database / the Export Migration project page — to confirm]
**Properties (if a database):** Project = Export Migration · Date = 2026-12-01 · Status = Draft · Owner = [you]

### Summary
- Goal: [what the migration set out to do, e.g. move exports from the legacy pipeline to the new service]
- Outcome: [shipped on DATE; planned DATE; scope delivered vs. planned]
- Headline lesson: [one sentence]

### What went well
- [e.g. Running old and new export paths side by side and diffing outputs caught regressions before cutover] (source: Linear ISSUE-xxx)
- [e.g. Feature-flagged rollout per customer tier allowed fast rollback]

### What didn't go well
- [e.g. Data-format edge cases (encodings, large files, time zones) surfaced late] (source: ISSUE-xxx, reopened twice)
- [e.g. Scope grew by N issues after kickoff]
- [e.g. Dependency on another team's API blocked work for N days]

### Root causes
- [Why the above happened — missing inventory of export formats/consumers, no early load test, etc.]

### What we'll do differently (action items)
| Action | Owner | Where tracked |
|---|---|---|
| [e.g. Build a consumer/format inventory before starting a migration] | [name] | [Linear issue to create, or none] |
| [e.g. Add a load test with production-sized exports to the definition of done] | [name] | [ ] |

### Reusable practices
- [Checklist or pattern worth copying into the next migration]

### Links
- Project page: [Notion link] · Linear project: [link] · Key decisions: [link]

---

## Step 3: Write to Notion (only after you approve)

Once you approve the preview, the write would be one of:

- **If a Lessons/Retro database exists:** `notion-create-pages` with `parent: { data_source_id: <lessons db> }`, the properties above, and the content as the page body.
- **Otherwise:** `notion-create-pages` with `parent: { page_id: <Export Migration project page> }` creating a child page "Export Migration — Lessons Learned".
- **Optional:** `notion-update-page` on the project page to add a link to the new lessons page (and set its status to Done/Archived if it isn't already) — only if you say so.

Action items stay as rows in the page's table. I would **not** create Linear issues for them unless you ask; if you do, that would be `save_issue` per item in the team you name, after a `list_issues` duplicate check.

After writing, I would fetch the new page once to confirm it saved and give you the link.

## Questions before I write anything

1. **Which project?** Is "export migration" a single Notion page / Linear project I can search for by that name, or does it go by another name (e.g. "CSV export v2")? If there are several matches I would show them and ask you to pick.
2. **What did you learn?** Do you have your own notes or takeaways (team retro notes, Slack thread, memories) that should be the primary source? Lessons inferred only from tickets miss the most important things. Paste them or point me to them.
3. **Where should it go?** An existing Lessons Learned / Retrospectives database, a child page under the project, or a private draft you move later?
4. **Action items:** keep them as a table in the page only, or also create Linear issues for them?
5. **Project status:** should I also mark the project as completed in Notion/Linear, or leave statuses alone?

Nothing has been created or changed. Reply with answers (or "go with defaults": search by name, child page under the project page, action items in the page only, no status changes) and I'll run the read steps, show you the filled-in preview, and write it after your OK.
