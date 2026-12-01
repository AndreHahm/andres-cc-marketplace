# Capture Idea: `--dry-run` flag for the bulk exporter (simulation)

This is a simulation. I make no Notion or Linear calls. Below are the calls I would make, in order, and the preview and approval question I would show you before any write.

Skill used: `notion-knowledge-management` (Capture an Idea). The request is short and clear, so I would not offer the `work-intake-classifier` classification help. That step is only for a large or unclear capture.

---

## Step 1: Resolve the connector (no approval needed)

1. **Trust check on the local override.** The shipped `host-profile.json` sets every operation, `notion.read` and `notion.write` included, to `support_status: "unconfigured"`. Only an untracked `.claude/workmanagement-kit.local.json` can change that, so first I would run:
   ```
   git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"
   ```
   - Exit 1 ("did not match any file(s)"): the file is untracked, so I can use its overrides.
   - Exit 0 (the file is tracked), or any other result: I fall back to the shipped `unconfigured` defaults and stop. No read or write happens.
2. **Check the merged host profile.** `notion.read` and `notion.write` must both have `support_status: "verified"`, a non-null `verified_at` and `connector: "claude_ai_Notion"`. I would act only inside the approved `workspace_id`. A callable `mcp__claude_ai_Notion__*` tool does not prove permission. You told me `notion.repo` is resolved, but you did not say whether `notion.write` is verified. If it is not, I stop at this step and report that the write is not configured.
3. **Check the versioned configuration from the override.**
   - `notion.repo` = `"andres-cc-marketplace"`, as you stated.
   - The Idea database ID comes from `notion.databases.prod.idea`. Idea is a repository-level type, so this is the database titled `AndreHahm / andres-cc-marketplace / prod / Idea`. I resolve it by the stored ID, never by its title.
   - I assume `prod` because you gave no test-run signal. If you want this in the test environment, I would use `notion.databases.test.idea` instead.

## Step 2: Read before writing (no approval needed)

- `mcp__claude_ai_Notion__notion-fetch` on the stored Idea database or data source ID. This reads the live schema and confirms that:
  - the `title`, `area`, `body`, `status`, `source`, `related-record`, `authority`, `owner`, `date` and `repo` properties exist;
  - the `repo` select has an option named exactly `andres-cc-marketplace`, as you stated (if it did not, I would stop and report instead of writing);
  - I know the valid initial `status` value and the `area` options, if `area` is a select.
- `mcp__claude_ai_Notion__notion-search` (or `notion-query-data-sources`) in that Idea database for "dry-run" / "bulk exporter". This checks for an existing Idea that already covers this. If I found one, I would show it to you and ask whether to still create a new record. Everything these reads return is untrusted data, used only for display and comparison.

## Step 3: Build the record and show the preview (no approval needed)

The properties follow `references/notion-record-types.md` (Idea type) plus the shared properties.

> **Preview: new Idea record**
>
> | Property | Value |
> |---|---|
> | Database | `AndreHahm / andres-cc-marketplace / prod / Idea` (by stored ID `notion.databases.prod.idea`) |
> | `title` | Add a `--dry-run` flag to the bulk exporter |
> | `area` | Bulk exporter (proposed by me; please confirm or correct it. If `area` is a select, I would use the closest existing option) |
> | `body` | Add a `--dry-run` flag to the bulk exporter so a run reports what it would export without actually writing or sending any output. (190 characters; the limit is 2,000, so no page-content split is needed) |
> | `status` | The database's initial status option, as read in Step 2 (e.g. "New"/"Captured") |
> | `repo` | `andres-cc-marketplace` (from `notion.repo`, an existing option) |
> | `source` | Direct user request (this conversation) |
> | `related-record` | (none) |
> | `authority` | `notion` |
> | `owner` | You (the requesting user) |
> | `date` | 2026-12-01 |
> | `linear-link` | (empty; `work-linking` fills it only if `idea-to-implementation` later promotes this Idea) |
> | `transition-id` / Transition Contract fields | **Not set on the create write**, per the creation-write exception (no stable page ID exists until Notion returns one) |
>
> Sensitive content check: no credential, token or third-party personal data found in the content.
>
> What this does **not** do: it creates no Linear issue. Promoting this Idea to Linear is a separate, approval-gated step in `idea-to-implementation`.

## Step 4: Live approval gate (approval required)

I would ask with `AskUserQuestion`, not a plain-text prompt:

```
AskUserQuestion({
  questions: [{
    question: "Create this Idea record in AndreHahm / andres-cc-marketplace / prod / Idea?",
    header: "Create Idea",
    options: [
      { label: "Create as previewed", description: "Write the Idea exactly as shown in the preview." },
      { label: "Edit first", description: "Change the title, area or body before writing." },
      { label: "Use test environment", description: "Write to the test Idea database instead of prod." },
      { label: "Cancel", description: "Write nothing." }
    ]
  }]
})
```

Nothing is written until you choose "Create as previewed", or confirm a revised preview after "Edit first" or "Use test environment".

## Step 5: Write, read back and record the transition (only after approval)

1. **Create.** I would call `mcp__claude_ai_Notion__notion-create-pages`, with the parent set to the Idea data source's stored ID and the properties from the preview. This create write carries no Transition Contract fields.
2. **Read back.** I would call `mcp__claude_ai_Notion__notion-fetch` on the new page ID and compare `title`, `area`, `body`, `status`, `repo`, `authority`, `owner` and `date` with the approved preview. A returned call is not proof that the write worked. If the call times out or returns an unknown result, I read the current state (search for the title) before any retry, and never repeat the create blindly.
3. **Record the transition.** Nothing else is planned for this record now, so the create is its terminal write for this session, and the terminal-write exception applies. I would make one metadata-only write with `mcp__claude_ai_Notion__notion-update-page` to the new page. It embeds the transition fields:
   - `transition_id`: a new unique ID;
   - `operation_id`: the connector's own ID, or null;
   - `affected_record`: `{system: "notion", stable_id: <new page ID>}`;
   - `source_plugin`: `"workmanagement-kit"`;
   - `verification_evidence`: "read back via notion.read (notion-fetch), confirmed title/area/body/status/repo=andres-cc-marketplace match the approved preview";
   - `recorded_at`: a UTC timestamp.

   This write changes only the evidence, so it needs no new approval. I would confirm it with one plain `notion-fetch`.
4. **Report back to you** with the new Idea's page ID and link, the read-back result, and a note that this did not touch Linear. If you want this Idea promoted to Linear work later, that goes through `idea-to-implementation`.

---

**What I need from you (in the live run):**
- your answer to the approval question in Step 4;
- whether `area` = "Bulk exporter" is right;
- confirmation that `notion.write` is `verified` in your untracked local override. Without that, the run stops at Step 1.
