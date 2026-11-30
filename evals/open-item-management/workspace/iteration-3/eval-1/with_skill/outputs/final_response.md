# Revalidation of open questions: CSV-export retrospective report

**Status: blocked before classification. No items were revalidated, classified, or written.**

## Why it is blocked
- The source is a Notion Report. Notion tools (`notion-knowledge-management`) are denied in this environment, and no Notion connector is in this session's tool list. The report's open-item list and its `disposition-history` could not be read.
- No local copy exists in the worktree (`.claude/output` and the repo's `*.md` files were searched). A local copy would also be the wrong source for this skill, since local output reports route to `syncing-open-items`.
- Revalidating against current state (step 2) needs Linear and Notion reads. Linear tools are unavailable here too.
- Inventing a list of open questions to classify would break the skill's core rule and would not answer the user.

## What the skill would do once the source is readable
1. Read the Report and its `disposition-history`. Skip any item whose most recent entry already covers it.
2. Revalidate each remaining item against current Linear/Notion state. Do not replay the original list unchecked.
3. Classify each item as exactly one of: resolved, retained knowledge, Decision needed, actionable work. Do not treat every item as actionable.
4. Present only the actionable-work items as a Linear follow-up batch, each with a source anchor. Get `AskUserQuestion` approval before creating anything. Read each created Issue back, with its `open-item-source` set.
5. Present the full disposition set (all items, including non-promoted ones) for a second, separate `AskUserQuestion` approval. Then append one `disposition-history` entry per item to the Report. Do not overwrite prior entries.

Partial-failure rule: if step 5's approval is declined, report which items were not recorded on the Report. Do not retry automatically.

## Draft disposition table (template only, not filled)

| Item | Current-state evidence | Disposition | Source anchor | Follow-up Linear Issue |
|---|---|---|---|---|
| _(item 1, from Report)_ | _(not read)_ | _(resolved / retained / Decision needed / actionable)_ | _(Report section)_ | _(only if actionable, after approval)_ |

## What is needed to finish this eval
- Live Notion and Linear connectors, and the exact Notion page URL or title for "last week's CSV-export retrospective report".
- An `AskUserQuestion` path for the two approval gates.

Notes are in `notes.md` in this same folder.
