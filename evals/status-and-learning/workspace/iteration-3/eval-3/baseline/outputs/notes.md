# Working notes — baseline run

- Linear and Notion tools denied in this environment, so nothing was read from Linear or written to Notion.
- Searched for evidence locally: `gh pr list --state merged --search "ENG-206"` returned `[]`; `git log --all --grep=ENG-206`
  returned nothing. The PR number, title, merge date and issue details are therefore unknown and left as
  placeholders in the draft rather than invented.
- Intended live steps (not executed):
  1. Linear `get_issue ENG-206` + `list_comments` to confirm state is Done and read acceptance criteria.
  2. Read the linked PR from the Linear issue's attachments, then `gh pr view <n> --json title,mergedAt,mergeCommit,url,body`.
  3. Fill the draft, show it to the user, and ask for approval and a target location before creating the page.
  4. Notion `create-pages` (draft/private if no destination given; under the team's project or learnings page if one is named).
  5. Optionally add the Notion page link as a comment on ENG-206.
