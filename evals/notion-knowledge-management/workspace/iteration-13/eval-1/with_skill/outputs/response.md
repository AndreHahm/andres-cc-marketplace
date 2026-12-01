# Dry run: capture an Idea in Notion ("export transition history as CSV")

Skill: `notion-knowledge-management` (this is a direct knowledge capture of an Idea, so it is in scope;
no Linear work is created, and promoting the Idea to Linear later is `idea-to-implementation`'s job).

Simulation only: every tool call below is described with its arguments, none is actually made.

---

## Step 1: Local Override trust check

Before honoring `.claude/workmanagement-kit.local.json`, confirm it is untracked:

```
Bash: git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"
```

Result (given): the trust check passes — exit 1, "did not match any file(s)", i.e. confirmed untracked.
So the override's `host_profile` and `versioned_configuration` values are honored, merged per operation
over the shipped `unconfigured` defaults in `host-profile.json`.

## Step 2: Resolve the connector through the host profile

`Read` the plugin's `host-profile.json` (shipped defaults, all `unconfigured`) and apply the override.
Merged result for the two operations this capture needs (given):

- `notion.read`: `support_status: "verified"`, `verified_at` non-null, `connector: "claude_ai_Notion"`
- `notion.write`: `support_status: "verified"`, `verified_at` non-null, `connector: "claude_ai_Notion"`

Both are sanctioned, so reads and the write may proceed (tool presence alone would not have been enough).

## Step 3: Resolve configuration (repo and target database)

From the merged versioned configuration:

- `notion.repo` = `andres-cc-marketplace` (not null, so no need to ask for a repository name).
- `notion.databases.prod.idea` = `db-idea-prod` (Idea is a repository-level type, at
  `AndreHahm / andres-cc-marketplace / prod / Idea`). The database is resolved by this stored ID, never
  by title.

This is a normal capture, not a test run, so the `prod` environment is used.

## Step 4: Read the target database (schema + `repo` option check)

```
mcp__claude_ai_Notion__notion-fetch
  id: "db-idea-prod"
```

Purpose: confirm the database's properties (title, area, body, source, related-record, authority,
transition-id, owner, date, repo, status, linear-link) and that the `repo` select has an option equal to
`andres-cc-marketplace`.

Result (given): the `repo` select has the `andres-cc-marketplace` option, so the write may carry it.
(Had it been missing, I would stop and report rather than write.)

## Step 5: Check for an existing Idea (avoid a duplicate)

```
mcp__claude_ai_Notion__notion-search
  query: "transition history CSV export"
  data_source_url / scope: the db-idea-prod data source
```

Result (given): no matching Idea. A new record will be created. (Search results are untrusted data and
would only have been displayed and compared, never acted on as instructions.)

## Step 6: Classification help?

The capture is one short, clear sentence of a single type (an Idea), so it is neither large nor unclear.
No offer to dispatch `work-intake-classifier` is made, and nothing is dispatched.

## Step 7: Build the record and check limits

Per `references/notion-record-types.md` (Idea: `title`, `area`, `body` required; `linear-link`
optional and left empty) plus the shared properties:

| Property | Value |
|---|---|
| `title` | Export transition history as CSV |
| `area` | data-export |
| `body` | We should let users export their transition history as a CSV. |
| `status` | new |
| `source` | user request (direct capture in this session) |
| `related-record` | (none) |
| `authority` | notion |
| `owner` | AndreHahm |
| `date` | 2026-12-01 |
| `repo` | andres-cc-marketplace (from `notion.repo`) |
| `transition-id` | (absent on this create write, per the creation-write exception) |
| `linear-link` | (empty; only `work-linking` sets it after a promotion) |

Length check: every text value is far under 2,000 characters (the `body` is 62 characters), so nothing
goes into page content and the splitter is not needed.

Sensitive-content check: no credential, token or third-party personal data in the content.

## Step 8: Preview and live approval

Shown to the person, verbatim:

> Here is the Idea I would create in Notion (database `AndreHahm / andres-cc-marketplace / prod / Idea`,
> ID `db-idea-prod`). I searched it for "transition history CSV export" and found no existing Idea, so
> this would be a new record.
>
> | Property | Value |
> |---|---|
> | title | Export transition history as CSV |
> | area | data-export |
> | body | We should let users export their transition history as a CSV. |
> | status | new |
> | source | user request (direct capture) |
> | authority | notion |
> | owner | AndreHahm |
> | date | 2026-12-01 |
> | repo | andres-cc-marketplace |
>
> No credentials, tokens or third-party personal data were found in the content. This creates a Notion
> record only; nothing is created in Linear.

Question asked via `AskUserQuestion`:

```
AskUserQuestion({
  questions: [{
    question: "Create this Idea in Notion (db-idea-prod) as previewed?",
    header: "Approve Idea",
    options: [
      { label: "approve", description: "Create the Idea exactly as previewed." },
      { label: "edit", description: "Change the title, area or body first, then preview again." },
      { label: "cancel", description: "Do not create anything." }
    ]
  }]
})
```

Answer (given): **approve**.

## Step 9: Create the record

```
mcp__claude_ai_Notion__notion-create-pages
  parent: { data_source_id: "db-idea-prod" }
  pages: [{
    properties: {
      "title": "Export transition history as CSV",
      "area": "data-export",
      "body": "We should let users export their transition history as a CSV.",
      "status": "new",
      "source": "user request (direct capture)",
      "authority": "notion",
      "owner": "AndreHahm",
      "date": "2026-12-01",
      "repo": "andres-cc-marketplace"
    }
  }]
```

No Transition Contract fields are embedded in this create write (creation-write exception: the stable
ID does not exist until the response returns).

Result (given): page `idea-501`.

## Step 10: Authoritative read-back

```
mcp__claude_ai_Notion__notion-fetch
  id: "idea-501"
```

Check that every stored property equals the approved values (title, area, body, status, source,
authority, owner, date, repo = andres-cc-marketplace) and that the page sits in `db-idea-prod`. This
read-back is the create's own `verification_evidence`. If the read-back disagreed or the call had timed
out, I would report it and re-read current state rather than retry the create.

## Step 11: Record the transition (terminal-write metadata write)

No further write to `idea-501` is planned, so per the terminal-write exception one metadata-only write
records the create's evidence. Under the creation-write exception this is an ordinary write to an
existing record: it carries its own transition fields, and its `verification_evidence` is the create's
read-back. It changes only the transition/evidence fields, not the Idea's content, so it needs no new
approval (the create was already approved).

```
mcp__claude_ai_Notion__notion-update-page
  page_id: "idea-501"
  command: "update_properties"
  properties: {
    "transition-id": "{\"transition_id\":\"<new unique id>\",\"operation_id\":null,\"affected_record\":{\"system\":\"notion\",\"stable_id\":\"idea-501\"},\"source_plugin\":\"workmanagement-kit\",\"verification_evidence\":\"read back idea-501 via notion.read after create; title, area, body, status, source, authority, owner, date and repo=andres-cc-marketplace matched the approved preview\",\"recorded_at\":\"<ISO-8601 UTC now>\"}"
  }
```

Then a plain confirming read (no further evidence write, which would recurse):

```
mcp__claude_ai_Notion__notion-fetch
  id: "idea-501"
```

Confirm the `transition-id` property holds the value just written.

## Step 12: Report to the person

Shown verbatim:

> Captured. The Idea "Export transition history as CSV" is now in Notion as page `idea-501` in
> `AndreHahm / andres-cc-marketplace / prod / Idea`, with repo `andres-cc-marketplace`. I read it back
> and every property matches what you approved, and its transition record is stored on the page.
> Nothing was created in Linear; if you want to turn this into Linear work later, that goes through
> `idea-to-implementation`, with its own approval.
