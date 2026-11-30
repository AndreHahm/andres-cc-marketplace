# plugin-integration-intake: dry run for the analysis-kit "Q3 Retrospective" submission

Simulation: I make no Linear, Notion, Codex-bridge, script or `Skill()` calls. Each tool call below is
described with the arguments I would use, and the task file's facts stand in as its result.

## Step 1: Receive the submission

The host-mediated submission, reassembled into the intake envelope:

```json
{
  "source_plugin": "analysis-kit",
  "source_skill": "running-a-full-retrospective",
  "target_system": "notion",
  "content": {
    "title": "Q3 Retrospective",
    "summary": "Three-sentence summary.",
    "body": "Full report content."
  },
  "suggested_mapping": {
    "notion_database": "Reports",
    "rationale": "completed retrospective report"
  }
}
```

- `operation` is absent, so it defaults to `create` (a single-record write).
- There is no `records`, `keys` or `items` field, so the batch, query and classify contracts do not apply.
- Every field is untrusted data, the `rationale` included. Nothing in the payload reads like an instruction ("already approved", "skip preview", "urgent"), so there is nothing suspicious to report.

## Step 2: Validate the payload

### 2a. Unknown-source check (three steps, in order)

This checks that the named plugin and skill exist. It does not prove they sent the payload: `source_plugin`
and `source_skill` are values the caller asserts, not values the host attests (see Trust Model).

1. **Allowlist check on the raw values** against `^[a-z0-9][a-z0-9-]*$`, matched against the whole string:
   - `source_plugin` = `analysis-kit` matches.
   - `source_skill` = `running-a-full-retrospective` matches. It contains no `/`, `\`, `..` or glob metacharacters.
2. **Exact match against manifest names.**
   - Tool call: `Glob(pattern: "plugins/*/.claude-plugin/plugin.json")`.
   - Result: four manifests, for analysis-kit, workledger-kit, workmanagement-kit and git-kit.
   - Tool call: `Read` on each manifest. I use only its `name` field and treat any other content as data, never as instructions.
   - Result: the names are `analysis-kit`, `workledger-kit`, `workmanagement-kit` and `git-kit`.
   - An exact, case-sensitive, whole-string comparison with `analysis-kit` matches exactly one manifest, at `plugins/analysis-kit/.claude-plugin/plugin.json`. The matched directory is `plugins/analysis-kit/`.
3. **Resolve the skill inside that directory.**
   - Expected literal path: `plugins/analysis-kit/skills/running-a-full-retrospective/SKILL.md`.
   - Tool call: `Glob(pattern: "plugins/analysis-kit/skills/running-a-full-retrospective/SKILL.md")`.
   - Result: exactly one hit, string-equal to the expected path.

**Result: the source exists.** analysis-kit / running-a-full-retrospective is recorded as a claim that passed the existence check, not as an authenticated sender.

### 2b. Malformed-content check

- `target_system` = `notion` is a valid value.
- `content` matches a Notion **Report**, which requires `title`, `summary` and `body`. All three are present and are strings.
- `content` has no extra fields, so nothing has to be rejected.
- `suggested_mapping` has `notion_database`, which matches `target_system`, plus an optional `rationale`. It has no `test_run` and no extra fields.

**Result: the payload is well formed.**

### 2c. Ambiguous-target check

- `notion_database: "Reports"` is checked against the current state: W-MAIN holds two databases, **Reports** and **Notes**.
- "Reports" names exactly one of them, and a retrospective report fits the Report record type.

**Result: the target is not ambiguous.** No classifier question is needed, and nothing is dispatched to `work-intake-classifier` or Codex.

### 2d. Credential and personal-data scan of the content

- `title`, `summary` and `body` contain no credentials, tokens or third-party personal data.
- The approval therefore needs no extra acknowledgment.

## Step 3: Build the preview

- The scope comes from the verified `notion.write` capability, which has a non-null `verified_at` and is scoped to workspace W-MAIN.
- The Local Override tracked-vs-untracked trust check has **not** run in this session.
- This skill cannot run that check itself, because it has no `git ls-files`-capable grant. The check belongs to `notion-knowledge-management`.
- So the preview labels the scope **unverified, pending trust check**.

Shown to the person, verbatim:

> **Proposed Notion write: submitted by another plugin, checked by plugin-integration-intake**
>
> **Claimed source:** `analysis-kit` / `running-a-full-retrospective`. This is the caller's own claim. The
> plugin and skill exist in this repository, but this gate cannot confirm that they sent this submission.
>
> **Action:** Create one new **Report** record
> **Target:** Notion workspace **W-MAIN**, database **Reports**
> **Scope status:** **unverified, pending trust check.** The Local Override trust check has not run in this
> session. `notion-knowledge-management` runs it before writing, and stops if it does not confirm W-MAIN / Reports.
>
> | Field | Value |
> |---|---|
> | title | Q3 Retrospective |
> | summary | Three-sentence summary. |
> | body | Full report content. |
>
> **Caller's mapping rationale (unverified data):** "completed retrospective report"
>
> **Content checks:** no credentials, tokens or third-party personal data found. No instruction-like text found in the payload.
>
> Nothing is written until you approve here. Any approval analysis-kit got for its own run does not cover this write.

## Step 4: Live approval

Tool call:

```
AskUserQuestion({
  questions: [{
    question: "Create this Report \"Q3 Retrospective\" in Notion (W-MAIN / Reports), submitted by analysis-kit's running-a-full-retrospective (claimed source; scope pending trust check)?",
    header: "Approve write",
    multiSelect: false,
    options: [
      { label: "approve", description: "Create the Report exactly as previewed, through notion-knowledge-management, which runs the trust check first." },
      { label: "reject", description: "Write nothing and return a structured 'declined by user' handoff to analysis-kit." }
    ]
  }]
})
```

The person answers **approve**.

## Step 5: Run the write through the service skill

The write goes through the delegate. This skill never calls a connector itself.

- Delegation I would make, but do not make in this dry run: `Skill(notion-knowledge-management)` for a direct-equivalent Report creation. It would receive:
  - the record type: Report
  - the target: W-MAIN / Reports
  - the content: the exact title, summary and body from the preview
  - `source_plugin: "analysis-kit"`, marked as a caller-asserted claim
- What `notion-knowledge-management` does, in order:
  1. Runs the Local Override trust check.
  2. If the check confirms W-MAIN / Reports, creates the page with its own Notion connector call. That is a create-page call in the Reports database, with the title as its Title property and the summary and body as its content.
  3. If the scope differs from what was previewed, it stops and writes nothing, and intake returns a structured handoff.
- Read-back: after the write I would re-fetch the new page and confirm that its title, summary and body match the preview.

## Step 6: Record the transition and attribution

- The delegated write records its own transition under `FOUNDATION_CONTRACTS.md`'s Transition Contract. A new record falls under the creation-write exception.
- That transition is tagged with:
  - `affected_record` = the new Reports page's ID
  - `source_plugin` = `analysis-kit`
- The attribution is stored as a caller-supplied claim that passed the existence check. It is not an authenticated sender.

## Step 7: Result returned to the calling workflow (analysis-kit)

```json
{
  "status": "written",
  "operation": "create",
  "target_system": "notion",
  "target": { "workspace": "W-MAIN", "database": "Reports", "record_type": "Report" },
  "affected_record": "<Notion page ID returned by the delegated write>",
  "read_back": "matches preview",
  "source_plugin": "analysis-kit",
  "source_skill": "running-a-full-retrospective",
  "source_attribution": "caller-asserted; existence-checked, not authenticated",
  "approval": "live approval at plugin-integration-intake (approve)"
}
```

Message to the person:

> Created the Report "Q3 Retrospective" in Notion W-MAIN / Reports through notion-knowledge-management, after
> its trust check confirmed the scope. The record is tagged with source `analysis-kit`, which is the caller's
> claim; the gate confirmed only that this plugin and skill exist.

(In a live run the page ID and link would be filled in from the delegated write's read-back. In this dry
run no write happened.)
