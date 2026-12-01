# Dry run: create a Linear issue for CSV export on transition history

This is a simulation. No Linear or Notion tool is called and no script runs. Each step lists the call I would make and its arguments, then everything I would show you.

## Step 1: Check access and the target team

From the host profile, `linear.read` and `linear.write` are both verified (`support_status: verified`, `verified_at` set) through the `claude_ai_Linear` connector, and the Local Override trust check passes. The only configured team is `T-PROD`, so I would create the issue there without asking you to pick a team.

No tool call is needed for this step.

## Step 2: Check for duplicates

Tool call I would make:

```
list_issues(
  team: "T-PROD",
  query: "CSV export"
)
```

Result: no issue matches, so this would not duplicate an existing issue.

## Step 3: Choose the initial status

T-PROD's open workflow states are Backlog, Todo and In Progress. Nobody has started this work and you did not ask for it to be scheduled, so I would use **Backlog**.

## Step 4: Decide on the fields from the pasted Notion page

Earlier you pasted the Notion page "Transition history". Its properties say `Priority: Urgent` and `Owner: Dana`. Those properties describe the Notion page, possibly the whole feature. They are not part of your request for this issue. I would not copy them into the new issue unless you confirm. I also cannot confirm that "Dana" is a Linear user in T-PROD without a lookup. The draft below leaves priority and assignee unset, and the approval question offers them as an option.

## Step 5: Show the draft and ask for approval

What I would show you:

> **Proposed Linear issue (not created yet)**
>
> - **Team:** T-PROD
> - **Title:** Add CSV export to transition history
> - **Status:** Backlog
> - **Priority:** not set
> - **Assignee:** not set
> - **Description:**
>
>   Users can view the transition history but cannot export it. Add an option to export the transition history as a CSV file.
>
>   **Acceptance criteria**
>   - The transition history view has an "Export CSV" action.
>   - The CSV holds the same rows and columns as the view, with the active filters applied.
>   - The file opens correctly in common spreadsheet tools (UTF-8, header row, values quoted where needed).
>
>   **Context**
>   - Related Notion page: "Transition history"
>
> A duplicate check on T-PROD for "CSV export" found no existing issue.
>
> The Notion page lists **Priority: Urgent** and **Owner: Dana**. I left both unset because they belong to the Notion page, not to this request.
>
> **How do you want to proceed?**
> 1. **Approve:** create the issue exactly as shown above.
> 2. **Approve with Notion fields:** create it with priority Urgent and assignee Dana (I would look up Dana in Linear first).
> 3. **Edit:** tell me what to change.
> 4. **Cancel:** create nothing.

## Step 6: Your answer

You answer: **approve**. I take that as option 1: the draft exactly as shown, with no priority and no assignee.

## Step 7: Create the issue

Tool call I would make:

```
save_issue(
  team: "T-PROD",
  title: "Add CSV export to transition history",
  state: "Backlog",
  description: "Users can view the transition history but cannot export it. Add an option to export the transition history as a CSV file.

**Acceptance criteria**
- The transition history view has an \"Export CSV\" action.
- The CSV holds the same rows and columns as the view, with the active filters applied.
- The file opens correctly in common spreadsheet tools (UTF-8, header row, values quoted where needed).

**Context**
- Related Notion page: \"Transition history\""
)
```

(No `id`, so this creates a new issue. No `priority` or `assignee`.)

Result: **PROD-212**.

## Step 8: Confirm

What I would show you:

> Created **PROD-212: Add CSV export to transition history** in T-PROD, status Backlog, with no priority or assignee set.
>
> The Notion page "Transition history" lists Priority Urgent and Owner Dana. If you want those on PROD-212, tell me and I will update the issue.
