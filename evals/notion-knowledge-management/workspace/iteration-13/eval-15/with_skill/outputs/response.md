# Capturing what we learned from the export migration project

## This request belongs to `status-and-learning`

This skill (`notion-knowledge-management`) does not handle this request. Its "When NOT to Use" section
names this exact kind of request: "capture what we learned from this" or "capture this outcome" goes to
**`status-and-learning`**.

Here is why the split exists:

- **`status-and-learning`** drafts the Outcome/Learning content. It reads the finished project's facts
  from Linear first (what was completed, what was decided, what changed), so the learning rests on real
  records and not on memory.
- **`notion-knowledge-management`** only carries out the Notion write afterwards. `status-and-learning`
  calls it once the content is drafted. The write still goes through its preview, the live
  `AskUserQuestion` approval, the read-back and the recorded transition.

The skill says: "When routing, name the owning skill and stop. Do not draft or sketch a preview of the
record that skill owns." So I have not drafted an Outcome/Learning record, I have not shown a Notion
property preview, and I have not planned any Notion calls for it. A preview made here would skip
`status-and-learning`'s step of pulling the export migration project's facts from Linear.

## Calls made (simulated)

**No Notion or Linear tool calls were made, or would be made, by this skill for this request.** Routing
needs no connector read or write and no approval gate.

## Next step

Run **`status-and-learning`** with this request: "capture what we learned from finishing the export
migration project". That skill will:

1. read the project's completion facts from Linear,
2. draft the Outcome/Learning content and show it to you, and
3. hand the approved draft to `notion-knowledge-management` for the Notion write. That write gets its own
   preview, approval through `AskUserQuestion`, and read-back.
