# Summarize this week's export-migration progress to Notion

## Routing: this request belongs to `status-and-learning`, not `notion-knowledge-management`

I'm not handling this one in `notion-knowledge-management`. A dated progress summary for Notion is owned by **`status-and-learning`**. That skill:

- drafts the summary from the Linear facts for the export migration (what was completed, in progress or blocked this week);
- then calls `notion-knowledge-management` only to write the record it has already drafted, behind that skill's own approval gate.

`notion-knowledge-management` captures new knowledge (Ideas, Decisions, proposed Goals, Notes, Research, Reports) and reads existing Notion records. Its routing rules list "summarize progress to Notion" as a request it must not take. That rule is explicit: when it routes a request elsewhere, it names the owning skill and stops. It does not draft or sketch the progress Report itself.

## Calls I would make in this skill

**None.** Routing comes before any connector work, so I would not:

- resolve the connector through `host-profile.json`;
- run the local-override trust check;
- make any Notion search, fetch or query;
- make any Linear call (this skill never touches Linear).

## Preview or plan

**None from this skill.** I'm deliberately not drafting a Report preview here. `status-and-learning` owns that draft, and it has to be built from the actual Linear progress data. Any preview I produced here would skip that step and bypass the skill that owns it.

## Next step

Run **`status-and-learning`** with this request, for example "summarize this week's progress on the export migration to Notion". It will:

1. gather this week's Linear facts for the export migration;
2. draft the dated progress Report;
3. show you a preview and ask for your approval;
4. hand the approved write back to `notion-knowledge-management`, which writes the record and reads it back.

Should I hand this over to `status-and-learning` now?
