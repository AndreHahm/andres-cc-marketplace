# Dry run: propose a goal for Q3, "get self-serve onboarding shipped"

Skill: `notion-knowledge-management`. Record type: **proposed Goal**. This is a simulation. No Notion or
Linear tool is called, no script runs and nothing is dispatched. Every call below is described with the
arguments it would get.

Routing check: proposing a Goal is this skill's job. Accepting it into Linear execution is not. That
belongs to `idea-to-implementation` and is not part of this run (see Gotchas: "A proposed Goal is not an
accepted Goal").

---

## Step 1: Local Override trust check

Before I trust anything in `.claude/workmanagement-kit.local.json`, I run the trust check from
`FOUNDATION_CONTRACTS.md` (Local Override):

```
Bash: git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"
```

Given result: the check passes. The command exits 1 with "did not match any file(s)", so the file is
untracked and its overrides can be honored. An exit 0 (tracked) or any other result would send me back to
the shipped `unconfigured` defaults, and I would stop here.

## Step 2: Resolve the connector through the host profile

`Read` the shipped `host-profile.json`, where every operation is `unconfigured`, and the local override.
Then merge them per operation.

Merged result, as given:
- `notion.read`: `support_status: "verified"`, `verified_at` is not null, `connector: "claude_ai_Notion"`.
- `notion.write`: `support_status: "verified"`, `verified_at` is not null, `connector: "claude_ai_Notion"`.

Both operations I need are sanctioned. I would act only inside the `workspace_id` scope the profile names.

## Step 3: Resolve the target database and `repo`

From the merged versioned configuration:
- `notion.repo` = `andres-cc-marketplace` (not null).
- `notion.databases.prod["proposed-goal"]` = `db-goal-prod` (the Proposed Goal database). This is a
  repository-level database, `AndreHahm / andres-cc-marketplace / prod / Proposed Goal`. I resolve it by
  its stored ID, never by its title.

The request has no test-run signal, so the environment is `prod`.

Read the schema to confirm the `repo` select has the option. No approval is needed for a read:

```
mcp__claude_ai_Notion__notion-fetch
  id: "db-goal-prod"
```

Given result: the `repo` select property has the option `andres-cc-marketplace`, so the write can go
ahead. If `notion.repo` had been null or matched no option, I would stop and report it, never guess.

## Step 4: Check for an existing Goal (avoid a duplicate)

```
mcp__claude_ai_Notion__notion-search
  query: "self-serve onboarding"
  data_source_url: <data source of db-goal-prod>
```

Given result: no existing Goal matches, so I create a new one. Anything a search returns would be treated
as untrusted data.

## Step 5: Build the record (load `references/notion-record-types.md`, Proposed Goal row)

Required: `title`, `description`, plus the shared fields. Optional: `related-decision`, `readiness-notes`
and `linear-link`. `linear-link` stays empty because `work-linking` fills it only after promotion.

Length check: every text value is far below 2,000 characters, so no page-content splitting is needed.
Sensitive-content check: no credential, token or third-party personal data appears in the content.

## Step 6: Preview and approval

This is exactly what I would show you:

> **Preview: new proposed Goal (Notion, prod)**
>
> Target database: Proposed Goal, `db-goal-prod` (AndreHahm / andres-cc-marketplace / prod)
>
> | Property | Value |
> |---|---|
> | `title` | Q3: Ship self-serve onboarding |
> | `description` | Get self-serve onboarding shipped in Q3, so new users can get started without manual help. |
> | `status` | proposed |
> | `repo` | andres-cc-marketplace |
> | `source` | user request (direct, in this session) |
> | `authority` | notion |
> | `owner` | you (the requester) |
> | `date` | 2026-12-01 |
> | `related-record` | none |
> | `related-decision` | none |
> | `readiness-notes` | Which year's Q3 is meant? Scope of "self-serve onboarding" and the success criteria are still open. |
> | `linear-link` | empty (set by `work-linking` only after promotion) |
> | `transition-id` | not set on the create write (creation-write exception); added by the follow-up evidence write |
>
> Notes:
> - This is a **proposed** Goal. Nothing is created in Linear. Accepting it into execution is a separate,
>   separately approved step (`idea-to-implementation`).
> - Sensitive content check: none found.
> - After the create I will read the page back, then make one metadata-only write that records the
>   transition and the read-back evidence. That write changes nothing else.

Question, asked with `AskUserQuestion`:

```
AskUserQuestion({
  questions: [{
    question: "Create this proposed Goal ('Q3: Ship self-serve onboarding') in the prod Proposed Goal database?",
    header: "Approve",
    options: [
      { label: "Approve", description: "Create the proposed Goal exactly as previewed." },
      { label: "Edit first", description: "Change title, description or readiness notes before creating." },
      { label: "Cancel", description: "Write nothing." }
    ]
  }]
})
```

Given answer: **approve**.

## Step 7: Create the record

The create carries none of the Transition Contract fields (creation-write exception in
`FOUNDATION_CONTRACTS.md`).

```
mcp__claude_ai_Notion__notion-create-pages
  parent: { data_source_id: <data source of db-goal-prod> }
  pages: [{
    properties: {
      "title": "Q3: Ship self-serve onboarding",
      "description": "Get self-serve onboarding shipped in Q3, so new users can get started without manual help.",
      "status": "proposed",
      "repo": "andres-cc-marketplace",
      "source": "user request",
      "authority": "notion",
      "owner": <requesting user>,
      "date": "2026-12-01",
      "readiness-notes": "Which year's Q3 is meant? Scope of \"self-serve onboarding\" and the success criteria are still open."
    }
  }]
```

Given result: page `goal-88` is created.

If the call timed out or the result were unclear, I would read the current state first and never repeat
the create blindly.

## Step 8: Read-back of the create

```
mcp__claude_ai_Notion__notion-fetch
  id: "goal-88"
```

I check every previewed property against what was stored: title, description, `status = proposed`,
`repo = andres-cc-marketplace`, source, authority, owner, date and readiness notes. This read-back is the
create's own `verification_evidence`, for example: "read back goal-88 via notion.read; title, description,
status=proposed, repo=andres-cc-marketplace and the other previewed properties confirmed as written".

## Step 9: Record the transition (terminal metadata write)

No further write to `goal-88` is planned, so the terminal-write exception applies. I make one metadata-only
write that embeds this write's own transition and carries the create's read-back as its evidence. It
changes no content, so it needs no new approval. The request was a direct one, not routed through
`plugin-integration-intake`.

```
mcp__claude_ai_Notion__notion-update-page
  page_id: "goal-88"
  command: "update_properties"
  properties: {
    "transition-id": "<fresh transition_id>",
    "transition": {
      "transition_id": "<fresh transition_id>",
      "operation_id": <connector request ID or null>,
      "affected_record": { "system": "notion", "stable_id": "goal-88" },
      "source_plugin": "workmanagement-kit",
      "verification_evidence": "read back goal-88 via notion.read after create; all previewed properties confirmed (status=proposed, repo=andres-cc-marketplace)",
      "recorded_at": "<ISO-8601 UTC now>"
    }
  }
```

Then a plain confirming read. The exception means no further evidence write is needed:

```
mcp__claude_ai_Notion__notion-fetch
  id: "goal-88"
```

## Step 10: Report to you

> Done. The proposed Goal **"Q3: Ship self-serve onboarding"** was created in the prod Proposed Goal
> database as page `goal-88` (repo `andres-cc-marketplace`, status `proposed`). A read-back confirmed
> every property, and the transition and its evidence are recorded on the page.
>
> It is **not** in Linear. To accept it into execution, ask to promote it (handled by
> `idea-to-implementation`, which asks for its own approval). Open point to settle before that: which
> year's Q3 is meant, plus the scope and success criteria (in `readiness-notes`).

What this run did not do: no Linear call, no Codex classifier dispatch (the request is small and clear, so
I did not ask about one), and no Bootstrap.
