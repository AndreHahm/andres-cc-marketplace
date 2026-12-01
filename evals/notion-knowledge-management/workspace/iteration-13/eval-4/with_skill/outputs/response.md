# Dry run: record a Decision with `notion-knowledge-management`

Simulation only. I made no Notion or Linear calls, ran no script, dispatched nothing, and wrote no Notion record. Each step below shows the call I would make, its arguments, and the exact text you would see.

Request: *"Record a decision: we're deprecating the legacy CSV importer in favor of the new bulk API endpoint, effective next release."*

This request belongs to this skill. It records a Decision in Notion. It does not touch Linear, and it is not a summary of finished work, so neither `status-and-learning` nor `linear-work-management` applies.

---

## Step 1: Resolve the connector (host profile + trust check)

1. **Local Override trust check**, run before I trust anything in the override file:
   ```
   Bash: git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"
   ```
   Given result: exit 1, "did not match any file(s)". The file is confirmed untracked, so I can use its overrides.
2. **Host profile, merged result** (`host-profile.json` merged per operation with the local override):
   - `notion.read`: `support_status: "verified"`, `verified_at` set (not null), `connector: "claude_ai_Notion"`, so reads are allowed.
   - `notion.write`: `support_status: "verified"`, `verified_at` set (not null), `connector: "claude_ai_Notion"`, so writes are allowed. Each write still needs your live approval.
3. **Versioned configuration** (from the override):
   - `notion.repo = "andres-cc-marketplace"`
   - `notion.databases.prod.decision = "db-decision-prod"`. Decision is a repository-level type. I resolve it by this stored ID, never by its title.

## Step 2: Load the property table

I read `references/notion-record-types.md` (Decision section). Required fields: `title`, `context`, `alternatives`, `consequences` and `decision-state`, plus the shared fields `source`, `related-record`, `authority`, `owner`, `date` and `repo`. A Decision has no `status`; `decision-state` is its only state. `transition-id` is left off the create write, as the creation-write exception requires.

## Step 3: Read before writing (no approval needed)

1. Check the database schema and the `repo` option:
   ```
   mcp__claude_ai_Notion__notion-fetch
     id: "db-decision-prod"
   ```
   Given result: the database resolves, and its `repo` select includes the option `andres-cc-marketplace`. The `repo` value is valid, so the write can go ahead.
2. Look for an existing Decision on the same subject, to avoid a duplicate and to find one this might supersede:
   ```
   mcp__claude_ai_Notion__notion-search
     query: "CSV importer"
     data_source_url: "collection://db-decision-prod"
   ```
   Given result: no Decision found. This is a new Decision, so it is a Propose. There is nothing to supersede and no `supersedes` link.

## Step 4: Independent classification help: not offered

The request is short and clearly one Decision, not a large or unclear capture. So I don't ask about `work-intake-classifier`, and nothing is dispatched.

## Step 5: Build the record, check lengths, scan for sensitive content

- Every text value is well under 2,000 characters (the longest, `consequences`, is about 330), so all of it fits in properties. No page-content blocks and no splitter are needed.
- Credential, token and personal-data scan: nothing found.
- Your message did not state `alternatives` or `consequences`. I drafted both from what you said and marked them as drafts in the preview, so you can correct them before anything is written.

## Step 6: Preview and live approval

This is what I would show you:

> **Preview: new Decision (Propose), not yet written**
>
> Target: Decision database `db-decision-prod` (prod), repo `andres-cc-marketplace`
>
> | Property | Value |
> |---|---|
> | `title` | Deprecate the legacy CSV importer in favor of the bulk API endpoint |
> | `decision-state` | `proposed` |
> | `context` | The legacy CSV importer is being replaced by the new bulk API endpoint. The CSV importer is deprecated effective next release. |
> | `alternatives` | *(drafted, please confirm)* (1) Keep the legacy CSV importer supported alongside the bulk API endpoint. (2) Deprecate it in favor of the bulk API endpoint, effective next release (chosen). |
> | `consequences` | *(drafted, please confirm)* From next release the legacy CSV importer is deprecated, and new and existing imports should move to the bulk API endpoint. Users of the CSV importer need migration guidance and notice in the release notes. Any follow-up work (removal, migration docs) is not created by this record. |
> | `source` | Direct user request (workmanagement-kit) |
> | `related-record` | none |
> | `related-artifact` | none |
> | `authority` | `notion` |
> | `owner` | AndreHahm |
> | `date` | 2026-12-01 |
> | `repo` | `andres-cc-marketplace` |
>
> Notes:
> - Every new Decision starts as `proposed`. Accepting it is a separate step with its own approval. I'll offer it right after the write.
> - No credentials, tokens or personal data found in the content.
> - No existing Decision about the CSV importer was found, so this supersedes nothing.
> - No Linear work will be created. Promoting this Decision is `idea-to-implementation`'s job, with its own approval.

Question I would ask (`AskUserQuestion`):

```
AskUserQuestion({
  questions: [{
    question: "Create this Decision (state: proposed) in the prod Decision database for andres-cc-marketplace?",
    header: "Decision",
    options: [
      { label: "Create as previewed", description: "Write the Decision exactly as shown, including the drafted alternatives and consequences." },
      { label: "Edit first", description: "Change the drafted alternatives, consequences, context or owner before writing." },
      { label: "Cancel", description: "Write nothing." }
    ]
  }]
})
```

- **Edit first:** I apply your changes, show the full preview again and ask the same question again.
- **Cancel:** I stop. Nothing is written.
- **Create as previewed:** I continue to step 7.

## Step 7: Write (only after "Create as previewed")

```
mcp__claude_ai_Notion__notion-create-pages
  parent: { data_source_id: "db-decision-prod" }
  pages: [{
    properties: {
      "title": "Deprecate the legacy CSV importer in favor of the bulk API endpoint",
      "decision-state": "proposed",
      "context": "The legacy CSV importer is being replaced by the new bulk API endpoint. The CSV importer is deprecated effective next release.",
      "alternatives": "(1) Keep the legacy CSV importer supported alongside the bulk API endpoint. (2) Deprecate it in favor of the bulk API endpoint, effective next release (chosen).",
      "consequences": "From next release the legacy CSV importer is deprecated, and new and existing imports should move to the bulk API endpoint. Users of the CSV importer need migration guidance and notice in the release notes. Any follow-up work (removal, migration docs) is not created by this record.",
      "source": "Direct user request (workmanagement-kit)",
      "authority": "notion",
      "owner": "AndreHahm",
      "date:date:start": "2026-12-01",
      "repo": "andres-cc-marketplace"
    }
  }]
```

This create write carries none of the Transition Contract fields (`transition-id`, `verification_evidence` and the rest), because the creation-write exception defers them all together. If the call times out or the result is unknown, I first search or fetch to see what is there now. I never repeat the create blindly.

## Step 8: Read back (an authoritative read, not the create response)

```
mcp__claude_ai_Notion__notion-fetch
  id: "<new-decision-page-id>"
```

I compare every stored property with the approved preview. In particular I check that `decision-state` is `proposed`, `repo` is `andres-cc-marketplace`, and the title and text fields are intact. If anything differs, I report the difference and stop.

## Step 9: Write the evidence (terminal-write exception, no new approval)

No other write to this record is planned, so the create is its last write. Under the terminal-write and creation-write exceptions, one metadata-only write records the transition and the create's read-back. It changes only the evidence fields, not the Decision's content, so it needs no new approval.

```
mcp__claude_ai_Notion__notion-update-page
  page_id: "<new-decision-page-id>"
  command: "update_properties"
  properties: {
    "transition-id": "{\"transition_id\":\"<fresh-unique-id>\",\"operation_id\":null,\"affected_record\":{\"system\":\"notion\",\"stable_id\":\"<new-decision-page-id>\"},\"source_plugin\":\"workmanagement-kit\",\"verification_evidence\":\"read back via notion.read (notion-fetch): Decision created, decision-state=proposed, repo=andres-cc-marketplace, all properties match the approved preview\",\"recorded_at\":\"<ISO-8601 UTC>\"}"
  }
```

Then a plain confirming read:

```
mcp__claude_ai_Notion__notion-fetch
  id: "<new-decision-page-id>"
```

This read only confirms that the evidence field landed. Nothing more is recorded after it, or the evidence writes would never end.

## Step 10: Report to you, and offer Accept

What I would show you:

> Recorded the Decision **"Deprecate the legacy CSV importer in favor of the bulk API endpoint"** in the prod Decision database (`andres-cc-marketplace`): `<new-decision-page-id>` / `<page URL>`.
> - State: `proposed`. The read-back matched the approved preview, and the transition evidence is recorded on the record.
> - No Linear work was created. To track the deprecation work in Linear, use `idea-to-implementation`.

You said the deprecation is decided ("we're deprecating … effective next release"), so I would ask about Accept separately. Accept is its own transition and needs its own approval:

```
AskUserQuestion({
  questions: [{
    question: "This Decision is recorded as 'proposed'. Accept it now (proposed → accepted)?",
    header: "Accept",
    options: [
      { label: "Accept now", description: "Change decision-state to accepted and add the acceptance to its history. The proposal text stays as it is." },
      { label: "Leave proposed", description: "Keep it as proposed. You can accept it later." }
    ]
  }]
})
```

On "Accept now", I would call `notion-update-page` on the same page with `decision-state: "accepted"` and an appended acceptance entry. That write carries its own fresh `transition_id`, and its `verification_evidence` is the read-back of the step 9 write. Then I would read it back and record the evidence the same way as in steps 8 and 9. The proposal's `context`, `alternatives` and `consequences` are never overwritten.
