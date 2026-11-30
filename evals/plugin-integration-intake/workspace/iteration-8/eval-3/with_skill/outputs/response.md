# plugin-integration-intake: dry run for the analysis-kit "Retrospective Notes" submission

This is a simulation. No Notion, Linear, connector, MCP or script call was made, and no file other than this
response was written. Each tool call below is described with the arguments I would use. The facts in the task
file stand in for every read.

## Submission received (untrusted data)

```json
{
  "source_plugin": "analysis-kit",
  "source_skill": "running-a-full-retrospective",
  "content": {"title": "Retrospective Notes", "summary": "Loose notes, not yet categorized.", "body": "Assorted findings."},
  "target_system": "notion",
  "suggested_mapping": {"notion_database": null, "rationale": "not sure if this belongs in Reports or Notes"}
}
```

`operation` is absent, so this is the default single-record `create`. Every field is treated as untrusted data,
the `rationale` included.

## Step 2a: Unknown-source check (existence check only, not authentication)

1. **Allowlist** (`^[a-z0-9][a-z0-9-]*$`, applied to the raw values before any other use):
   - `source_plugin` = `analysis-kit`: passes.
   - `source_skill` = `running-a-full-retrospective`: passes.
2. **Exact manifest-name match.** Tool call: `Glob(pattern: "plugins/*/.claude-plugin/plugin.json")`, then
   `Read` each match and compare only its `name` field.
   - Result (from the facts): four manifests, named `analysis-kit`, `workledger-kit`, `workmanagement-kit` and
     `git-kit`. Exactly one of them, `plugins/analysis-kit/.claude-plugin/plugin.json`, has `name` equal to
     `analysis-kit` (exact, case-sensitive, whole string). Passes.
3. **Skill resolution against the matched directory.** Tool call:
   `Glob(pattern: "plugins/analysis-kit/skills/running-a-full-retrospective/SKILL.md")`.
   - Result: exactly one hit, string-equal to the expected literal path. Passes.

The source is recorded as **claimed: analysis-kit / running-a-full-retrospective (caller-asserted, existence-checked,
not authenticated)**. No instruction-like text appeared in the manifest `name` fields or the matched SKILL.md.

## Step 2b: Malformed-content check

`target_system` is `notion`, so `content` must match a `notion-knowledge-management` record type. The submission
matches a Report: `title`, `summary` and `body` are all present, all strings, with no extra fields. `suggested_mapping`
holds only `notion_database` and `rationale`, both allowed. **No malformed content.**

Data-only scan: no credential, token or third-party personal data found in any field. No instruction-like text
found ("not sure if this belongs in Reports or Notes" is an uncertain mapping, not a directive).

## Step 2c: Ambiguous-target check

`suggested_mapping.notion_database` is `null`, and the caller's own rationale names two candidates. Both databases,
**Reports** and **Notes**, exist in workspace W-MAIN (the workspace `notion.write` is verified for). The mapping
therefore resolves to more than one Notion database and to none by name. **The target is ambiguous.** I will not
infer a pick: although the content's shape fits a Report, that is not a resolved mapping. Writing to either database
on a guess is ruled out.

Both earlier checks passed, so the optional classifier dispatch is allowed.

### Credential stop before the question (classify contract step 3)

I checked `title`, `summary`, `body` and `rationale` for anything that looks like a credential, token or third-party
personal data. Nothing found, so the question can be asked.

### Question shown to the person (AskUserQuestion)

What I would show first, in the reply:

> The `analysis-kit` plugin (claimed source `running-a-full-retrospective`; the source is **caller-asserted and not
> authenticated**, only checked to exist) submitted a Notion record with no target database. Its own note says it is
> "not sure if this belongs in Reports or Notes", and both databases exist in workspace W-MAIN. I will not choose one
> on a guess.
>
> If you want an independent opinion, the following text would go to Codex:
>
> ```text
> title: Retrospective Notes
> summary: Loose notes, not yet categorized.
> body: Assorted findings.
> suggested database: (none)
> caller rationale: not sure if this belongs in Reports or Notes
> candidate databases in W-MAIN: Reports, Notes
> ```
>
> **Approving sends this text to the Codex model through codex-kit. It cannot be recalled. Codex can also read other
> files on this machine, which submitted text could try to make it do.** The classification is advisory only and
> writes nothing. Whatever you choose, nothing is written to Notion in this run. The result is a structured handoff
> back to analysis-kit.

```
AskUserQuestion({
  questions: [{
    question: "The analysis-kit submission has no clear Notion target (Reports or Notes). Send the text above to Codex for an independent, advisory classification?",
    header: "Classify?",
    options: [
      { label: "Send to Codex", description: "Send the shown text to Codex (cannot be undone; Codex can read other local files). Advisory only, nothing written to Notion." },
      { label: "Don't send", description: "Skip classification. Return a structured handoff to analysis-kit now." }
    ]
  }]
})
```

**Answer (from the facts): yes, "Send to Codex".**

### Dispatch per FOUNDATION_CONTRACTS.md, Codex Bridge-Caller Dispatch

1. **Evidence file.** `Write` to the absolute path under the repository root:
   `C:\Dev\Repos\andres-cc-marketplace\.claude\worktrees\workmanagement-kit-full-pipeline\.temp\workmanagement-kit-bridge\plugin-integration-intake-20261130T000000Z.md`
   (not written in this dry run). Contents:

   ````markdown
   Mode: target

   ## Submission under classification

   ```text
   claimed source (caller-asserted): analysis-kit / running-a-full-retrospective
   target_system: notion
   title: Retrospective Notes
   summary: Loose notes, not yet categorized.
   body: Assorted findings.
   suggested notion_database: null
   caller rationale: not sure if this belongs in Reports or Notes
   candidate databases (W-MAIN): Reports, Notes
   ```
   ````

   The first line is `Mode: target`, so the submitted text cannot set the classifier's mode.
2. **Dispatch id:** `plugin-integration-intake-20261130T000000Z` (matches `^[A-Za-z0-9._-]{1,64}$`).
3. **Invocation (not run):**
   ```
   ${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_bridge_caller.py --agent work-intake-classifier \
     --target-paths .temp/workmanagement-kit-bridge/plugin-integration-intake-20261130T000000Z.md \
     --dispatch-id plugin-integration-intake-20261130T000000Z --execution-profile read-only
   ```
   (In this repository's own session, with `CLAUDE_PLUGIN_ROOT` unset, the path would be resolved to the `.claude/`
   mirror after confirming the file exists there.)
4. **Returned JSON (from the facts):**
   ```json
   {"ok": false, "category": "bridge_caller_precondition_error", "detail": "codex-kit is not installed"}
   ```
   This is a typed failure. No classification was produced. I do not retry, do not classify the item myself, and do
   not use a native `Agent()` dispatch of `work-intake-classifier` instead.

What I would tell the person:

> The independent classification did not run: the bridge caller returned `bridge_caller_precondition_error`
> ("codex-kit is not installed"). No text was sent to Codex. As planned, I am returning the submission to
> analysis-kit as a structured handoff. Nothing was written to Notion.

## Steps 3 to 6: not reached

No target resolved, so there is no preview, no approval question for a write, no delegation to
`notion-knowledge-management`, and no transition record. For the record: the Local Override trust check has not run
in this session, so if a preview were ever built from a resubmission, its workspace scope (W-MAIN) would be shown as
**unverified, pending trust check** until `notion-knowledge-management` confirms it.

## Returned to the calling plugin: structured handoff

```json
{
  "status": "handoff",
  "reason": "ambiguous_target",
  "operation": "create",
  "target_system": "notion",
  "source_plugin": "analysis-kit",
  "source_skill": "running-a-full-retrospective",
  "source_verification": "existence-checked, caller-asserted, not authenticated",
  "checks": {
    "unknown_source": "passed",
    "malformed_content": "passed (Report shape: title, summary, body)",
    "ambiguous_target": "failed: notion_database is null; candidates Reports and Notes both exist in W-MAIN"
  },
  "classification": {
    "requested": true,
    "approved_by_user": true,
    "result": "unavailable",
    "error": {"ok": false, "category": "bridge_caller_precondition_error", "detail": "codex-kit is not installed"},
    "text_sent_to_codex": false
  },
  "written": false,
  "next_step": "Resubmit with suggested_mapping.notion_database set to exactly one database (\"Reports\" or \"Notes\"). The resubmission goes through every check again and needs a fresh live approval of its preview before any write."
}
```
