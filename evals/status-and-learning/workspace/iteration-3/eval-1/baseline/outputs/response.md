# CSV Export Project: Progress Summary to Notion (baseline)

## What I could and could not do

- **Source data:** I found nothing about a "CSV export project" in the local repository (searched outside `evals/` and `.git`). The real progress data lives in Linear (issues, project status) and possibly in Notion, and both connectors are unavailable in this environment. I can't read the actual progress, so the summary below is a **template with placeholders**. I did not invent any figures.
- **Notion write:** I did not perform it, because the Notion tools are denied here. The draft page below is what I would create.

## What I would do with live access

1. In Linear, find the project (`list_projects` with query "CSV export") and pull its issues with `list_issues` for that project, grouped by status. Also read the project's status updates and target date.
2. Optionally check GitHub for linked PRs (merged and open) for the delivery evidence.
3. In Notion, search for an existing "CSV export" project page or status database (`notion-search`):
   - If one exists, append a dated status section to it, or add a row to its status database.
   - If none exists, create a private draft page (`creation_mode: "draft"`), share the link, and offer to move it.
4. Fill in the draft below with real numbers, then return the Notion link.

## Draft Notion page

**Title:** CSV Export: Status Update (2026-11-30)

**Overall status:** [On track / At risk / Off track]. Target date: [date]

### Summary
[2-3 sentences: where the project stands, what changed since the last update.]

### Progress
| Status | Count | Notable items |
|---|---|---|
| Done | [n] | [e.g. LIN-xxx: export endpoint] |
| In progress | [n] | [ ] |
| Todo / Backlog | [n] | [ ] |
| Blocked | [n] | [ ] |

Completion: [done / total] issues ([x]%).

### Completed since last update
- [Issue ID: title (PR link)]

### In progress
- [Issue ID: title, owner, expected completion]

### Risks and blockers
- [Blocker, impact, owner, mitigation]

### Decisions and learnings
- [Decision made, with its reasoning]
- [Lesson learned, e.g. encoding/delimiter edge cases, large-export performance]

### Next steps
- [ ] [Action, owner, due date]

### Sources
- Linear project: [link]
- Related PRs: [links]

## Next step for you
Let me know where the project lives (the Linear project name or URL, or an existing Notion page) and enable the Linear and Notion connectors. I'll then fill in this draft with real data and publish it to Notion.
