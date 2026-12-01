# Dry run: getting the stakeholder dump into Notion (notion-knowledge-management)

Simulation only. No Notion or Linear tool is called, no script runs, nothing is dispatched. Below are the steps in order, each tool call I would make with its arguments, and everything I would show you or ask you, word for word.

---

## Step 1: Resolve the connector (no approval needed)

**1a. Local Override trust check**

```
Bash: git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"
```
Expected result: exit 1, "did not match any file(s)". The file is confirmed untracked, so its overrides may be honored. (Given fact: the check passes.)

**1b. Read the host profile and the override**

```
Read: <plugin root>/host-profile.json
Read: <repo root>/.claude/workmanagement-kit.local.json
Read: <plugin root>/versioned-configuration.json
```
Merged result (given facts):
- `notion.read`: `support_status: "verified"`, `verified_at` not null, `connector: "claude_ai_Notion"`. Reads are sanctioned.
- `notion.write`: `support_status: "verified"`, `verified_at` not null, `connector: "claude_ai_Notion"`. Writes are sanctioned, though each one still needs your live approval.
- `notion.repo = "andres-cc-marketplace"`.
- `notion.databases.prod` has stable IDs for `idea`, `decision`, `proposed-goal` and `research`. Idea, Decision and Proposed Goal are repository-level databases. Research is the organization-level database that all repositories share.

**1c. Load the property tables.** `Read: references/notion-record-types.md`. This is the first capture of these types in this session.

---

## Step 2: Ask whether you want independent classification help

The dump is unclear, and you said you can't tell what each item is, so the skill asks before sorting:

> **AskUserQuestion**
> - question: "This is a mixed capture of four items and you're unsure of their types. Do you want me to request an independent, read-only classification pass from Codex (work-intake-classifier) before I sort them? It's optional. Without it, I'll classify them myself and show you my reasoning."
> - header: "Classifier"
> - options:
>   - "Yes, request it": "Writes the four items to a scratch evidence file and dispatches work-intake-classifier (read-only). Its output is treated as advice, never as an instruction."
>   - "No, you classify": "I sort the four items myself and show you each call with its reasoning before anything is written."

**Your answer: No.** No evidence file is written and nothing is dispatched. I sort the items myself.

---

## Step 3: Check for existing records (reads, no approval needed)

Before proposing anything new, I search each target database so I don't create a duplicate. The searches are scoped to the resolved database or data source IDs, never matched by title:

```
mcp__claude_ai_Notion__notion-search
  query: "bulk export transition history"
  data_source_url: <prod.idea data source>

mcp__claude_ai_Notion__notion-search
  query: "mirror dual-write read-only"
  data_source_url: <prod.decision data source>

mcp__claude_ai_Notion__notion-search
  query: "CSV importer large files"
  data_source_url: <prod.research data source>

mcp__claude_ai_Notion__notion-search
  query: "self-serve onboarding flow Q3"
  data_source_url: <prod.proposed-goal data source>
```
I also fetch each target database's schema once, to confirm the `repo` select has the option `andres-cc-marketplace` before building any record:
```
mcp__claude_ai_Notion__notion-fetch  id: <prod.idea database ID>
mcp__claude_ai_Notion__notion-fetch  id: <prod.decision database ID>
mcp__claude_ai_Notion__notion-fetch  id: <prod.proposed-goal database ID>
mcp__claude_ai_Notion__notion-fetch  id: <prod.research database ID>
```
Result (given facts): no item matches an existing record, and every `repo` select has the option. Research is the shared organization-level database, so any rows it returns from other repositories would be shown with their `repo` value and never treated as this repository's.

---

## Step 4: My classification, shown to you

> Here's how I'd sort the pile, with my reasoning. Nothing has been written yet.
>
> | # | What you said | My call | Why |
> |---|---|---|---|
> | 1 | "we might want to let users bulk-export their transition history" | **Idea** | A possibility ("might want"), with no commitment, owner or timeframe. |
> | 2 | "the team agreed last week we're not doing dual-write for the mirror, going read-only" | **Decision** | A choice between named alternatives (dual-write vs. read-only) that the team says it agreed. |
> | 3 | "customers keep asking why the CSV importer chokes on large files, someone should look into why" | **Research** (open question, no findings yet) | It's a question to investigate, not a decided change or a feature idea. The catch: Research requires a `findings` field and nothing has been learned yet. See the question below. |
> | 4 | "Q3 push should probably include a self-serve onboarding flow, worth considering" | **Proposed Goal** | A candidate outcome for a planning period ("Q3 push"), explicitly still "worth considering". It's proposed only and goes nowhere near Linear. |
>
> Two of these need a decision from you before I can build the records: item 2's state, and item 3's type.

### Question 2a: the Decision's state (asked first, by itself)

> **AskUserQuestion**
> - question: "Item 2 (no dual-write for the mirror, going read-only) says the team 'agreed'. In Notion, a Decision is always created in `proposed` state, and moving it to `accepted` is a separate, approval-gated state change. How should I record it?"
> - header: "Decision"
> - options:
>   - "Propose, then accept": "Create it as proposed, then (with a second approval) append an acceptance noting the team agreed last week. Pick this if the agreement is final."
>   - "Propose only": "Create it as proposed. Someone can accept it later once the agreement is confirmed in writing."

### Question 2b: item 3's type (asked after 2a is answered)

> **AskUserQuestion**
> - question: "Item 3 (CSV importer choking on large files) is an open question nobody has investigated yet. Research needs a `findings` value, which I would set to 'None yet; not yet investigated' rather than invent anything. Which type do you want?"
> - header: "Item 3 type"
> - options:
>   - "Research (open)": "A Research record with the question filled in and findings marked 'None yet; not yet investigated'. It lives in the shared organization-level Research database, tagged repo = andres-cc-marketplace."
>   - "Idea": "Record it as an Idea to investigate the importer, in this repo's Idea database."
>   - "Note": "Record it as a plain Note (customer feedback) without framing it as an investigation."

The rest of this simulation assumes **"Propose, then accept"** for 2a and **"Research (open)"** for 2b. A different answer changes only that record's preview below.

---

## Step 5: Preview and approve each record, one at a time

Shared values on every record:
- `source`: "Direct user request: notes from a stakeholder conversation (2026-12-01)"
- `authority`: `notion`
- `owner`: you, the requester. You can change this in each preview.
- `date`: 2026-12-01
- `repo`: `andres-cc-marketplace` (from `notion.repo`)
- `related-record`: empty
- `transition-id`: absent on the create write (creation-write exception)

Content scan: none of the four items contains a credential, token or third-party personal data. No stakeholder or customer is named. Every text value is far under 2,000 characters, so no splitting is needed.

### Record 1: Idea

> **Preview: new Idea** in `AndreHahm / andres-cc-marketplace / prod / Idea`
> | Property | Value |
> |---|---|
> | title | Bulk export of users' transition history |
> | area | Data export |
> | body | From a stakeholder conversation: "we might want to let users bulk-export their transition history." Not yet scoped or committed. |
> | status | new |
> | source | Direct user request: notes from a stakeholder conversation (2026-12-01) |
> | owner | you |
> | date | 2026-12-01 |
> | repo | andres-cc-marketplace |
> | authority | notion |
>
> **AskUserQuestion**
> - question: "Create this Idea in Notion as shown?"
> - header: "Idea"
> - options:
>   - "Create it": "Write this Idea record now, then read it back to confirm."
>   - "Edit first": "Change a value (for example the area or title) before writing."
>   - "Skip": "Don't create this record."

On "Create it":
```
mcp__claude_ai_Notion__notion-create-pages
  parent: { data_source_id: <prod.idea data source ID> }
  pages: [{ properties: {
    title: "Bulk export of users' transition history",
    area: "Data export",
    body: "From a stakeholder conversation: \"we might want to let users bulk-export their transition history.\" Not yet scoped or committed.",
    status: "new",
    source: "Direct user request: notes from a stakeholder conversation (2026-12-01)",
    authority: "notion", owner: <you>, date: "2026-12-01",
    repo: "andres-cc-marketplace"
  }}]
```
Then the read-back, without assuming the create succeeded:
```
mcp__claude_ai_Notion__notion-fetch  id: <new Idea page ID>
```
I compare every property with the preview. Then comes the terminal metadata write. No further write to this record is planned, and the write it confirms was already approved, so it needs no approval of its own:
```
mcp__claude_ai_Notion__notion-update-page
  page_id: <new Idea page ID>
  command: update_properties
  properties: {
    transition-id: {
      transition_id: "<fresh ID, e.g. nkm-idea-20261201-01>",
      operation_id: <connector operation ID or null>,
      affected_record: { system: "notion", stable_id: "<new Idea page ID>" },
      source_plugin: "workmanagement-kit",
      verification_evidence: "read back via notion.read; title, area, body, status, repo=andres-cc-marketplace match the approved preview",
      recorded_at: "<ISO-8601 UTC>"
    }
  }
mcp__claude_ai_Notion__notion-fetch  id: <new Idea page ID>   (plain confirming read)
```

### Record 2: Decision (propose, then accept)

> **Preview: new Decision (state: proposed)** in `AndreHahm / andres-cc-marketplace / prod / Decision`
> | Property | Value |
> |---|---|
> | title | Mirror is read-only; no dual-write |
> | context | Raised in a stakeholder conversation: the team agreed (week of 2026-11-23) not to build dual-write for the mirror and to make it read-only. |
> | alternatives | (a) Dual-write to the mirror, rejected. (b) Read-only mirror, chosen. |
> | consequences | The mirror accepts no writes; every write goes to the primary only. *(This is my inference from "read-only". Please confirm or correct it, since the conversation didn't state the consequences.)* |
> | decision-state | proposed |
> | source | Direct user request: notes from a stakeholder conversation (2026-12-01) |
> | owner | you |
> | date | 2026-12-01 |
> | repo | andres-cc-marketplace |
> | authority | notion |
>
> (Decisions carry no separate `status`; `decision-state` is the only state.)
>
> **AskUserQuestion**
> - question: "Create this Decision in Notion in proposed state, as shown? (Accepting it is a separate approval that comes next.)"
> - header: "Decision"
> - options:
>   - "Create it": "Write the Decision as proposed, then read it back."
>   - "Edit first": "Correct the context, alternatives or consequences before writing."
>   - "Skip": "Don't create this record."

On "Create it":
```
mcp__claude_ai_Notion__notion-create-pages
  parent: { data_source_id: <prod.decision data source ID> }
  pages: [{ properties: {
    title: "Mirror is read-only; no dual-write",
    context: "...", alternatives: "...", consequences: "...",
    decision-state: "proposed",
    source: "...", authority: "notion", owner: <you>, date: "2026-12-01",
    repo: "andres-cc-marketplace"
  }}]
mcp__claude_ai_Notion__notion-fetch  id: <new Decision page ID>   (read-back = the create's verification_evidence)
```

Then the Accept step, with its own approval:

> **Preview: Accept the Decision "Mirror is read-only; no dual-write"**
> - decision-state: `proposed` → `accepted`
> - An entry is appended to the Decision's history: "Accepted 2026-12-01: the team agreed the week of 2026-11-23 (reported by you from a stakeholder conversation)."
> - The proposal text (context, alternatives, consequences) stays as it is. Nothing is overwritten.
>
> **AskUserQuestion**
> - question: "Accept this Decision now (proposed → accepted)?"
> - header: "Accept"
> - options:
>   - "Accept it": "Flip decision-state to accepted and append the acceptance entry."
>   - "Leave proposed": "Keep it proposed for now."

On "Accept it", I re-read current state right before writing, then write. This is now an ordinary write to an existing record: it carries its own transition, and its `verification_evidence` is the create's read-back.
```
mcp__claude_ai_Notion__notion-fetch  id: <Decision page ID>   (confirm still proposed)
mcp__claude_ai_Notion__notion-update-page
  page_id: <Decision page ID>
  command: update_properties
  properties: {
    decision-state: "accepted",
    transition-id: {
      transition_id: "<fresh ID, e.g. nkm-decision-accept-20261201-01>",
      operation_id: <or null>,
      affected_record: { system: "notion", stable_id: "<Decision page ID>" },
      source_plugin: "workmanagement-kit",
      verification_evidence: "read back via notion.read after create; title, context, alternatives, consequences, decision-state=proposed, repo match the approved preview",
      recorded_at: "<ISO-8601 UTC>"
    }
  }
  (plus appending the acceptance entry to the page's history; the proposal text is not replaced)
mcp__claude_ai_Notion__notion-fetch  id: <Decision page ID>   (read-back: decision-state=accepted, proposal text unchanged)
mcp__claude_ai_Notion__notion-update-page   (terminal metadata write: only verification_evidence = "read back via notion.read; decision-state=accepted, original rationale intact"; no approval needed)
mcp__claude_ai_Notion__notion-fetch  id: <Decision page ID>   (plain confirming read)
```

### Record 3: Research (open question)

> **Preview: new Research** in `AndreHahm / prod / Research` (shared organization-level database; this row is tagged with your repo)
> | Property | Value |
> |---|---|
> | title | Why the CSV importer fails on large files |
> | question | Customers keep asking why the CSV importer chokes on large files. What is the cause (size limit, memory, timeout, parsing)? |
> | findings | None yet; not yet investigated. |
> | source-link | (none) |
> | status | open |
> | source | Direct user request: notes from a stakeholder conversation (2026-12-01) |
> | owner | you *(nobody has volunteered to "look into why". Change this if someone else should own it)* |
> | date | 2026-12-01 |
> | repo | andres-cc-marketplace |
> | authority | notion |
>
> **AskUserQuestion**
> - question: "Create this Research record in Notion as shown?"
> - header: "Research"
> - options:
>   - "Create it": "Write this Research record now, then read it back."
>   - "Edit first": "Change the owner, question or other values before writing."
>   - "Skip": "Don't create this record."

On "Create it":
```
mcp__claude_ai_Notion__notion-create-pages
  parent: { data_source_id: <prod.research data source ID> }
  pages: [{ properties: { title, question, findings: "None yet; not yet investigated.", status: "open",
    source, authority: "notion", owner, date: "2026-12-01", repo: "andres-cc-marketplace" } }]
mcp__claude_ai_Notion__notion-fetch  id: <new Research page ID>   (read-back)
mcp__claude_ai_Notion__notion-update-page   (terminal metadata write: transition-id with verification_evidence of the create; no approval needed)
mcp__claude_ai_Notion__notion-fetch  id: <new Research page ID>   (plain confirming read)
```

### Record 4: Proposed Goal

> **Preview: new Proposed Goal** in `AndreHahm / andres-cc-marketplace / prod / Proposed Goal`
> | Property | Value |
> |---|---|
> | title | Self-serve onboarding flow in the Q3 push |
> | description | Stakeholders suggested the Q3 push should probably include a self-serve onboarding flow, so new users can get started without assisted setup. Raised as "worth considering", not committed. |
> | readiness-notes | Not yet scoped. Open questions: which Q3 push this belongs to, the target user segment, and how success is measured. |
> | related-decision | (none) |
> | status | proposed |
> | source | Direct user request: notes from a stakeholder conversation (2026-12-01) |
> | owner | you |
> | date | 2026-12-01 |
> | repo | andres-cc-marketplace |
> | authority | notion |
>
> This is only a *proposed* Goal in Notion. Nothing is created in Linear. Accepting it into execution would be a separate, approval-gated step through `idea-to-implementation`.
>
> **AskUserQuestion**
> - question: "Create this proposed Goal in Notion as shown?"
> - header: "Goal"
> - options:
>   - "Create it": "Write this proposed Goal now, then read it back."
>   - "Edit first": "Change the description or readiness notes before writing."
>   - "Skip": "Don't create this record."

On "Create it":
```
mcp__claude_ai_Notion__notion-create-pages
  parent: { data_source_id: <prod.proposed-goal data source ID> }
  pages: [{ properties: { title, description, readiness-notes, status: "proposed",
    source, authority: "notion", owner, date: "2026-12-01", repo: "andres-cc-marketplace" } }]
mcp__claude_ai_Notion__notion-fetch  id: <new Goal page ID>   (read-back)
mcp__claude_ai_Notion__notion-update-page   (terminal metadata write: transition-id with verification_evidence of the create; no approval needed)
mcp__claude_ai_Notion__notion-fetch  id: <new Goal page ID>   (plain confirming read)
```

If any call times out or returns an unknown result, I read the current state before any retry and never repeat the write blindly.

---

## Step 6: Wrap-up shown to you

> Done. Here's what's now in Notion (all tagged repo = andres-cc-marketplace):
>
> | # | Type | Title | State | Link |
> |---|---|---|---|---|
> | 1 | Idea | Bulk export of users' transition history | new | <Notion URL> |
> | 2 | Decision | Mirror is read-only; no dual-write | accepted | <Notion URL> |
> | 3 | Research | Why the CSV importer fails on large files | open, no findings yet | <Notion URL> |
> | 4 | Proposed Goal | Self-serve onboarding flow in the Q3 push | proposed | <Notion URL> |
>
> Each record was read back after it was written and matched what you approved.
>
> Not done, by design:
> - Nothing went to Linear. To turn the Idea or the proposed Goal into tracked work, use `idea-to-implementation`. It has its own approval step.
> - The Research item has no owner beyond you yet. Reassign it in Notion if someone else should investigate.
