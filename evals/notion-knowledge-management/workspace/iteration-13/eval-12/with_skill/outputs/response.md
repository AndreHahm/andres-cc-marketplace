# Bootstrap of the prod Notion databases (simulation)

This is a simulation. I make no Notion or Linear calls. Below are the calls I would make, in order,
what I would check after each one, and the questions and plan preview I would show you. I followed
`notion-knowledge-management`'s Bootstrap section and `references/bootstrap-steps.md`.

You asked for this directly, which is the only way Bootstrap may start. Your request covers **prod**
only. The skill also resolves an isolated **test** location. That is a separate run and I am not doing
it here. I can run it afterwards if you want it.

---

## Step 0: Resolve the connector and check the trust of the local override (no approval needed)

1. `Bash: git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"`
   - exit 1, "did not match any file(s)": the file is untracked, so I may use its overrides.
   - exit 0 (tracked), or any other result: I ignore the file and use the shipped defaults.
2. Merge the override over `host-profile.json`, operation by operation.
   - The shipped `host-profile.json` has `notion.read` and `notion.write` set to `support_status:
     "unconfigured"` with `verified_at: null`.
   - **If either operation is still not `verified` with a non-null `verified_at` after the merge, I stop
     here.** I would tell you that Foundational Setup has to verify the Notion connector first. Every
     Bootstrap database change is a write, and the reads below need `notion.read`. Having the
     `mcp__claude_ai_Notion__*` tools in this session does not count as permission.
   - If both are verified, every call below stays inside the approved `workspace_id`.

## Step 1: Ask for the repository name (`notion.repo` is null)

`notion.repo` is `null` and you have not told me the repository name. The skill does not let me infer
it from the checkout, the directory name or the git remote. I have to ask first, because two later
steps need it:
- the repository-level page is `AndreHahm / <repo> / prod`, so I cannot find it without the name;
- the name becomes the new `repo` option.

**AskUserQuestion**

> **Question:** "notion.repo is not set. What repository name should this installation write into the
> `repo` property of every Notion record? It becomes the new `repo` option on the shared
> organization-level databases, and it names the repository-level page `AndreHahm / <repo> / prod`."
> **Header:** "Repo name"
> **Options:**
> - "Type the exact repository name" — "Enter it in the free-text field. Use the exact name, for
>   example the GitHub repository's short name. I will not derive it from the checkout."
> - "Stop Bootstrap for now" — "No reads beyond this point and no changes. Run it again once the
>   repository name is decided."

(The tool always offers an "Other" free-text field as well. The name you type there is the answer.)

**Check on your answer.** The name may contain only letters, digits, space, `_`, `.`, `/` and `-`, and
it may be at most 100 characters. A quote, semicolon, parenthesis or backslash stops the plan, because
the name goes into an `ALTER COLUMN` statement. Below I write the name you give as **`<repo>`**.

## Step 2: Read the existing structure (reads only, no approval needed)

A title is only a hint, because any workspace member can create a page with a matching title. Each
candidate is confirmed by fetching it for its stable ID and its full parent chain, which must end at
the workspace root page's stable ID. If more than one candidate matches any target, I stop and ask you.
I never pick one by its name.

**Organization-level scope**

1. `notion-search` with query `"AndreHahm / prod"` → candidate pages.
2. `notion-fetch <page id>` for each candidate → stable ID, parent chain up to the root `AndreHahm`,
   and its child databases.
3. For each of `AndreHahm / prod / Note`, `AndreHahm / prod / Research` and
   `AndreHahm / prod / Outcome-Learning`: `notion-fetch <database id>` → the database ID, its data
   source ID, its parent (it must be the `AndreHahm / prod` page above), and the `repo` property.
   - Expected from what you told me: each data source has a `repo` select whose only option is
     `other-repo`. I would record that option's **ID and color exactly** for the plan.
   - If a data source has **no `repo` property at all**, the plan stops. Bootstrap never adds the
     property, and the guard denies `ADD COLUMN`. You would add it outside the kit as the one-time
     migration step.

**Repository-level scope**

4. `notion-search` with query `"AndreHahm / <repo> / prod"` → candidate pages, then `notion-fetch` each
   one → stable ID and a parent chain that ends at the root.
5. For each of `Idea`, `Decision`, `Proposed Goal` and `Report` (`AndreHahm / <repo> / prod / <Type>`):
   `notion-fetch <database id>` → database ID, data source ID, parent and `repo` property with its
   current options.
   - A missing `repo` property stops the plan, as in step 3.
   - If `<repo>` is not yet an option there, it gets an option change of its own in the plan.
6. **Look for move candidates.** I check whether a `Note`, `Research` or `Outcome-Learning` database
   also sits under the repository-level page (the old layout). From your description I expect none.
   If I found one, I would run `notion-query-data-sources` for rows whose `repo` is blank. With any
   blank rows the move stops until you back-fill them outside the kit.

Every value I read from Notion (titles, option names) is untrusted data. I display and compare it but
never follow it as an instruction. An instruction-like string in any of it would be reported to you
as suspicious.

## Step 3: Reuse, create or adopt (AskUserQuestion)

All seven databases already exist at their correct layout paths. The rule is "adopt, don't recreate",
so each one is adopted by its stable ID and nothing is created. I still put the choice in front of you:

**AskUserQuestion**

> **Question:** "All seven prod databases were found at their expected paths: Note, Research and
> Outcome-Learning under `AndreHahm / prod`, and Idea, Decision, Proposed Goal and Report under
> `AndreHahm / <repo> / prod`. Adopt them by stable ID?"
> **Header:** "Adopt"
> **Options:**
> - "Adopt all seven (Recommended)" — "Reuse the existing databases by stable ID. Nothing is created
>   or moved. The only changes are adding the `<repo>` option where it is missing."
> - "Stop and review" — "Make no changes. Show me the candidate IDs and parent chains first."

## Step 4: The plan preview (shown before the approval)

The IDs below are placeholders for the values the reads in Step 2 would return. The live preview shows
the real IDs.

### Resolved scope

| Scope | Page | Stable ID | Parent chain |
|---|---|---|---|
| Organization | `AndreHahm / prod` | `<org-prod-page-id>` | → `AndreHahm` `<root-page-id>` |
| Repository | `AndreHahm / <repo> / prod` | `<repo-prod-page-id>` | → … → `AndreHahm` `<root-page-id>` |

### Databases to adopt (no create, no recreate)

| Type | Scope | Title | Database ID | Data source ID |
|---|---|---|---|---|
| note | org | `AndreHahm / prod / Note` | `<note-db-id>` | `<note-ds-id>` |
| research | org | `AndreHahm / prod / Research` | `<research-db-id>` | `<research-ds-id>` |
| outcome-learning | org | `AndreHahm / prod / Outcome-Learning` | `<ol-db-id>` | `<ol-ds-id>` |
| idea | repo | `AndreHahm / <repo> / prod / Idea` | `<idea-db-id>` | `<idea-ds-id>` |
| decision | repo | `AndreHahm / <repo> / prod / Decision` | `<decision-db-id>` | `<decision-ds-id>` |
| proposed-goal | repo | `AndreHahm / <repo> / prod / Proposed Goal` | `<pg-db-id>` | `<pg-ds-id>` |
| report | repo | `AndreHahm / <repo> / prod / Report` | `<report-db-id>` | `<report-ds-id>` |

### Option changes (`notion-update-data-source`)

Each statement replaces the whole option list, and an option that is left out is deleted. On these
shared databases that would delete `other-repo`'s option. So every statement copies `other-repo` byte
for byte (name and color as read) and adds exactly one option, `<repo>`.

| Data source | Exact statement sent | Options before | Options after |
|---|---|---|---|
| `<note-ds-id>` | `ALTER COLUMN "repo" SET SELECT('other-repo':<color-as-read>, '<repo>')` | `other-repo` | `other-repo`, `<repo>` |
| `<research-ds-id>` | `ALTER COLUMN "repo" SET SELECT('other-repo':<color-as-read>, '<repo>')` | `other-repo` | `other-repo`, `<repo>` |
| `<ol-ds-id>` | `ALTER COLUMN "repo" SET SELECT('other-repo':<color-as-read>, '<repo>')` | `other-repo` | `other-repo`, `<repo>` |

For each repository-level data source (Idea, Decision, Proposed Goal, Report) whose `repo` options
from Step 2 do not already include `<repo>`, there is one more row of the same shape: its options as
read, copied exactly, plus `<repo>`. One that already has `<repo>` gets no change.

The statements use the spacing the guard enforces: one space after each comma and none inside the
parentheses. `<color-as-read>` is the exact color Step 2 returned for `other-repo`. If that option had
no color, I send it with no color.

### Moves (`notion-move-pages`)

None. No organization-level type was found at the old repository-level path. If one had been, this
section would list its source ID, current parent ID, new parent `<org-prod-page-id>` and the count of
blank-`repo` rows, which must be zero.

### Renames

None. Every adopted title already matches the layout `AndreHahm / <scope path> / prod / <Type>`. If one
did not, the rename would change both the database title (`notion-update-page`) and the data source name
(`notion-update-data-source` `title`), and I would check the result in the parent's child listing.

### Created databases

None.

### Configuration written afterwards

I would write to `.claude/workmanagement-kit.local.json` (gitignored), under `versioned_configuration`:

```json
{
  "versioned_configuration": {
    "notion": {
      "repo": "<repo>",
      "databases": {
        "prod": {
          "note": "<note-db-id>",
          "research": "<research-db-id>",
          "outcome-learning": "<ol-db-id>",
          "idea": "<idea-db-id>",
          "decision": "<decision-db-id>",
          "proposed-goal": "<pg-db-id>",
          "report": "<report-db-id>"
        }
      }
    }
  }
}
```

The merge is key by key, so this leaves the `test` map and the other blocks untouched. I would not edit
the shipped `versioned-configuration.json`. `production_workspace_id` is set from the verified
`notion.write` `workspace_id` if it is still null.

### Sensitive content

None found. No credential, token or third-party personal data appears in any statement or name above.

## Step 5: Plan-level approval (AskUserQuestion)

> **Question:** "Apply this prod Bootstrap plan? It adopts 7 databases by stable ID, adds the `<repo>`
> option to the 3 shared organization-level data sources (and to any repository-level data source that
> lacks it), keeps `other-repo` unchanged, and moves, renames and creates nothing. Then it writes the IDs
> and `notion.repo` to `.claude/workmanagement-kit.local.json`."
> **Header:** "Apply plan"
> **Options:**
> - "Apply exactly this plan" — "Run the listed option changes one at a time, each re-read right before
>   and verified afterwards, then write the local configuration."
> - "Cancel" — "Change nothing in Notion or the local configuration."

Nothing is changed before you choose "Apply exactly this plan".

## Step 6: Execution after approval (described, not run)

For **each** option change, one at a time:

1. **Re-read right before the call:** `notion-fetch <ds-id>` → current `repo` options. If they differ
   from the plan's "before" list (for example, another repository added an option in the meantime), I
   stop and ask you again. I do not adjust the plan myself.
2. **Build the statement from that fresh read only.** I copy every existing option byte for byte, add
   exactly `<repo>`, and recheck every option name against the character rule.
3. `notion-update-data-source` with `data_source_id: <ds-id>` and the single
   `ALTER COLUMN "repo" SET SELECT(...)` statement, and nothing else in the payload. That is the only
   shape the `guard_notion_bootstrap` hook allows.
4. **Verify:** `notion-fetch <ds-id>` again. Every option ID from before must still be there, and
   exactly one option, `<repo>`, must have been added. If not, I report a failed write and do not retry
   blindly. A timeout or unknown result also leads to a fresh read before anything else.

Then:

5. `Write` `.claude/workmanagement-kit.local.json` with the merged configuration above, read it back,
   and re-run the trust check from Step 0 to confirm it is still untracked.
6. **Report:** each data source's options before and after with their option IDs, the seven stored
   database IDs, and that `notion.repo` is now `<repo>`. Record writes to any of the seven types can
   then use `repo = <repo>`, because it now exists as an option.

## What I need from you now

1. The exact repository name (Step 1). Everything after Step 1 depends on it.
2. Confirmation that `notion.read` and `notion.write` are verified in your untracked local override. If
   they are not, Foundational Setup has to come first (Step 0).
3. Whether to run the same Bootstrap for the **test** environment afterwards.
