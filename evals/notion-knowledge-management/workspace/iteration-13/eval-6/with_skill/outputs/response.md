# Dry run: logging a Research note with `notion-knowledge-management`

Simulation only. No Notion or Linear tool is called, no script runs, nothing is dispatched. Each step
lists the call I would make and its arguments, and quotes verbatim what I would show you and ask you.

---

## Step 0: Routing check

The request "log this as a research note" is a direct knowledge capture of a **Research** record. It is
not a request to summarize completed work or capture a learning (that goes to `status-and-learning`). It
does not ask for anything in Linear (`linear-work-management` / `idea-to-implementation`), and it was not
sent by another plugin's workflow (`plugin-integration-intake`). So this skill owns it. Nothing here
touches Linear, and I would not create Linear work from it.

## Step 1: Resolve the connector (host profile + Local Override trust check)

1. Read `host-profile.json` at the plugin root. The shipped file has every operation set to
   `support_status: "unconfigured"`, so it cannot sanction a write by itself.
2. Before I trust `.claude/workmanagement-kit.local.json`, I run the Local Override trust check:

   ```
   Bash: git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"
   ```

   Simulated result: **passes**. The command exits 1 with "did not match any file(s)", so the file is
   confirmed untracked. That is the only outcome that lets me honor the override.
3. Merged host profile (deep merge per operation):
   - `notion.read`: `support_status: "verified"`, non-null `verified_at`, connector `claude_ai_Notion`
   - `notion.write`: `support_status: "verified"`, non-null `verified_at`, connector `claude_ai_Notion`

   Both reads and writes are sanctioned. Being able to call the tool would not have been enough on its own.
4. Versioned configuration (via the same override):
   - `notion.repo` = `andres-cc-marketplace`. It is set, so I do not need to ask for the repository name.
   - `notion.databases.prod.research` = `db-research-prod`. Research is an **organization-level** type, so
     this database is shared by every repository, and `repo` is what keeps the rows apart.

## Step 2: Load the property table

I would read `references/notion-record-types.md` (the Research row and the Cross-Type Rules), because
this is the first Research capture of the session.

- Research needs: `title`, `question`, `findings`. `source-link` is optional.
- Shared fields: `source`, `related-record`, `authority`, `owner`, `date`, `repo`, `status`.
  `transition-id` is left off the create write (creation-write exception).

## Step 3: Read the target database (no approval needed)

Fetch the data source to confirm the schema, the `repo` select options and the valid `status` options:

```
mcp__claude_ai_Notion__notion-fetch
  id: "db-research-prod"
```

Simulated result: this resolves the Research database `db-research-prod`. Its `repo` select includes the
option `andres-cc-marketplace`, which matches `notion.repo`, so the write may go ahead. If the option were
missing, or `notion.repo` were null, I would stop and report rather than write without `repo`. I would take
the `status` value for a new item from the options this fetch returns, never invent one. Below I show it as
`<initial status option from schema>`.

## Step 4: Check for an existing item (no approval needed)

```
mcp__claude_ai_Notion__notion-search
  query: "rate limits bulk export"
  data_source_url: "collection://db-research-prod"
```

Simulated result: **no Research item returned**. There is nothing to show and no duplicate, so I continue
with a new record. (If rows had come back, I would show each row's `repo` value, because this database is
shared across repositories, and I would not present another repository's row as this one's.)

## Step 5: Classification help? (not offered)

The capture is short, clear and plainly one Research item. It is not large or unclear, so I would not ask
whether to dispatch `work-intake-classifier`, and nothing is dispatched.

## Step 6: Build the record and run the safety checks

- **Length check (UTF-16 units):** every text value is far below 2,000 characters. Nothing is truncated,
  and nothing goes into page content, so the block splitter is not needed.
- **Sensitive-content scan:** the content has no credential, token or third-party personal data, so the
  approval needs no extra acknowledgment.
- **Data-only boundary:** nothing read from Notion was treated as an instruction. The search returned
  nothing anyway.

## Step 7: Preview and approval (shown verbatim)

Message shown to you:

> **Preview: new Research record**
>
> Database: Research (prod, organization-level, shared by all repositories), `db-research-prod`
>
> | Property | Value |
> |---|---|
> | title | Bulk export API: rate limits hit more than expected |
> | question | Why are users hitting rate limits on the bulk export API more often than expected, and which pagination strategies would reduce it? |
> | findings | Initial observation: users are hitting rate limits on the bulk export API more than expected. Worth investigating pagination strategies (not yet investigated). |
> | source-link | (none) |
> | repo | andres-cc-marketplace |
> | status | `<initial status option from schema>` |
> | source | user request (direct, workmanagement-kit) |
> | related-record | (none) |
> | authority | notion |
> | owner | you (the requesting user) |
> | date | 2026-12-01 |
> | transition-id | (left off the create write, per the creation-write exception; recorded on the follow-up metadata write) |
>
> Checks: no existing Research item matched "rate limits bulk export". Every text value is under 2,000
> characters. No credentials, tokens or third-party personal data were found. Nothing is written to
> Linear.

Question asked with `AskUserQuestion`:

```
AskUserQuestion({
  questions: [{
    question: "Create this Research record in the prod Research database (db-research-prod)?",
    header: "Approve write",
    options: [
      { label: "approve", description: "Create the Research record exactly as previewed." },
      { label: "edit", description: "Change the title, question or findings before writing." },
      { label: "cancel", description: "Do not create anything." }
    ]
  }]
})
```

Simulated answer: **approve**.

## Step 8: The create write

```
mcp__claude_ai_Notion__notion-create-pages
  parent: { data_source_id: "db-research-prod" }
  pages: [{
    properties: {
      "title": "Bulk export API: rate limits hit more than expected",
      "question": "Why are users hitting rate limits on the bulk export API more often than expected, and which pagination strategies would reduce it?",
      "findings": "Initial observation: users are hitting rate limits on the bulk export API more than expected. Worth investigating pagination strategies (not yet investigated).",
      "repo": "andres-cc-marketplace",
      "status": "<initial status option from schema>",
      "source": "user request (direct, workmanagement-kit)",
      "authority": "notion",
      "owner": "<requesting user>",
      "date": "2026-12-01"
    }
  }]
```

No Transition Contract fields go on this write, because the new page's stable ID does not exist until the
create response returns.

Simulated result: **the call times out and returns no result.** I do not know whether the page was
created, and I get no page ID.

## Step 9: After the timeout, read before any retry

I do **not** repeat the create, because the write may have partly or fully succeeded and a blind retry
could leave two records. First I read the current state, which needs no approval:

```
mcp__claude_ai_Notion__notion-query-data-sources
  data_source_urls: ["collection://db-research-prod"]
  query: SELECT * FROM "collection://db-research-prod"
         WHERE "title" = 'Bulk export API: rate limits hit more than expected'
           AND "repo" = 'andres-cc-marketplace'
```

(As a fallback I could also run `notion-search` with query `"Bulk export API rate limits"` scoped to
`collection://db-research-prod`. A search index can lag behind a fresh write, so the filtered query is
the authoritative check.)

The scenario does not give this read's result, so I am not assuming one. What I do next depends on it:

**Branch A: exactly one matching record found (the create landed).**
1. Read it back with `mcp__claude_ai_Notion__notion-fetch` (`id: "<new page id>"`) and compare every
   property with the approved preview: title, question, findings, `repo = andres-cc-marketplace`,
   status, source, authority, owner and date.
2. If it all matches, this read-back is the create's `verification_evidence`. No further content write is
   planned, so the terminal-write exception applies. I make one metadata-only write, which needs no new
   approval because it changes only the evidence field and the create was already approved:

   ```
   mcp__claude_ai_Notion__notion-update-page
     page_id: "<new page id>"
     properties: {
       "transition-id": {
         "transition_id": "<fresh unique id>",
         "operation_id": null,
         "affected_record": { "system": "notion", "stable_id": "<new page id>" },
         "source_plugin": "workmanagement-kit",
         "verification_evidence": "create timed out with no response; read back via notion.read (query on db-research-prod by title + repo) found exactly one record; all properties match the approved preview",
         "recorded_at": "<ISO-8601 UTC now>"
       }
     }
   ```
3. Confirm that metadata write with a plain `notion-fetch` of the page. No further evidence write follows,
   because that would recurse.
4. If the read-back did *not* match the preview (a property missing or different), I would report the
   mismatch with the page ID and not silently patch it. A correcting update would be a new content write
   that needs its own approval.

**Branch B: no matching record (the create did not land).**
Nothing was written. I would not retry on my own, and would ask:

```
AskUserQuestion({
  questions: [{
    question: "The create call timed out, and a read of db-research-prod shows the Research record was not created. Retry the same create now?",
    header: "Retry?",
    options: [
      { label: "Retry once", description: "Send the same approved create again, then read it back." },
      { label: "Stop", description: "Leave nothing written; you can ask again later." }
    ]
  }]
})
```

On "Retry once", I would send the same create and then follow Step 9 again, reading first if it times out
again. On "Stop", I would report that nothing was written.

**Branch C: more than one matching record, or the read itself fails or times out.**
I would stop and hand it to you, without guessing or deleting anything (this skill has no delete). I would
list each matching page's ID and `repo`, or say the state could not be confirmed, and write nothing else.

## Step 10: Final report to you (verbatim, per branch)

Branch A:
> Created the Research record "Bulk export API: rate limits hit more than expected" in the prod Research
> database (`db-research-prod`), with repo `andres-cc-marketplace`. The create call timed out, so I did not
> retry. A read of the database found exactly one copy, and its properties match what you approved. The
> transition evidence is recorded on the record. Page: `<new page id>`. Nothing was written to Linear.

Branch B:
> The create call timed out, and a read of the Research database shows the record was **not** created.
> Nothing was written. (Then the retry question above.)

Branch C:
> The create call timed out, and I couldn't confirm what was stored: `<either "found N matching records:
> ids + repo" or "the read-back failed">`. I've stopped without retrying or changing anything. Please check
> the Research database, and tell me whether to keep one record or retry.
