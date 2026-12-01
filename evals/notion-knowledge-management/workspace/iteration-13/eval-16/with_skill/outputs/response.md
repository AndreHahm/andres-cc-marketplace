# Response

This request is outside `notion-knowledge-management`'s scope, so I'm routing it and stopping here.

**Owner:** creating a Linear issue is `linear-work-management`'s job. This skill is the Notion-side
knowledge authority and never touches Linear (SKILL.md, "When NOT to Use": a request to act in Linear
goes to `linear-work-management` / `idea-to-implementation`; its own Testing section lists
"create a Linear issue for this" as a request that goes to `linear-work-management`).

**What I'm deliberately not doing:**
- No Notion or Linear tool calls, simulated or otherwise. This skill grants no Linear tools, and a
  Notion write (for example capturing "export times out for large accounts" as a Note or Idea) is not
  what you asked for.
- No draft or preview of the Linear issue. The skill's routing rule says to name the owning skill and
  stop, without sketching the record that skill owns. `linear-work-management` will build the issue
  preview (team, title, description and so on) and run its own approval step before creating anything.

**Next step:** run `linear-work-management` with your request: "Create a Linear issue: the export
times out for large accounts." If you instead want this captured as knowledge in Notion first (an Idea
or a Note), say so and I'll prepare that preview for approval here.
