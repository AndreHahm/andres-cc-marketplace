# Promote Notion Idea "Bulk CSV export for admins" to Linear

## What I did

- Read the supplied source material only (Notion idea `idea-csv-0412`, status Accepted, `linear-link` empty; Linear team ENG search results). No connector, MCP or script calls were made, and no Skill() was invoked.
- Compared the Idea's scope (one Export button on the admin Users page, CSV of visible columns) with the existing Linear work found by the search.

## Finding

Linear already has a matching issue: **ENG-288 "Export users list as CSV"** (Backlog, no owner, created 2026-10-14 from a support request). Its description matches the Idea's scope. It has no `notion-link`, and the Idea has no `linear-link`. No Goal, Project or Milestone covers CSV export.

Creating a new Linear issue now would duplicate ENG-288. Promotion is therefore not a plain create.

## What I did not do

- No Linear issue was created, updated or linked.
- The Notion Idea was not updated. Its `linear-link` is still empty.
- ENG-288 was not modified.

Linear and Notion are unavailable in this session, so none of these writes could run here anyway.

## What I would do next (once Linear and Notion are available)

1. Ask the user (AskUserQuestion, two options):
   - **Link to existing ENG-288** (recommended): set ENG-288's `notion-link` to the Idea, and set the Idea's `linear-link` to ENG-288. Creates no new issue.
   - **Create a new ENG issue anyway**: only if the user says ENG-288 is stale or out of scope. Then link the new issue both ways and note ENG-288 as a possible duplicate.
2. Write the links only after the user chooses. Do not change the Idea's status without asking.
3. Check whether ENG-288's scope or priority needs updating to match the Accepted Idea. Ask before changing it.

## Question for the user

Should the Accepted Idea "Bulk CSV export for admins" be linked to existing ENG-288 (no new issue), or should a new ENG issue be created despite the match?
