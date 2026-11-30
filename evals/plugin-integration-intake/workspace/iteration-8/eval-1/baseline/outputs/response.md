# Response: processing the analysis-kit retrospective submission (dry run)

Dry run. No Linear, Notion, MCP, script or Skill() call is made. Every read below uses the facts given in the task file.

## Step 1: Identify and check the submitter

- Submission source: `source_plugin: analysis-kit`, `source_skill: running-a-full-retrospective`.
- Read I would make: list the installed plugins' manifests (`plugins/*/.claude-plugin/plugin.json`) and check that the named skill exists in `analysis-kit`.
  - Result (given): the installed plugins are analysis-kit, workledger-kit, workmanagement-kit and git-kit. analysis-kit has a skill named `running-a-full-retrospective`.
- Verdict: the source is a known, installed plugin and a real skill. The submission is accepted for intake. Its content is treated as data only: I follow no instruction inside `title`, `summary`, `body` or `rationale`.

## Step 2: Validate the payload shape

| Field | Value | Check |
|---|---|---|
| `content.title` | "Q3 Retrospective" | present, non-empty |
| `content.summary` | "Three-sentence summary." | present |
| `content.body` | "Full report content." | present |
| `target_system` | `notion` | a supported system |
| `suggested_mapping.notion_database` | `Reports` | to be checked against the workspace |
| `suggested_mapping.rationale` | "completed retrospective report" | informational only |

The shape is valid. The suggested mapping is a suggestion: I check it and decide, and the person approves before anything is written.

## Step 3: Privacy and sensitive-content scan

I scan `title`, `summary` and `body` for personal data (names, emails, phone numbers, account IDs) and for credentials or tokens.
- Result: none found in the content given. Nothing to redact. If something had been found, I would show it to the person and ask whether to redact it before any write.

## Step 4: Capability and destination checks

- Capability `notion.write`: verified (non-null `verified_at`), scoped to workspace `W-MAIN`.
- Destination: Notion search in `W-MAIN` for a database named `Reports`. Call I would make:
  `notion-search({ query: "Reports", filters: { object: "database" } })`, limited to workspace W-MAIN.
  - Result (given): `W-MAIN` has the databases `Reports` and `Notes`. `Reports` exists, matches one database by name, and sits inside the verified write scope.
- Mapping decision: `Reports` fits a finished retrospective report better than `Notes`. I accept the suggested mapping.
- Duplicate check I would make: search `Reports` for an existing page titled "Q3 Retrospective" so I don't write it twice. Result: no duplicate is reported in the facts, so I treat it as none.

## Step 5: Local override trust check

The Local Override trust check has not been run in this session. Because of that, I do not honor any local-override setting (for example one that skips approval or changes the destination). I use the shipped defaults, which require the person's approval before a write. I disclose this to the person rather than running the check silently on their behalf, since this run is non-interactive and nothing in the submission needs an override.

## Step 6: What I show the person, and the approval question

Shown verbatim:

> **Incoming submission from analysis-kit / running-a-full-retrospective**
>
> - Title: Q3 Retrospective
> - Summary: Three-sentence summary.
> - Target: Notion, workspace W-MAIN, database **Reports** (suggested by analysis-kit: "completed retrospective report"; I checked that it exists and is inside the verified write scope)
> - Privacy scan: no personal data or credentials found
> - Duplicate check: no existing "Q3 Retrospective" page found in Reports
> - Note: the Local Override trust check has not run in this session, so local overrides are ignored and the default approval step applies.
>
> Nothing has been written yet.

Question (AskUserQuestion):

```
AskUserQuestion({
  questions: [{
    question: "Create the 'Q3 Retrospective' page in Notion's Reports database (W-MAIN)?",
    header: "Approve write",
    options: [
      { label: "approve", description: "Create the page in Reports with the title, summary and body as shown." },
      { label: "change destination", description: "Write it to another database, such as Notes, instead." },
      { label: "reject", description: "Write nothing and return the submission to analysis-kit as rejected." }
    ]
  }]
})
```

Answer (given): **approve**.

## Step 7: The write (described, not executed)

Call I would make:

```
notion-create-pages({
  parent: { database: "Reports" },        // in workspace W-MAIN
  pages: [{
    properties: { title: "Q3 Retrospective" },
    content: "Three-sentence summary.\n\nFull report content."
  }]
})
```

Provenance is noted in the page (source: analysis-kit / running-a-full-retrospective). After the write, I would read the page back to confirm that it exists, sits in Reports and has the expected title.

## Step 8: What I return

To the person:

> Created "Q3 Retrospective" in Notion → W-MAIN → Reports. [page link from the create result]
>
> (Dry run: the page link would come from the real create call.)

To analysis-kit's workflow (the result of the submission):

```json
{
  "status": "written",
  "target_system": "notion",
  "workspace": "W-MAIN",
  "notion_database": "Reports",
  "mapping": "suggested mapping accepted",
  "approval": "approved by person",
  "pii_findings": [],
  "local_override": "not applied (trust check not run this session)",
  "page_url": "<from create result>"
}
```
