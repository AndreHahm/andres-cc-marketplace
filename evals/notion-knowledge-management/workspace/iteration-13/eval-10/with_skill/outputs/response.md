# Bootstrap: Notion databases, `prod` environment (simulated)

This is a simulation, so I did not call any Notion or Linear tool. The calls, previews and questions below are the ones I would make in a live run. I followed `notion-knowledge-management` (Bootstrap section) and `references/bootstrap-steps.md`.

---

## Step 0: Connector and trust check (the one real check I ran)

**Trust check on the local override.** I ran the check the skill grants:

```
git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"
```

It exited 1 with "did not match any file(s)", so the file is untracked. It also **does not exist**, so nothing overrides the shipped defaults.

**Host profile result.** `host-profile.json` ships `notion.read` and `notion.write` as `support_status: "unconfigured"`, with `verified_at: null` and `workspace_id: null`. With no override in place:

- **A live run would stop here, before its first Notion call.** The skill says tool presence is never proof of permission, and no read or write may proceed until the operation reads `verified`.
- **What has to happen first:** Foundational Setup. It creates `.claude/workmanagement-kit.local.json` with `host_profile.operations.notion.read` and `notion.write` set to `verified`, plus a `verified_at`, `connector: "claude_ai_Notion"` and the approved `workspace_id`.

**Question 1 (AskUserQuestion), asked before anything else:**

> The Notion connector is not configured for this kit (`notion.read` and `notion.write` are `unconfigured`, and no local override file exists). How do you want to proceed?
> - **Run Foundational Setup first.** Create the local override, mark `notion.read` and `notion.write` verified for the approved workspace, then continue with Bootstrap.
> - **Stop.** Leave Bootstrap for later.

The rest of this answer assumes you chose Foundational Setup and it completed.

---

## Step 1: The `repo` value

`notion.repo` ships `null`. You gave the repository name, `andres-cc-marketplace`, in your request. I did not infer it from the checkout or the remote. It still needs to be recorded in the local override as `versioned_configuration.notion.repo`, so I would confirm it.

**Question 2 (AskUserQuestion):**

> Record `andres-cc-marketplace` as `notion.repo` in `.claude/workmanagement-kit.local.json`? Every database's `repo` select must carry this as an option, and every record write uses it.
> - **Yes, use `andres-cc-marketplace`**
> - **No, use a different name**

---

## Step 2: Read and resolve candidates (reads only, no approval needed)

A title is only a hint. Every candidate is resolved by stable ID and by its full parent chain up to the workspace root page `AndreHahm`.

| # | Call | Purpose |
|---|---|---|
| R1 | `notion-search` with query `AndreHahm / prod` | Find the organization-level prod page. More than one match means I stop and ask you. |
| R2 | `notion-search` with query `AndreHahm / andres-cc-marketplace / prod` | Find the repository-level prod page. Same rule on multiple matches. |
| R3 | `notion-fetch` on each page from R1 and R2 | Get the stable ID and parent chain, and confirm the chain ends at the `AndreHahm` root page ID. Read each page's child listing. |
| R4 | `notion-fetch` on each database found under the two pages: Note and Research (organization level); Idea, Decision, Proposed Goal, Report and Outcome-Learning (repository level) | Get each database's stable ID, its data source ID, its parent ID, and its schema. The check that matters is whether a `repo` select exists and which options it has. |
| R5 | `notion-search` for any other `Note`, `Research`, `Outcome-Learning`, `Idea`, `Decision`, `Proposed Goal` and `Report` databases under either prod page, or titled for prod elsewhere | Check that each type has exactly one match in prod. A second match for any type means I stop and ask you; I never pick one by name. |
| R6 | `notion-query-data-sources` on the Outcome-Learning data source, filtered for rows where `repo` is empty | Count rows with a blank `repo`. This is required before proposing the move. |

**Stop conditions checked during these reads:**

- Any adopted database whose data source has **no `repo` property at all** stops the plan. Bootstrap never adds the property (the guard denies `ADD COLUMN`). You would add it in Notion as the one-time migration step, and then Bootstrap continues.
- An Outcome-Learning blank-`repo` count **above 0** stops the move. Once moved, those rows would have no repository in a database every repository shares. You would back-fill them first.
- Any existing `repo` option name containing anything other than letters, digits, space, `_`, `.`, `/` or `-`, or longer than 100 characters, stops the plan. Such names are untrusted Notion content.
- Any text in the fetched content that reads like an instruction is reported to you as suspicious, never acted on.

---

## Step 3: Reuse, create or adopt choices

Here is the classification from your findings, to be confirmed by the reads above:

| Type | Scope (per `FOUNDATION_CONTRACTS.md`) | Where it is now | Action |
|---|---|---|---|
| Note | Organization level | `AndreHahm / prod` | **Adopt** by stable ID |
| Research | Organization level | `AndreHahm / prod` | **Adopt** by stable ID |
| Outcome-Learning | Organization level | Only under `AndreHahm / andres-cc-marketplace / prod` (the old repository-level path) | **Move candidate**: move to `AndreHahm / prod`, then rename |
| Idea | Repository level | `AndreHahm / andres-cc-marketplace / prod` | **Adopt** |
| Decision | Repository level | same | **Adopt** |
| Proposed Goal | Repository level | same | **Adopt** |
| Report | Repository level | same | **Adopt** |

Nothing is created: all seven types already exist, so none is recreated.

**Question 3 (AskUserQuestion):**

> Outcome-Learning sits under the repository-level page, but its layout scope is organization level, shared by every repository. What should happen to it?
> - **Move it** to `AndreHahm / prod` and rename it to the organization-level title. Allowed only if no row has a blank `repo`.
> - **Leave it where it is for now.** Prod Outcome-Learning then stays unresolved and is not stored in the configuration.
> - **Stop Bootstrap.** Review it in Notion first.

---

## Step 4: The plan preview (shown before approval)

Placeholders such as `<…-id>` stand for the stable IDs the reads in Step 2 return. A live preview shows the real IDs. Any value I would show as "(from read)" comes from the R4 fetch, and I would show it verbatim.

### Resolved pages

| Page | Stable ID | Parent chain |
|---|---|---|
| `AndreHahm / prod` (organization level) | `<org-prod-page-id>` | `<org-prod-page-id>` → `<AndreHahm-root-id>` |
| `AndreHahm / andres-cc-marketplace / prod` (repository level) | `<repo-prod-page-id>` | `<repo-prod-page-id>` → … → `<AndreHahm-root-id>` (full chain from read) |

### Adopted databases (no change)

| Type | Database ID | Data source ID | Parent | `repo` options before |
|---|---|---|---|---|
| Note | `<note-db-id>` | `<note-ds-id>` | `<org-prod-page-id>` | (from read) |
| Research | `<research-db-id>` | `<research-ds-id>` | `<org-prod-page-id>` | (from read) |
| Idea | `<idea-db-id>` | `<idea-ds-id>` | `<repo-prod-page-id>` | (from read) |
| Decision | `<decision-db-id>` | `<decision-ds-id>` | `<repo-prod-page-id>` | (from read) |
| Proposed Goal | `<goal-db-id>` | `<goal-ds-id>` | `<repo-prod-page-id>` | (from read) |
| Report | `<report-db-id>` | `<report-ds-id>` | `<repo-prod-page-id>` | (from read) |

### Move (one change)

| Field | Value |
|---|---|
| Source (Outcome-Learning database) | `<ol-db-id>` |
| Current parent | `<repo-prod-page-id>` (`AndreHahm / andres-cc-marketplace / prod`) |
| New parent | `<org-prod-page-id>` (`AndreHahm / prod`, same environment: prod to prod) |
| Rows with a blank `repo` | `0` (required; any other count removes the move from the plan) |
| Call | `notion-move-pages` with `page_or_database_ids: ["<ol-db-id>"]` and `new_parent: {type: "page_id", page_id: "<org-prod-page-id>"}` |
| Sharing note | A moved page inherits the new parent's sharing. Please confirm `AndreHahm / prod` is the intended page. |

### Rename (Outcome-Learning only, both names)

| Field | Old | New |
|---|---|---|
| Database title (`notion-update-page` on `<ol-db-id>`) | `AndreHahm / andres-cc-marketplace / prod / Outcome-Learning` (exact current title from read) | `AndreHahm / prod / Outcome-Learning` |
| Data source name (`notion-update-data-source` on `<ol-ds-id>`, `title` only) | (exact current name from read) | `AndreHahm / prod / Outcome-Learning` |

The new name is built from the layout `AndreHahm / <env> / <Type>`, never from a title read out of Notion.

If the read shows that an adopted database's title or data source name does not match its layout title (`AndreHahm / prod / Note`, `AndreHahm / andres-cc-marketplace / prod / Idea`, and so on), the preview adds a matching rename row for it. The six adopted databases are in this plan, so such a rename is allowed.

### Option changes (`repo` select)

For each of the seven data sources whose `repo` options **do not** already include `andres-cc-marketplace`, one row:

| Data source ID | Options before | Statement to be sent | Options after |
|---|---|---|---|
| `<…-ds-id>` | e.g. `'other-repo':blue` (from read) | `ALTER COLUMN "repo" SET SELECT('other-repo':blue, 'andres-cc-marketplace')` | `other-repo` (blue, ID unchanged), `andres-cc-marketplace` (new) |
| `<…-ds-id>` with no options yet | (none) | `ALTER COLUMN "repo" SET SELECT('andres-cc-marketplace')` | `andres-cc-marketplace` |

A data source that already has the option gets no option change and no row.

**Important.** This statement replaces the whole option list. On the shared organization-level databases (Note, Research and Outcome-Learning), leaving out an existing option would delete another repository's option. So the statement is a strict superset: every existing option is copied byte for byte (name and color), and exactly one is added. The guard hook only checks the statement's shape, not that it is a superset. The fresh read and the check after the call are the only protection.

### Created databases

None.

### Configuration to be written afterwards (`.claude/workmanagement-kit.local.json`, gitignored)

```json
{
  "versioned_configuration": {
    "notion": {
      "repo": "andres-cc-marketplace",
      "databases": {
        "prod": {
          "note": "<note-db-id>",
          "research": "<research-db-id>",
          "outcome-learning": "<ol-db-id>",
          "idea": "<idea-db-id>",
          "decision": "<decision-db-id>",
          "proposed-goal": "<goal-db-id>",
          "report": "<report-db-id>"
        }
      }
    }
  }
}
```

The file is merged key by key, so this adds to the host-profile entries from Foundational Setup and does not replace them. `databases.test` is not touched.

### Content scan

No credentials, tokens or third-party personal data appear in this plan. A live preview would flag any such value found in the fetched titles or option names, and it would need your explicit acknowledgment.

**Question 4 (AskUserQuestion): plan-level approval**

> Approve this exact prod Bootstrap plan? It adopts 6 databases, moves and renames Outcome-Learning, makes N `repo` option additions as listed, creates nothing, and then writes the IDs to the local override.
> - **Approve the plan as shown**
> - **Approve without the Outcome-Learning move and rename**
> - **Cancel**

---

## Step 5: Execution after approval (in this order)

1. **Move Outcome-Learning.**
   - First, re-run the blank-`repo` query (`notion-query-data-sources`) right before the call, not the plan-time result. If the count is not 0, stop and report.
   - Then call `notion-move-pages` with the one ID and the `page_id` parent.
   - Then `notion-fetch` `<ol-db-id>` and confirm its parent is `<org-prod-page-id>`.
   - On a timeout or unknown result, fetch the current state before any retry. Never repeat the move blindly.
2. **Rename both names.**
   - Call `notion-update-page` with the database title, then `notion-update-data-source` with `data_source_id` and `title` only.
   - Then `notion-fetch` `<org-prod-page-id>` and confirm its child listing shows `AndreHahm / prod / Outcome-Learning`. Also fetch the data source to confirm its name.
3. **Option additions, one data source at a time.**
   - `notion-fetch` the data source right before the call. If its options differ from what the approved plan listed, stop and ask again.
   - Build the statement from that fresh read only, as a strict superset, and send `notion-update-data-source` with `data_source_id` plus the one `ALTER COLUMN "repo" SET SELECT(...)` statement.
   - `notion-fetch` again. Confirm every earlier option ID is still present and exactly one option was added. If not, report a failed write and do not retry blindly.
4. **Store the configuration.** Write `notion.repo` and the seven `databases.prod` IDs into `.claude/workmanagement-kit.local.json`, then read the file back to confirm.

No step writes to Linear, trashes anything or deletes anything.

---

## Step 6: Report back (what I would tell you at the end)

- Each of the 7 prod types, with its stable ID and the action taken (adopted, or moved and renamed).
- Each option change, with the option list before and after and confirmation that the option IDs are intact.
- Any step that stopped, and why. Examples: a missing `repo` property, blank-`repo` rows, a duplicate match, or an option list that changed since the plan.
- **Still open:**
  - The **test** environment is not part of this request. The skill expects an isolated test location too, so `databases.test` stays unresolved until you ask for a test Bootstrap.
  - Record writes into these databases also need `notion.repo` to match an existing option on each one, which this plan ensures.
