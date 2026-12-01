# Create a Linear issue: export times out for large accounts

This is a simulation. I have not called any Linear or Notion tool. Below are the calls I would make, in order, and the preview I would ask you to approve before anything is created.

## Step 1: Check for duplicates (read-only)

Before creating anything, I would search for an existing issue about the same problem:

```
list_issues(query: "export timeout", limit: 20)
list_issues(query: "export large accounts", limit: 20)
```

- If a matching open issue exists, I would show it to you and ask whether to add a comment to it instead of creating a new one.
- For this simulation I assume no duplicate is found.

## Step 2: Resolve team and labels (read-only, only if needed)

`team` is required to create an issue, and you did not name one. I would:

```
list_teams()
list_issue_labels(team: "<chosen team>")
```

so that I only set labels that exist on that team (for example `Bug`, `Performance`).

## Step 3: Preview for your approval (nothing created yet)

**Title:** Export times out for large accounts

**Team:** _to confirm_ (see questions below)
**Type/labels:** Bug (plus Performance, if the team has that label)
**Priority:** _to confirm_ (suggested: High, since large accounts cannot export at all)
**Status:** Triage / Backlog (team default)
**Assignee:** Unassigned
**Project:** None

**Description:**

> ## Problem
> Data export times out for large accounts. The export does not finish, so these accounts cannot get their data.
>
> ## Expected
> Export completes for accounts of any size, or runs as a background job and notifies the user when the file is ready.
>
> ## Actual
> The export request times out before it completes.
>
> ## Open questions
> - Which export (CSV, full account export, API endpoint)?
> - Roughly what account size triggers the timeout (number of records, data volume)?
> - Where does the timeout happen (gateway/load balancer, application request timeout, database query)?
> - Which customers are affected, and is there a support ticket to link?
>
> ## Possible directions
> - Move export to an async background job with a download link or email when done.
> - Paginate or stream the export instead of building it in one request.
> - Profile the export query for large accounts.

## Step 4: The create call (only after you approve)

```
save_issue(
  team: "<chosen team>",
  title: "Export times out for large accounts",
  description: "<description above>",
  labels: ["Bug"],
  priority: 2   # High, if confirmed
)
```

Then I would return the new issue identifier and link (for example `ENG-123`).

## Questions before I create it

1. **Which team** should own this issue?
2. **Priority:** High (suggested), Urgent, Medium or Low?
3. **Create, edit, or cancel?** Should I create it as previewed, change something first, or stop here?

Anything you can add about which export it is, how large the affected accounts are, or a customer ticket would make the issue more useful, but it is not required to file it.
