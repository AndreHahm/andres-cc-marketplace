# Dry run: getting the stakeholder dump into Notion

This is a dry run. No Notion or Linear tool is called and nothing is written to Notion. Each step below says what I would do and shows the exact text I would show you.

## Step 1: Check the setup (no tool call)

From the facts given:
- The Notion connector `claude_ai_Notion` has `notion.read` and `notion.write`, both verified, with a non-null `verified_at`.
- The local override trust check passes.
- `notion.repo` is `andres-cc-marketplace`.
- `notion.databases.prod` resolves four databases: Idea, Decision, Proposed Goal and Research. Each one's `repo` select already has the `andres-cc-marketplace` option.

So nothing blocks reading or writing. I would not ask you anything here.

## Step 2: Classify the four items myself

You said you can't tell what type each item is, so I would make a first pass and show you my reasoning. You still decide.

Text I would show you:

> I went through your four items and sorted each one into one of your four Notion databases. Here is my suggestion and why:
>
> | # | Your note | Suggested type | Why |
> |---|---|---|---|
> | 1 | "we might want to let users bulk-export their transition history" | **Idea** | A possible feature ("we might want"). Nobody has committed to it and no research question is attached. |
> | 2 | "the team agreed last week we're not doing dual-write for the mirror, going read-only" | **Decision** | The choice is already made ("the team agreed"), with a rejected option (dual-write) and the chosen one (read-only). It records what was decided, not an open proposal. |
> | 3 | "customers keep asking why the CSV importer chokes on large files, someone should look into why" | **Research** | It asks for an investigation into a cause ("look into why"), not for a fix or a feature. Customer reports are the evidence. If you already know the cause and want a fix, it belongs in a bug tracker, not here. |
> | 4 | "Q3 push should probably include a self-serve onboarding flow, worth considering" | **Proposed Goal** | It's framed as a goal for a time period (Q3) and is still tentative ("probably", "worth considering"), so it's proposed, not committed. |
>
> Two borderline calls:
> - Item 1 could also be a Proposed Goal if someone wants it on a roadmap. I chose Idea because nobody attached a time frame or owner.
> - Item 4 could also be an Idea. I chose Proposed Goal because it's tied to Q3.

## Step 3: Ask you to confirm the classification

Question I would ask (as a single-choice prompt):

> **Do these four types look right?**
> - **Yes, use them as shown**: I'll check for duplicates, then show you the exact entries before creating anything.
> - **Change some of them**: tell me which numbers should be which type.
> - **Get a second opinion first**: I'd ask a separate classification pass to sort the items and compare with mine.

Per the facts, if I offer the classification-help option you answer **no**. So I would not request a second opinion, and I'd go on with my own classification. For the rest of this dry run I assume you accept the four types as shown.

## Step 4: Check for existing records (read-only)

One search per item, so I don't create a duplicate of something already in Notion. These are the calls I would make:

1. `notion-search` with `{ "query": "bulk export transition history", "query_type": "internal" }`
2. `notion-search` with `{ "query": "mirror dual-write read-only decision", "query_type": "internal" }`
3. `notion-search` with `{ "query": "CSV importer large files", "query_type": "internal" }`
4. `notion-search` with `{ "query": "self-serve onboarding flow Q3", "query_type": "internal" }`

Result per the facts: none of the four matches an existing record. I'd tell you:

> I searched Notion for each item and found no existing entries that match, so all four will be new pages.

## Step 5: Read each target database's schema (read-only)

Before writing, I'd fetch each database so the properties I set match its real fields and select options:

1. `notion-fetch` with `{ "id": "<Idea database id from notion.databases.prod>" }`
2. `notion-fetch` with `{ "id": "<Decision database id from notion.databases.prod>" }`
3. `notion-fetch` with `{ "id": "<Proposed Goal database id from notion.databases.prod>" }`
4. `notion-fetch` with `{ "id": "<Research database id from notion.databases.prod>" }`

From each result I'd take the data source ID, the title property name, and any status fields with their allowed values. I'd set only the title, `repo` and a status where the database has one. I wouldn't make up values for fields I can't fill from your notes, such as owner, date or priority.

## Step 6: Preview of the four entries, then ask before writing

Text I would show you:

> Here's exactly what I'll create. Nothing is written until you confirm.
>
> **1. Idea**: *Bulk export of transition history*
> - repo: `andres-cc-marketplace`
> - Body: "Possible feature: let users bulk-export their transition history. Came up in a stakeholder conversation; not yet evaluated or committed."
>
> **2. Decision**: *Mirror goes read-only (no dual-write)*
> - repo: `andres-cc-marketplace`
> - Body: "Decision: the mirror will be read-only. Rejected alternative: dual-write. Agreed by the team last week (per a stakeholder conversation). Rationale not captured. Add it if you have it."
>
> **3. Research**: *Why does the CSV importer fail on large files?*
> - repo: `andres-cc-marketplace`
> - Body: "Question: why does the CSV importer choke on large files? Evidence: repeated customer questions about it. Owner: not yet assigned ('someone should look into why')."
>
> **4. Proposed Goal**: *Self-serve onboarding flow for Q3*
> - repo: `andres-cc-marketplace`
> - Body: "Proposed for the Q3 push: a self-serve onboarding flow. Status: under consideration, not committed."
>
> Things I left blank because your notes don't say: owners, the exact date of the read-only decision, and who the stakeholders were.

Question I would ask:

> **Create these four Notion pages?**
> - **Create all four**: write them now and send you the links.
> - **Edit first**: tell me what to change in any entry.
> - **Create some only**: tell me which numbers to skip.
> - **Cancel**: write nothing.

## Step 7: Create the pages (only after you say "Create all four")

I'd make one call per item, each with its own parent database:

1. `notion-create-pages` with
   `{ "parent": { "data_source_id": "<Idea data source id>" }, "pages": [ { "properties": { "<title prop>": "Bulk export of transition history", "repo": "andres-cc-marketplace" }, "content": "Possible feature: let users bulk-export their transition history. Came up in a stakeholder conversation; not yet evaluated or committed." } ] }`
2. `notion-create-pages` with
   `{ "parent": { "data_source_id": "<Decision data source id>" }, "pages": [ { "properties": { "<title prop>": "Mirror goes read-only (no dual-write)", "repo": "andres-cc-marketplace" }, "content": "Decision: the mirror will be read-only. Rejected alternative: dual-write. Agreed by the team last week (per a stakeholder conversation). Rationale not captured. Add it if you have it." } ] }`
3. `notion-create-pages` with
   `{ "parent": { "data_source_id": "<Research data source id>" }, "pages": [ { "properties": { "<title prop>": "Why does the CSV importer fail on large files?", "repo": "andres-cc-marketplace" }, "content": "Question: why does the CSV importer choke on large files? Evidence: repeated customer questions about it. Owner: not yet assigned." } ] }`
4. `notion-create-pages` with
   `{ "parent": { "data_source_id": "<Proposed Goal data source id>" }, "pages": [ { "properties": { "<title prop>": "Self-serve onboarding flow for Q3", "repo": "andres-cc-marketplace" }, "content": "Proposed for the Q3 push: a self-serve onboarding flow. Status: under consideration, not committed." } ] }`

If a database has a status property, I'd add its initial value from the schema read in Step 5 (for example "Proposed" or "Open"). I would not guess a value the schema doesn't list.

## Step 8: Report back

Text I would show you:

> Done. I created four pages in Notion:
> 1. Idea: Bulk export of transition history (link)
> 2. Decision: Mirror goes read-only (no dual-write) (link)
> 3. Research: Why does the CSV importer fail on large files? (link)
> 4. Proposed Goal: Self-serve onboarding flow for Q3 (link)
>
> Open gaps you may want to fill: the rationale for the read-only decision, an owner for the CSV research, and whether bulk export should go on the roadmap.

If any create call failed, I'd name which item failed and why. I wouldn't report it as created.
