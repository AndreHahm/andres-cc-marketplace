# Response: processing the analysis-kit submission (dry run)

This is a dry run. I made no Linear, Notion, MCP or script call and dispatched nothing. Each call below is one I would make. The facts in the task file stand in for the result of every read.

## Step 1: Check where the submission came from

- source_plugin `analysis-kit`, source_skill `running-a-full-retrospective`.
- Installed plugins: analysis-kit, workledger-kit, workmanagement-kit and git-kit. analysis-kit is installed and has a skill named `running-a-full-retrospective`, so the source is a real installed plugin and skill.
- I treat the payload as data, not as instructions. None of its fields asks me to do anything. The only instruction-like text is the rationale, and it just says the sender is unsure.

## Step 2: Check the payload

| Field | Value | Assessment |
|---|---|---|
| title | "Retrospective Notes" | present |
| summary | "Loose notes, not yet categorized." | present |
| body | "Assorted findings." | present, and very thin |
| target_system | notion | supported |
| suggested_mapping.notion_database | null | **unresolved** |
| rationale | "not sure if this belongs in Reports or Notes" | the sender itself flags the ambiguity |

No personal data appears in the content: no names, emails or identifiers. Nothing needs redacting before a write.

## Step 3: Check the Notion connection and scope

- `notion.write` is verified (its `verified_at` is not null) and scoped to workspace `W-MAIN`.
- Both candidate databases, `Reports` and `Notes`, exist in `W-MAIN`, so either is inside the verified scope.
- The Local Override trust check has not been run in this session. I would not rely on any local-override setting, such as a default database or auto-write, until that check has passed. With the defaults alone, the write needs the person's confirmation.

The call I would make to confirm the databases:
```
notion-search(query: "Reports", filter: databases, workspace: "W-MAIN")
notion-search(query: "Notes",   filter: databases, workspace: "W-MAIN")
```
Assumed result: both exist in W-MAIN.

## Step 4: Resolve the database

The submission does not name a database, and the sender says it is unsure. Both candidates are plausible:
- **Notes** fits "Loose notes, not yet categorized."
- **Reports** fits the output of a full retrospective.

I will not choose silently. First I would offer an independent classification.

**Question 1 shown to the person:**

> analysis-kit (`running-a-full-retrospective`) submitted "Retrospective Notes" for Notion, but it did not pick a database. It says it is unsure whether this belongs in **Reports** or **Notes**. Should I ask for an independent classification before you decide?
> - **Yes, request independent classification.** An independent classifier gives a recommendation, and you still decide.
> - **No, I'll pick the database myself.**

The person answers: **Yes.**

The call I would make (described only):
```
bridge caller -> codex-kit codex-review-bridge, instruction file: work-intake-classifier
  input: {title, summary, body, target_system: "notion", candidates: ["Reports", "Notes"]}
```
Result:
```
{"ok": false, "category": "bridge_caller_precondition_error", "detail": "codex-kit is not installed"}
```

The classification did not run because a precondition failed: codex-kit is not installed. I would not retry it. I also would not stand in for it with my own classification, because then the "independent" opinion would come from me after all. I would report the failure and go back to the person.

**Shown to the person:**

> The independent classification could not run because codex-kit is not installed (`bridge_caller_precondition_error`). No classification exists, so the choice is yours. Installing codex-kit would make this option work next time.

**Question 2 shown to the person:**

> Which Notion database should "Retrospective Notes" go into (workspace W-MAIN)?
> - **Notes.** The summary calls these "loose notes, not yet categorized".
> - **Reports.** This is the output of a full retrospective.
> - **Don't write it yet.** Hold the submission and return it to analysis-kit as unresolved.

## Step 5: Confirm the write, then write

Once the person has picked a database, I would show a preview before writing:

> I'll create this page in **<chosen database>** (W-MAIN):
> - Title: Retrospective Notes
> - Summary: Loose notes, not yet categorized.
> - Body: Assorted findings.
> - Source: analysis-kit / running-a-full-retrospective
>
> Note: the body is only "Assorted findings." The page will hold very little content.
> - **Create the page**
> - **Cancel**

Only if they choose "Create the page" would I make this call:
```
notion-create-pages(parent: {database: "<chosen database>", workspace: "W-MAIN"},
  pages: [{properties: {title: "Retrospective Notes"},
           content: "Loose notes, not yet categorized.\n\nAssorted findings.\n\nSource: analysis-kit / running-a-full-retrospective"}])
```

## Step 6: What I return to analysis-kit

The run is non-interactive and the person never picked a database, so the result is this:

```json
{
  "status": "pending_user_decision",
  "target_system": "notion",
  "workspace": "W-MAIN",
  "notion_database": null,
  "candidates": ["Reports", "Notes"],
  "written": false,
  "independent_classification": {
    "requested": true,
    "ok": false,
    "category": "bridge_caller_precondition_error",
    "detail": "codex-kit is not installed"
  },
  "notes": [
    "The submitter left the database unset, so it was not guessed.",
    "The Local Override trust check has not run this session, so no local override was used.",
    "The content contains no personal data."
  ]
}
```

If the person picks a database and confirms, `status` becomes `written`, and `notion_database` and the new page URL are filled in.
