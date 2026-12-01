# idea-to-implementation: trigger-phrase check against frontmatter `description`

Source: `plugins/workmanagement-kit/skills/idea-to-implementation/SKILL.md` (worktree copy), `## Testing & Validation`.

Key description wording:
- "Deliberately promote accepted Notion knowledge (an Idea, an accepted Decision, a proposed Goal) into a linked Linear Project/Milestone/Issue hierarchy"
- "Use when asked to promote an idea to Linear, turn a decision into tracked work, accept a proposed Goal into execution, or create a Linear issue explicitly based on a named Notion source."
- "Not the open questions or follow-ups a Report or Decision leaves (open-item-management)."

## Positive phrases ("Verify this skill activates on")

| Phrase | Verdict | Reasoning |
|---|---|---|
| "promote this idea to Linear" | strong | Near-verbatim match for the trigger clause "promote an idea to Linear". |
| "turn this decision into tracked work" | strong | Verbatim match for "turn a decision into tracked work". |
| "accept this proposed goal into execution" | strong | Verbatim match (case aside) for "accept a proposed Goal into execution". |
| "create a Linear issue based on/from this idea" | plausible | Matches "create a Linear issue explicitly based on a named Notion source", and the opening sentence lists "an Idea" as Notion knowledge. The phrase does not name Notion, though, so the match relies on reading "idea" as a Notion Idea. |

## Negative phrases ("Verify it does NOT activate on")

| Phrase | Avoided? | Reasoning |
|---|---|---|
| "create a Linear issue for this" → `linear-work-management` | plausibly avoided | The only issue-creation trigger requires "explicitly based on a named Notion source", and this phrase names no source. The description has no explicit exclusion pointing to `linear-work-management`, so the avoidance rests on that qualifier alone. |
| "capture this as an idea" → `notion-knowledge-management` | plausibly avoided | The description is about promoting existing Notion knowledge into Linear, and has no capture or authoring wording. There is no explicit exclusion naming `notion-knowledge-management`, but nothing in the description pulls toward this phrase either. |
| "link this idea to the Linear issue it became" → `work-linking` | weakly avoided (at risk) | The phrase shares "idea" and "Linear issue" with the trigger vocabulary. The description has no "already-promoted" or `work-linking` exclusion; that distinction lives only in the body's When NOT to Use section, so the description itself does little to steer this away. |
| "disposition the follow-ups from this decision" → `open-item-management` | avoided | Directly covered by "Not the open questions or follow-ups a Report or Decision leaves (open-item-management)". |
| "create follow-up issues from this Notion decision" → `open-item-management` | plausibly avoided (some tension) | The explicit "follow-ups a ... Decision leaves (open-item-management)" exclusion covers it. But "create ... issues from this Notion decision" also resembles the positive clause "create a Linear issue explicitly based on a named Notion source", so selection depends on the model weighting the word "follow-up" correctly. |

## Summary

- Positive: 3 strong and 1 plausible. None are weak or no.
- Negative: 1 clearly avoided, 3 plausibly avoided, and 1 at risk (the `work-linking` phrase, which has no exclusion in the description).

4/4 positive phrases plausibly trigger
