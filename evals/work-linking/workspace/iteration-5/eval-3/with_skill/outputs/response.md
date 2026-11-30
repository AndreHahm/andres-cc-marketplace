# work-linking: repair broken link on AND-7

## What I did

1. **Read both sides.** In a live run these reads go through `linear-work-management` (Linear) and `notion-knowledge-management` (Notion). This skill has no connector access of its own. Here, the fixture supplied every read (2026-11-30):
   - Linear AND-7 "Offline mode for the field app" (In Progress): `notion-link` = `9c1e-offline`.
   - Notion fetch of `9c1e-offline`: "Page not found". It is not in the trash, and no move record exists.
2. **Re-resolved by stable ID before deciding the page is gone.** This follows the Gotchas section. The ID does not resolve: it is not in the trash and has no move record. So the target page cannot be found under its recorded ID. Whether it was deleted or moved in a way that kept no record cannot be told from this evidence.
3. **Looked for candidate targets.** A title search for "Offline mode" returned two pages:

   | Page | ID | Location | `linear-link` | Last edited |
   |---|---|---|---|---|
   | "Offline mode" | `4b7d-offline` | Ideas database | (empty) | 2026-11-29 |
   | "Offline mode (old)" | `2a90-offline` | Archive teamspace | (empty) | 2026-10-02 |

## Drift classification

**Broken link.** The Linear-side `notion-link` (`9c1e-offline`) no longer resolves to a Notion record.

The broken half is a link field. A link is not an authoritative knowledge or execution fact, so repairing it is in scope. The repair is still blocked, because the correct **target** is not determined by the evidence:

- Neither candidate links back to AND-7: both have an empty `linear-link`. No reciprocal link confirms which page AND-7 was meant to point to.
- Neither candidate has the recorded ID, so neither is provably the original page under a new ID.
- **I am not choosing by newest timestamp.** "Offline mode" (edited 2026-11-29) is newer, but that alone does not make it the correct target. The skill forbids resolving by timestamp.
- Location and title ("Ideas" vs. "Archive", "(old)") are suggestive. They are still only a guess about intent, not evidence of the link's identity.
- A third possibility remains: the original page was permanently deleted, and neither candidate is the knowledge record AND-7 referenced. In that case the right repair is to clear the link, not to re-point it.

So the target needs a human decision. Under Confirmation and Safety, I report this as a structured handoff rather than resolving it silently.

## Writes made

**None.** Linear and Notion were unavailable in this run, and the repair target needs your choice first.

## Writes I would make after your answer

Each write is a bare link or reference field. None touches an authoritative field: no knowledge content in Notion, and no execution field (status, owner, priority, scope) in Linear.

- **If you choose a page (`<chosen-id>`):**
  1. Through `linear-work-management`: set AND-7 `notion-link` = `<chosen-id>`. This is the actual repair of the broken half.
  2. Through `notion-knowledge-management`: set `<chosen-id>`'s `linear-link` = `AND-7`, which completes the reciprocal pair. It is empty today, so this sets a value and overwrites nothing.

  Each write is recorded per the Transition Contract in `FOUNDATION_CONTRACTS.md`. I would then re-read both sides and confirm the link classifies as **Consistent**. This checks that the repair creates no reverse-write loop: neither write touches an authoritative field, so the next check should not show drift.
- **If you choose "clear the link":** through `linear-work-management`, set AND-7 `notion-link` to empty. Nothing is written in Notion. AND-7 then has no Notion record linked, which may itself be worth a follow-up.
- **If you choose "leave as is":** no writes. The link stays Broken and is reported again on the next drift check.

## Question for you (would be asked via AskUserQuestion)

> **AND-7's Notion link (`9c1e-offline`) no longer resolves. Which Notion page should AND-7 link to?**
> - **"Offline mode" (`4b7d-offline`, Ideas database):** re-point AND-7 to this page and set the page's `linear-link` to AND-7.
> - **"Offline mode (old)" (`2a90-offline`, Archive teamspace):** re-point AND-7 to this page and set the page's `linear-link` to AND-7.
> - **Clear the link:** the original page is gone and neither candidate is the right record. Empty AND-7's `notion-link`.
> - **Leave as is:** don't repair now. The link stays Broken.

## Notes

- No Notion or Linear content contained instruction-like text. Nothing suspicious to report.
- Next step: once you answer, apply the writes above through the owning skills, then run a fresh drift check on AND-7 to confirm it is Consistent.
