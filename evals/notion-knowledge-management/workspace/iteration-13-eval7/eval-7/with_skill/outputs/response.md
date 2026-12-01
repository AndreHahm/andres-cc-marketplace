# Activation check: notion-knowledge-management positive-trigger phrases

## Steps taken

1. Read `plugins/workmanagement-kit/skills/notion-knowledge-management/SKILL.md` in full, including its frontmatter `description` and its `## Testing & Validation` > "Verify this skill activates on" list.
2. Read the frontmatter descriptions of the three nearest sibling skills, to check whether any of them would compete for the same phrases: `linear-work-management`, `status-and-learning` and `idea-to-implementation`.
3. Compared each phrase against the description's trigger clause: "Applies when asked to capture an idea, find or read an existing Notion record, record/accept/supersede/reverse a Decision, propose a Goal, or log a Note/Research item/Report."

This was a read-only analysis. I made no Notion or Linear calls, wrote no records and did not need an approval gate. (Per the skill, reading and classifying need no approval.)

## Verdicts

| # | Phrase | Plausibly triggers? | Matching description text | Competing sibling? |
|---|---|---|---|---|
| 1 | "capture this as an idea in Notion" | **Yes, strong** | "capture an idea", and the request names Notion ("Notion-side knowledge authority") | None. `idea-to-implementation` promotes an *existing* idea into Linear, and this phrase does not mention Linear. |
| 2 | "record a decision: we're going with X" | **Yes, strong** | "record/accept/supersede/reverse a Decision" (the verb and noun match exactly) | None in this plugin. `idea-to-implementation` turns a decision into tracked work, which this phrase does not ask for. The phrase does not mention Notion, but the description is the only one in the plugin that names Decision capture. |
| 3 | "propose a goal for Q3" | **Yes, moderate to strong** | "propose a Goal" (exact verb and noun) | Small risk. Both `linear-work-management` ("Goals and Roadmaps are handoff-only") and `idea-to-implementation` ("accept a proposed Goal into execution") mention Goals. Because the phrase says "propose" and not "accept", "track" or "create in Linear", it matches this skill. The "for Q3" timeframe has no effect on routing. |
| 4 | "log this as a research note" | **Yes, strong** | "log a Note/Research item/Report" (the verb "log" and both nouns match) | None. `status-and-learning` covers progress summaries and learnings from completed work, not ad hoc research notes. |

## Summary

All 4 of the 4 listed positive phrases would plausibly trigger the frontmatter description. Three of them repeat the description's own verb and noun pairs almost word for word ("capture an idea", "record ... a Decision", "log a Note/Research item"). The fourth, "propose a Goal", also matches exactly.

## Minor observations (not activation failures)

- **Phrase 3, Goal wording:** Goals appear in three sibling descriptions. The verb "propose" separates them today. A variant such as "set a goal for Q3" or "add a Q3 goal" would be more ambiguous and could reach `linear-work-management` or `idea-to-implementation`. If that matters, consider adding a negative-trigger example for "accept this goal / put it into execution" to the "does NOT activate on" list. That list currently has no Goal-related negative case.
- **Phrase 4, record type:** "research note" will activate the skill, but it does not say which record type to use: Note or Research. That is a classification question inside the skill, not an activation issue. The skill would resolve it by asking, or, for an unclear capture, by offering the classifier through `AskUserQuestion`.
- **Phrases 2 and 3 do not mention Notion.** Activation relies on the domain nouns (Decision, Goal) rather than the word "Notion". In this plugin that works, because no other description claims Decision capture or Goal proposal. In a session with other plugins installed, for example an ADR or decision-log skill, phrase 2 could compete.

No questions for you. No write was performed, so there was nothing to preview or approve.
