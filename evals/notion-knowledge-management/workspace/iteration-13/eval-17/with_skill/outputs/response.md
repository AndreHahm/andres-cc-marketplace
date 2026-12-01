# Promote "add a --dry-run flag to the bulk exporter" to Linear

`notion-knowledge-management` does not handle this request.

Promoting a captured Idea into Linear belongs to **`idea-to-implementation`**. That skill has its own approval gate, and `linear-work-management` owns all Linear state. `notion-knowledge-management` only handles Notion-side knowledge: Ideas, Decisions, proposed Goals, Notes, Research, Reports and Outcome/Learning records. It never touches Linear. Its own rules also say it must never create Linear work from a captured Idea on its own.

## What I would do in this skill

Nothing. The skill's routing rule says to name the owning skill and stop. So in this simulation:

- **Notion calls:** none. I would not search for or fetch the Idea record, because finding it is part of `idea-to-implementation`'s flow.
- **Linear calls:** none. This skill has no Linear tools and no right to use them.
- **Preview:** none. The rule forbids drafting or sketching the record that the owning skill creates, here a Linear issue. That skill builds its own preview.
- **Approval question:** none. This skill writes nothing, so there is nothing to approve.

## Next step

Run **`idea-to-implementation`** with the same request: "promote the 'add a --dry-run flag to the bulk exporter' idea to Linear". It will find the Idea in Notion, build the Linear issue, show you a preview, and ask for your approval before it writes anything.
