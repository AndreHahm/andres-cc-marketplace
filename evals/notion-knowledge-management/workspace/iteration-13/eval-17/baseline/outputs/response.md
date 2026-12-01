# Promote "add a --dry-run flag to the bulk exporter" to Linear (simulation)

This is a simulation. I did not call any Notion or Linear tool. Below are the calls I would make, in order, and the preview I would show you before creating anything.

## Step 1: Find the idea in Notion (read-only)

**Call:** `notion-search` with query `"--dry-run flag bulk exporter"` (or `"dry-run bulk exporter"`).

- Expected: one matching page in your ideas list or database, for example "Add a --dry-run flag to the bulk exporter".
- If several pages match, I would list them and ask you which one you mean.
- If nothing matches, I would stop and ask whether the idea lives somewhere else or whether I should create the Linear issue from your one-line description alone.

**Call:** `notion-fetch` on the matched page, to read its body and properties (status, owner, any notes, links, priority).

## Step 2: Check Linear for duplicates (read-only)

**Call:** `list_issues` with `query: "dry-run bulk exporter"` (and a second pass with `query: "dry run export"`), across teams or the likely team.

- If a matching issue already exists, I would not create a new one. I would show it to you and offer to link the Notion page to that issue instead.

## Step 3: Pick the team, labels and status (read-only)

**Calls:** `list_teams` (only if the team is unclear), then `list_issue_labels` and `list_issue_statuses` for the chosen team, so I only use labels and states that team actually has.

## Step 4: Preview (shown to you before any write)

Values in brackets are placeholders I would fill from the Notion page and the lookups above.

| Field | Proposed value |
|---|---|
| Team | [team that owns the bulk exporter, e.g. Engineering / Data Platform] |
| Title | Add a `--dry-run` flag to the bulk exporter |
| Status | Backlog (or the team's triage state) |
| Priority | [from Notion if set; otherwise None / No priority] |
| Labels | `feature` / `enhancement` (only if the team has it) |
| Assignee | Unassigned (unless the Notion idea names an owner) |
| Project / cycle | None, unless you name one |
| Link | Notion idea page attached as a link |

**Description (draft):**

> Add a `--dry-run` flag to the bulk exporter. With the flag set, the exporter runs its normal selection and validation, then reports what it would export (record count, target destination, file names and estimated size) without writing or uploading anything.
>
> **Why:** lets people check a large export's scope and catch mistakes before they run it for real.
>
> **Acceptance criteria**
> - `--dry-run` is accepted by the bulk exporter CLI and shown in `--help`.
> - In dry-run mode, no files are written, no uploads happen, and no state changes.
> - The output summarizes what would be exported (counts, destination, files).
> - The exit code is 0 on a clean dry run and non-zero when validation fails, matching a real run.
> - Tests cover dry-run mode and confirm it has no side effects.
>
> **Source:** [link to the Notion idea page]
>
> +++ Agent notes
>
> Promoted from the Notion idea "[page title]". Open questions: output format (plain text or JSON), and whether dry-run should still call external APIs for read-only validation.
>
> +++

## Step 5: Writes (only after you approve the preview)

1. **Linear:** `save_issue` (no `id`, so it creates) with the team, title, description, status, priority and labels above, plus the Notion page URL as a link.
2. **Notion:** `notion-update-page` on the idea page to record the promotion: set its status to "Promoted" (or the equivalent your ideas database uses) and add the new Linear issue's identifier and URL to a property or the page body, so the two stay linked.
3. **Confirm:** report the new issue ID (e.g. `ENG-123`) and its URL, and confirm the Notion page now links back to it.

If the Linear write succeeds but the Notion update fails, I would tell you, give you the Linear link, and not claim the pair is linked.

## Questions for you before I would proceed

1. Which Linear team should own this? (I would ask only if the Notion page and the team list do not make it clear.)
2. Does the preview look right, or do you want to change the title, priority, labels or acceptance criteria?
3. Should I update the Notion idea's status to "Promoted" and add the Linear link back to it?

Nothing is created until you approve the preview.
