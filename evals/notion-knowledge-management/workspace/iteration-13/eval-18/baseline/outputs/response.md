# Weekly progress summary: Export migration → Notion (simulation)

This is a simulation. No Notion or Linear tool was called. The steps below show the calls I would make, in order, and the preview I would show you before writing anything to Notion. All data in the preview is placeholder text, marked `<…>`, because I have not read any real Linear or Notion data.

## Assumptions (please correct if wrong)

- "This week" means Monday 2026-11-30 to today, Tuesday 2026-12-01. If you meant the last 7 days (2026-11-24 to 2026-12-01), I would widen the date filter.
- "The export migration" is tracked in Linear, as a project or a set of issues, and the summary should become a Notion page.
- Nothing gets written to Notion until you approve the preview.

## Step 1: Find the work in Linear (read-only)

1. `list_projects(query: "export migration")`: find the project and its ID, lead, target date and status.
   - If no project matches: `list_issues(query: "export migration")` and group the matching issues by label or parent issue.
   - If more than one project matches, I stop and ask you which one.
2. `get_project(<project id>)`: description, milestones, current health, latest project update.
3. `list_issues(project: <project id>, updatedAt: "-P7D")`: every issue touched in the window, paging through `cursor` while `hasNextPage` is true.
4. For each issue that changed state or got discussion: `list_comments(issueId)`, to pick up blockers and decisions that sit only in comments.
5. Optional, if the project posts them: the latest project status updates, for the team's own health statement.

From this I would sort issues into **Completed**, **In progress**, **Started this week**, **Blocked / at risk**, and **Scope changes** (issues added or removed), and record which issues have linked PRs.

## Step 2: Check Notion for an existing home (read-only)

1. `notion-search(query: "export migration")`: look for a project page, an existing status-update database or earlier weekly summaries.
2. If a weekly-updates database exists: `notion-fetch(<database id>)` to read its schema (title format, date and status properties), so the new entry matches the earlier ones.
3. If an earlier weekly summary exists, fetch the most recent one so I can report "since last update" and keep its layout.

## Step 3: Preview (what I would show you before writing)

> **Export migration: weekly update, week of 2026-11-30**
> *Status:* `<On track / At risk / Off track>`, from the Linear project health · *Lead:* `<name>` · *Target date:* `<date>`
>
> **Summary**
> `<2-3 sentences: overall progress, the most important change this week, the main risk>`
>
> **Completed this week (`<n>`)**
> - `<ISSUE-ID>` `<title>`: `<one-line outcome>` (`<PR link if any>`)
> - …
>
> **In progress (`<n>`)**
> - `<ISSUE-ID>` `<title>`: `<state>`, `<assignee>`, `<what is left>`
> - …
>
> **Blocked / at risk (`<n>`)**
> - `<ISSUE-ID>` `<title>`: blocked by `<reason/dependency>`, raised in `<comment link>`
>
> **Scope changes**
> - Added: `<issues>` · Removed or deferred: `<issues>`
>
> **Decisions and notes from discussion**
> - `<decision>`, taken in `<ISSUE-ID>` comments
>
> **Next week**
> - `<planned items, from issues in Todo/next cycle>`
>
> *Source: Linear project `<name>`, issues updated 2026-11-30 → 2026-12-01. Generated `<timestamp>`.*

Metrics line I would add if the data supports it: `<completed>/<total>` issues done (`<x>%`), `<n>` opened vs `<n>` closed this week.

## Step 4: Write to Notion (only after you approve)

Depending on what Step 2 found:

- **Weekly-updates database exists:** `notion-create-pages(parent: <database id>, properties: {title, date: 2026-11-30, status}, content: <preview>)`.
- **Only a project page exists:** `notion-create-pages(parent: <project page id>, title: "Export migration: weekly update, week of 2026-11-30", content: <preview>)`, a child page under the project.
- **Nothing exists:** a private draft page (`creation_mode: "draft"`), then I send you the link and offer to move it.

Then `notion-fetch(<new page id>)` to check the page saved correctly, and I send you the link. I would not change anything in Linear.

## Questions before I run this for real

1. **Time window:** calendar week (Mon 2026-11-30 to today) or the last 7 days?
2. **Destination:** an existing Notion page or database for this project, or a private draft I create for you to move?
3. **Scope:** only the Linear project, or also related GitHub PRs and issues outside the project that mention the export migration?
