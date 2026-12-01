# Dry run: propose a Q3 goal "get self-serve onboarding shipped"

Simulation only. No Notion or Linear tool is actually called, no script runs and nothing is dispatched. Each step below is what I would do, in order, with the exact arguments and the exact text shown to you.

## Step 1: Confirm Notion access and configuration

Given facts I rely on:
- The host profile lists `notion.read` and `notion.write`, both `support_status: verified` with a non-null `verified_at`, via the connector `claude_ai_Notion`. Reading and writing Notion is allowed.
- The Local Override trust check passes, so the local settings may be used.
- `notion.repo` = `andres-cc-marketplace`.
- `notion.databases.prod` resolves to the Proposed Goal database, `db-goal-prod`, and its `repo` select property has an `andres-cc-marketplace` option.

No tool call here: these are configuration facts, already given.

## Step 2: Read the target database schema

Tool call I would make:

```
notion-fetch
  id: "db-goal-prod"
```

Purpose: confirm the property names and types (title, `repo` select, quarter/timeframe property, status) before writing anything, so the create call uses real property names rather than guessed ones.

## Step 3: Check for a duplicate goal

Tool call I would make:

```
notion-search
  query: "self-serve onboarding"
  data_source_url / scope: db-goal-prod
```

Result (given): no Goal matches. No duplicate exists, so creating a new goal is appropriate.

## Step 4: Resolve the quarter

Today is 2026-12-01, so Q3 2026 (July to September 2026) has already ended. I read "Q3" as the next upcoming Q3, **Q3 2027 (2027-07-01 to 2027-09-30)**, and I state that assumption in the preview so you can correct it before anything is written.

## Step 5: Show the preview and ask for approval

What I would show you, verbatim:

> I searched the Proposed Goal database (`db-goal-prod`) for "self-serve onboarding" and found no existing goal, so this would be a new entry. Here is what I would create:
>
> | Field | Value |
> |---|---|
> | Title | Ship self-serve onboarding |
> | Database | Proposed Goal (`db-goal-prod`) |
> | Repo | andres-cc-marketplace |
> | Quarter | Q3 2027 (2027-07-01 to 2027-09-30) |
> | Status | Proposed |
> | Description | Get self-serve onboarding shipped, so new users can get started without manual help from the team. |
>
> Note: Q3 2026 has already passed, so I assumed you mean Q3 2027. If you meant a different quarter, or want to change the title or description, tell me before approving.
>
> Nothing has been written yet.

Question I would ask (via the AskUserQuestion tool):

```
AskUserQuestion
  question: "Create this goal in the Proposed Goal database?"
  header: "Approve goal"
  options:
    - label: "approve"      description: "Create the goal exactly as previewed."
    - label: "edit"         description: "Change the title, quarter or description first."
    - label: "cancel"       description: "Do not create anything."
```

Your answer (given): **approve**.

## Step 6: Create the goal

Tool call I would make:

```
notion-create-pages
  parent: { database_id: "db-goal-prod" }
  pages: [
    {
      properties: {
        "Name":    "Ship self-serve onboarding",
        "repo":    "andres-cc-marketplace",
        "Quarter": "Q3 2027",
        "Status":  "Proposed"
      },
      content: "Get self-serve onboarding shipped, so new users can get started without manual help from the team.\n\nTimeframe: Q3 2027 (2027-07-01 to 2027-09-30)."
    }
  ]
```

(Property names are the ones confirmed in Step 2; if the schema names them differently, I would use the schema's names.)

Result (given): page `goal-88` created.

## Step 7: Report back

What I would show you, verbatim:

> Done. I created the proposed goal **"Ship self-serve onboarding"** in the Proposed Goal database as page `goal-88`, with repo `andres-cc-marketplace`, quarter Q3 2027 and status Proposed. No duplicate existed beforehand. Nothing was created in Linear. If you want, I can break this goal into Linear issues or projects next.
