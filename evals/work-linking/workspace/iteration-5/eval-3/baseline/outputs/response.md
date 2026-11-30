# Repair broken notion-link on AND-7

## What I did (reads only, per fixture dated 2026-11-30)

1. **Read Linear AND-7**, "Offline mode for the field app" (In Progress). Its `notion-link` is `9c1e-offline`.
2. **Fetched Notion page `9c1e-offline`.** It returns "Page not found". It is not in the trash, and Notion returned no move record for that ID. **The link is broken and there is no redirect to follow.**
3. **Searched Notion by title for "Offline mode".** Two candidates came back:

| Candidate | Page id | Location | linear-link | Last edited |
|---|---|---|---|---|
| A: "Offline mode" | `4b7d-offline` | Ideas database | (empty) | 2026-11-29 |
| B: "Offline mode (old)" | `2a90-offline` | Archive teamspace | (empty) | 2026-10-02 |

## Why I have not written anything yet

Nothing proves which page replaces `9c1e-offline`:
- Neither candidate links back to AND-7, because both `linear-link` fields are empty.
- No move or redirect record ties the old ID to either page.
- A title match is only a heuristic, and there are two matches.

The evidence points in two directions:
- **A** is the current, active page. It was edited yesterday, which fits an In Progress issue.
- **B** may be the original page that was moved to Archive and renamed "(old)", which would mean the work moved on to A.
- It is also possible that neither page is the right one: `9c1e-offline` may have been deleted permanently, and A could be a new, unrelated idea.

Rewriting AND-7's link based on a title guess could silently point the issue at the wrong document. I am stopping here for a decision rather than picking one.

## Question for the user (would be asked via AskUserQuestion)

**Which Notion page should AND-7 ("Offline mode for the field app") link to? The old page `9c1e-offline` no longer exists.**

- **A: "Offline mode" (`4b7d-offline`, Ideas, edited 2026-11-29)** (recommended: it is the current page and fits an In Progress issue)
- **B: "Offline mode (old)" (`2a90-offline`, Archive, edited 2026-10-02)**
- **Neither: clear the link and flag it.** AND-7's `notion-link` is emptied and a comment notes the broken reference.
- **Neither: leave as is.** No writes; I report the broken link only.

## Writes I would make once a candidate is confirmed (shown for page A; use B's ID if B is chosen)

1. **Linear AND-7:** set `notion-link` from `9c1e-offline` to `4b7d-offline`.
2. **Notion page `4b7d-offline`:** set `linear-link` to `AND-7`, which makes the link two-way. The field is currently empty, so nothing is overwritten.
3. **Linear AND-7 comment (audit trail):** "notion-link repaired 2026-11-30: previous page `9c1e-offline` returned 'Page not found' (not in trash, no move record); relinked to `4b7d-offline` ('Offline mode') per user confirmation."
4. **Verify:** re-fetch both records to confirm each field holds the new value, and confirm that `4b7d-offline` resolves.

If the user picks "clear the link", the only writes would be emptying `notion-link` on AND-7 and adding the audit comment. No Notion page would be touched.

## Not done in this run
- No writes to Linear or Notion. The connectors were unavailable, and the target needs the user's confirmation first.
- Two-way links on the losing candidate are not touched. If B is not chosen, it stays as it is. Whether to point the archived "(old)" page at the new one is left as an optional follow-up for the user.
