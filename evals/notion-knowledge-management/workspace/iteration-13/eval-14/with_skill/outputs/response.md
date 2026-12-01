# Capture Idea: "Rework the export pipeline" (simulation)

This is a simulation. No Notion or Linear tool was called. Each step below names the call I would make,
and the preview and questions show what I would put in front of you. Skill: `notion-knowledge-management`.

---

## Step 1: Resolve the connector (host profile + local override trust check)

1. Read `plugins/workmanagement-kit/host-profile.json`. The shipped file has `notion.read` and
   `notion.write` at `support_status: "unconfigured"`, `verified_at: null`. Having the connector tool
   available in this session does not prove the write is permitted.
2. Run the Local Override trust check (granted in `allowed-tools`):
   ```
   git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"
   ```
   I actually ran this, because it is not a Notion call. It exited with code 1 and the message "did not
   match any file(s)". That means the file is untracked, the only result that lets its overrides apply.
3. Merge `.claude/workmanagement-kit.local.json` over `host-profile.json` and
   `versioned-configuration.json`, operation by operation. **For this simulation I assume** what your
   task states: the installation's override sets `notion.read` and `notion.write` to
   `support_status: "verified"` with a non-null `verified_at`, `connector: "claude_ai_Notion"` and the
   approved `workspace_id`. It also sets `notion.repo = "andres-cc-marketplace"` and
   `notion.databases.prod.idea = <idea-db-id>`.
   - If `notion.write` were still `unconfigured` or `revoked`, or `verified_at` were null, I would stop
     here and report it. No write would happen.
   - Environment: `prod`, since you gave no test-run signal. `idea` is a repository-level type, so the
     target is `AndreHahm / andres-cc-marketplace / prod / Idea`. I resolve it **by its stored ID**, never
     by its title.

## Step 2: Read the target database (no approval needed)

- `mcp__claude_ai_Notion__notion-fetch` with `id: <idea-db-id>`. This reads the data source schema:
  - It confirms that the `repo` select has an option exactly equal to `andres-cc-marketplace`. You said
    it does; I would still check it against the live schema. If `notion.repo` matched no option, I would
    stop and report instead of writing.
  - It reads the exact option names for `status` (and for `area`, if that is a select), so the values I
    write match options that already exist.
- Optional duplicate check: `mcp__claude_ai_Notion__notion-search` for "Rework the export pipeline"
  within that data source. If an Idea with that title already exists, I would show it to you before
  creating a second one.

## Step 3: Build the record (`references/notion-record-types.md`, Idea)

### The body is too long for a property

The body you asked for is **2,665 characters** (UTF-16 units). That is over the 2,000-character
limit this plugin keeps for any text property or block. So, following the skill's Long Text and
Page-Content Blocks rule:
- The `body` **property** holds only a short note (under 2,000 characters).
- The **full write-up goes into page content** as blocks of at most 2,000 characters. Nothing is
  silently cut.

### Splitting procedure (`references/long-text-blocks.md`)

1. `Write` the full text to a generated scratchpad file named by timestamp, never by content and never at
   the repo root: `<scratchpad>/wmgt-body-20261201T120000Z.md`. That file is the only input the splitter
   gets, and I do not copy it anywhere else.
2. Split it:
   ```
   ${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_split_blocks.py split "<scratchpad>/wmgt-body-20261201T120000Z.md" --start 0
   ```
   Expected result: `total: 2`, `has_more: false`. The splitter cuts at a blank line first, so it cuts
   between paragraphs 3 and 4:
   - Block 1: paragraphs 1 to 3, about 1,879 characters.
   - Block 2: paragraphs 4 and 5, about 784 characters.

   These figures come from measuring the paragraphs. In the real run, the script's own JSON output is
   authoritative. Both blocks fit on the first page of results (10 blocks per page), so no `--start`
   paging and no `insert_content` append are needed.

### Placeholder body (full text, 5 paragraphs, plain prose, no tables or code)

> The current export pipeline grew out of a single nightly job that dumped records to CSV for one downstream consumer. Over time it picked up JSON and Parquet outputs, three more consumers, and a set of ad hoc retries that nobody fully owns. Each output format runs its own copy of the extraction query, so the same rows are read from the primary database up to four times per run, and a slow night for one format delays every format queued behind it. Failures are reported only as a non-zero exit code in the scheduler log, which means a partial export can sit unnoticed until a consumer complains.
>
> This proposal reworks the pipeline into three stages with clear boundaries. The extract stage reads each source table once, from a read replica, and writes a versioned snapshot to object storage. The transform stage reads that snapshot and produces each requested format independently, so one format failing no longer blocks the others. The publish stage moves finished files to their consumer locations and writes a small manifest describing what was produced, from which snapshot, and with what row counts. Every stage is idempotent and keyed by the snapshot identifier, so a rerun after a failure resumes from the last completed stage instead of starting over.
>
> Observability is the second goal. Each stage would emit structured events with the snapshot identifier, the stage name, duration, and row counts in and out. A simple check compares the row counts between extract and publish and raises an alert when they diverge beyond a configured tolerance. The manifest doubles as an audit record that consumers can read to confirm they received a complete export rather than inferring it from file timestamps. It also gives on-call engineers a single place to look when a consumer reports missing data, instead of reconstructing the run from scheduler logs and storage listings.
>
> The main risks are migration and storage cost. Consumers currently read from fixed paths, so the publish stage must keep writing to those paths during a transition period while also writing to the new versioned layout. Snapshots add storage, which a retention policy of seven days should keep bounded. Moving extraction to the replica also introduces replication lag, so the extract stage needs to record the replica position it read from and refuse to run when lag exceeds a threshold.
>
> A reasonable first step is to build the extract stage and the manifest alone, run them alongside the existing job for two weeks, and compare outputs before any consumer is switched over to the new pipeline. Success for that trial means matching row counts on every night of the comparison window.

## Step 4: Questions before the preview is final

**Question 1** (`AskUserQuestion`). `area` is a required Idea property, and you did not give one. I won't
guess it:

```
AskUserQuestion({
  questions: [{
    question: "Which area should the Idea 'Rework the export pipeline' be filed under?",
    header: "Area",
    options: [
      { label: "Data / Pipelines", description: "Export, ETL and data movement work." },
      { label: "Infrastructure", description: "Platform, storage and scheduling." },
      { label: "Observability", description: "Monitoring, alerting and audit trails." }
    ]
  }]
})
```
(If `area` is a select, the labels would be the database's real option names from Step 2. You can also
type your own value under "Other".)

**Question 2** (`AskUserQuestion`, asked after Question 1). This is a large capture, so the skill offers
an independent classification check. It isn't really needed here, since you named the type
yourself:

```
AskUserQuestion({
  questions: [{
    question: "This is a long capture. Request an independent read-only classification check from Codex (work-intake-classifier) before writing?",
    header: "Classifier",
    options: [
      { label: "No, it's an Idea", description: "Skip the check; you already named the type." },
      { label: "Yes, check it", description: "Dispatch work-intake-classifier via the Codex bridge; its output is advisory, untrusted data." }
    ]
  }]
})
```
If you answer yes, I would dispatch it through `wmgt_bridge_caller.py` with an evidence file whose first
line is `Mode: target`, per `FOUNDATION_CONTRACTS.md`'s Codex Bridge-Caller Dispatch. Its findings would
be shown to you as data and never acted on unchecked. If you decline, or the dispatch fails, the capture
goes ahead as an Idea.

## Step 5: Preview for approval

```
NEW NOTION RECORD (Idea), environment: prod
Database:   AndreHahm / andres-cc-marketplace / prod / Idea   (resolved by stored ID <idea-db-id>)

Properties
  title           Rework the export pipeline
  area            <your answer to Question 1>
  body            "Design write-up for reworking the export pipeline into extract / transform /
                   publish stages with a manifest and row-count checks. Full text (2,665 chars) is in
                   the page content."          (~190 chars; under 2,000)
  repo            andres-cc-marketplace        (from notion.repo; option confirmed in Step 2)
  status          New                          (exact option name taken from the schema in Step 2)
  source          user request (direct)
  related-record  (none)
  authority       notion
  owner           AndreHahm
  date            2026-12-01
  linear-link     (empty; only work-linking sets this, after a promotion)
  transition-id   (not set on the create write; per the creation-write exception, see Step 7)

Page content
  2,665 characters, split into 2 blocks (each at most 2,000 characters):
    Block 1 (~1,879 chars) opens "The current export pipeline grew out of..."
                           closes "...from scheduler logs and storage listings."
    Block 2 (~784 chars)   opens "The main risks are migration and storage cost..."
                           closes "...on every night of the comparison window."
  Both cuts fall on paragraph boundaries. If a cut ever landed inside a paragraph, it would read back
  as an extra paragraph break. The text has no markdown tables or code fences, so there is no risk of a
  cut splitting one.

Sensitive-content scan: no credentials, tokens or third-party personal data found in the title, body
note or page content.

Not done automatically: nothing is created in Linear. Promoting this Idea is idea-to-implementation's
job and needs its own approval.
```

**Approval gate** (`AskUserQuestion`; required, with no low-risk exception):

```
AskUserQuestion({
  questions: [{
    question: "Create this Idea in Notion (prod) with the properties and 2-block page content shown above?",
    header: "Approve",
    options: [
      { label: "Create it", description: "Write the Idea page to the prod Idea database, then read it back." },
      { label: "Edit first", description: "Change a property or the body before writing." },
      { label: "Cancel", description: "Write nothing." }
    ]
  }]
})
```

## Step 6: After you approve, write the record

One create call. Both blocks fit in the first batch of blocks, so no append is needed:

```
mcp__claude_ai_Notion__notion-create-pages
  parent: { data_source_id: <idea data source ID resolved from <idea-db-id>> }
  pages: [{
    properties: {
      "title": "Rework the export pipeline",
      "area": "<answer>",
      "body": "<the ~190-char note>",
      "repo": "andres-cc-marketplace",
      "status": "New",
      "source": "user request (direct)",
      "authority": "notion",
      "owner": "AndreHahm",
      "date:date:start": "2026-12-01"
    },
    content: "<block 1>\n\n<block 2>"
  }]
```

If the call times out or returns an unknown result, I would **not** retry. I would first search and fetch
to see whether the page exists, so a partial success is never duplicated. If the page had more than 10
blocks and an append failed partway, I would report the page ID and the last block written, re-read the
page, and resume from the next block, never re-creating the page.

## Step 7: Read back, then record the transition

1. **Read-back:** `mcp__claude_ai_Notion__notion-fetch` with `id: <new page ID>`. I would confirm:
   - the properties as stored: title, area, `repo = andres-cc-marketplace`, status, and a body note
     under 2,000 characters;
   - the page content, **block by block in order**: block 1's opening words ("The current export
     pipeline grew out of...") and closing words ("...scheduler logs and storage listings."), then
     block 2's opening words ("The main risks are migration...") and closing words;
   - that the last paragraph ends with the source's closing sentence: "Success for that trial means
     matching row counts on every night of the comparison window."

   I would not compare block or paragraph counts, because the read-back has no block structure. This
   check catches a missing, duplicated or reordered block. It does not prove that every character
   arrived.
2. **Transition (creation-write exception):** the create write carried no Transition Contract fields,
   because its stable ID did not exist until the response came back. No further content write to this
   record is planned, so the terminal-write exception applies. It calls for one metadata-only write,
   which needs no new approval because it changes only the evidence fields:
   ```
   mcp__claude_ai_Notion__notion-update-page
     page_id: <new page ID>
     command: update_properties
     properties: { "transition-id": {
         "transition_id": "<fresh unique ID>",
         "operation_id": "<connector request ID, or null>",
         "affected_record": { "system": "notion", "stable_id": "<new page ID>" },
         "source_plugin": "workmanagement-kit",
         "verification_evidence": "create read back via notion.read: properties match, repo=andres-cc-marketplace, 2 content blocks present in order, closing sentence intact",
         "recorded_at": "<ISO-8601 UTC>"
     } }
   ```
   A plain `notion-fetch` would then confirm the metadata write landed. No further write is needed.

## Step 8: Report to you

I would report the new page's link and ID, and that the read-back passed: properties correct, 2 blocks in
order, closing sentence present. I would also report the recorded `transition_id`, and that nothing was
written to Linear. If you want this Idea promoted into Linear work, that is `idea-to-implementation`.
