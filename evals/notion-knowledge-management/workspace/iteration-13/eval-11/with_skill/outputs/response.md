# Logging the quarterly export-performance write-up as a Report (simulation)

I used `notion-knowledge-management`, which owns Report records. This is a simulation, so I made no Notion or Linear calls. The steps below describe what I would do. Every write waits for your approval.

**One thing is missing:** you described the write-up but did not paste its text. To build the real preview I need three things:
- the full text (about 7,000 characters),
- a title,
- a one-paragraph summary, unless you want me to draft one from the text for you to check.

The preview below has placeholders where those go. Everything else (properties, how the text is split into blocks, the calls, the approval step) is how it would run.

---

## Step 1: Check that Notion writes are allowed (reads only, no approval needed)

1. **Check the local settings file is untracked.** Run `git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"`.
   - Exit 1 ("did not match any file(s)") is the only result that lets me use its settings.
   - Exit 0 (the file is tracked by git) or any other result: I fall back to the plugin's default settings. Those mark writes as `unconfigured`, and I stop.
2. **Check `notion.write` is set up.** The plugin's shipped `host-profile.json` marks every operation `unconfigured`. A write can go ahead only if the local settings set `notion.write` to `support_status: "verified"`, with a `verified_at` date and a `workspace_id`. Otherwise I stop and tell you that Notion writes have not been set up for this installation.
3. **Find the Report database.** I look up the stored ID at `versioned_configuration.notion.databases.prod.report`. This is the repository-level database `AndreHahm / andres-cc-marketplace / prod / Report`, and I find it by its stored ID, never by its name. If no ID is stored, I stop: setting up the database (Bootstrap) only runs when you ask for it directly.
4. **Check the `repo` value.** You gave `notion.repo` = `"andres-cc-marketplace"`. The `repo` value must come from the plugin's configured `notion.repo` setting, not from a chat message. So I confirm that setting says the same thing, then confirm the Report database's `repo` field offers an option with that exact name. This read is `mcp__claude_ai_Notion__notion-fetch` on the database ID. If the setting is empty or the option does not exist, I stop and tell you. I never guess the repository or create the option.

## Step 2: Prepare the text (no approval needed)

Notion's limit for a text property or a single text block is 2,000 characters, and this plugin keeps to that limit. A 7,000-character report is too long for the `body` property, so:

- The **`body` property holds a short note only**, for example: "Full report is in the page content (N blocks, about 7,000 characters)."
- **The full text goes into the page itself, split into blocks:**
  1. `Write` saves the text to a new file in the session's temporary scratchpad folder, `wmgt-body-<timestamp>.md`. The filename never comes from the report's content, and the file is never saved inside the repository.
  2. Run `${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_split_blocks.py split "<scratchpad>/wmgt-body-<timestamp>.md" --start 0`.
     - The script returns `total` (the number of blocks) and up to ten blocks per call.
     - About 7,000 characters at 2,000 characters per block means **at least 4 blocks**. It may be 5, because the script prefers to cut at a paragraph break.
     - Everything fits in the first call, so `has_more` is false and no second call (`--start` paging) is needed.
- **Check each text property is under 2,000 characters**, counted the same way the splitter counts. This covers `title`, `summary` and the `body` note. If your summary is longer, I'll ask you to shorten it.
- **Check for sensitive content.** I scan the full text for anything that looks like a credential, a token or personal data about a third party.

## Step 3: Preview and approval (`AskUserQuestion`, required)

This is what I would show you before any write:

> **New Report: preview**
>
> | Property | Value |
> |---|---|
> | Database | `AndreHahm / andres-cc-marketplace / prod / Report` (stored ID `<prod.report id>`) |
> | `title` | `<your title, e.g. "Q<n> <year> Export Performance Report">` |
> | `summary` | `<your summary, or my draft for you to check> (<n> characters, at most 2,000)` |
> | `body` | "Full report is in the page content (<total> blocks, about 7,000 characters)." |
> | `repo` | `andres-cc-marketplace` (from `notion.repo`, confirmed as an existing option) |
> | `status` | `<initial status, e.g. draft/active>` |
> | `source` | Direct user request |
> | `authority` | `notion` |
> | `owner` | `<you>` |
> | `date` | `2026-12-01` |
> | `related-record` | none |
> | `open-items` | none, unless you want follow-ups listed |
> | `transition-id` | not set on this first write (see Step 5) |
>
> **Page content:** the full write-up in **<total> blocks** (the splitter reports the exact number; at least 4), each at most 2,000 characters.
> - Where a cut lands inside a paragraph, that paragraph reads as two paragraphs in Notion.
> - You said there are no tables or code blocks, so no split can break one. If the text does contain any, I'll say so here.
>
> **Sensitive content check:** `<"Nothing that looks like a credential, token or third-party personal data was found" / or each item found, which you need to acknowledge explicitly>`

The `AskUserQuestion` call:

```
AskUserQuestion({
  questions: [{
    question: "Create this Report in the andres-cc-marketplace prod Report database?",
    header: "Approve write",
    options: [
      { label: "Create it", description: "Create the page with these properties and the <total> blocks, then read it back." },
      { label: "Edit first", description: "Change the title, summary, status or open items before writing." },
      { label: "Cancel", description: "Write nothing." }
    ]
  }]
})
```

## Step 4: Write, after you approve

- **One call creates the page:** `mcp__claude_ai_Notion__notion-create-pages`, with the Report database as parent and the properties above.
  - The page content is all <total> blocks joined by blank lines, since they all came back in the first splitter call.
  - The page needs no `insert_content` appends. If the text had produced more than 10 blocks, each further set of 10 would be added with `mcp__claude_ai_Notion__notion-update-page`'s `insert_content` at the end of the page.
- **If a call times out or returns an unclear result,** I read the database first to see what actually landed (`notion-search` / `notion-query-data-sources`). I never repeat the create blindly.
- **If an append ever failed partway through,** I would report the page ID and the last block written, re-read the page, and resume from the next block. I would never create the page again.

## Step 5: Check what Notion saved, then record the write

1. **Read the page back** with `mcp__claude_ai_Notion__notion-fetch` on the new page ID. I confirm, in order:
   - each property matches the preview, with `repo` = `andres-cc-marketplace`;
   - the opening and closing words of each block appear in the page, one block after another;
   - the last paragraph ends with the write-up's closing sentence.

   I don't count blocks or paragraphs, because the read-back has no block structure. This check catches a missing, duplicated or out-of-order block. It does not compare the full text character by character.
2. **Record the evidence on the page.** The first write that creates a page carries no transition fields, because the page has no ID until Notion returns it. No further write to this Report is planned, so I make one small follow-up update with `mcp__claude_ai_Notion__notion-update-page`.
   - It needs no new approval, because it changes only this evidence field and not the report's content.
   - It sets `transition-id` with these values:
     - `transition_id`: a new ID
     - `operation_id`: the ID Notion returned for the call, or null
     - `affected_record`: `{system: "notion", stable_id: <new page ID>}`
     - `source_plugin`: `"workmanagement-kit"`
     - `verification_evidence`: "Read back via notion.read: properties match the preview, repo=andres-cc-marketplace, all <total> blocks' opening and closing words present in order, closing sentence present"
     - `recorded_at`: the current time in UTC
3. **Read the page once more** to confirm that update landed. Then I report the page ID and link to you.

The temporary text file stays in the scratchpad and is never copied anywhere else. I touch nothing in Linear.

---

**Please send** the full write-up, a title, and either a summary or "draft the summary". Once I have them, I'll show you the real preview, with the exact block count and the sensitive-content result, for approval.
