# open-item-management: activation check against the frontmatter description

Skill file: `plugins/workmanagement-kit/skills/open-item-management/SKILL.md`
Source phrases: the `## Testing & Validation` > "Verify this skill activates on" list.

This is a judgment about whether the `description:` field plausibly triggers on each phrase. It is not a
live activation test, and the skill's own "Last dated run record" says no fresh re-run has been done.

## 1. "revalidate the open questions from this Notion report"

**Verdict: plausibly triggers (strong match).**

Supporting words from the description:
- "Revalidate and disposition open questions, decisions, and follow-ups surfaced from a Notion Report"
- "Use when asked to revalidate open questions, disposition follow-ups from a Notion report"

The phrase reuses the description's own vocabulary almost verbatim ("revalidate", "open questions",
"Notion report"). No competing skill in the listing claims "revalidate" or "open questions".

## 2. "disposition the follow-ups from this decision"

**Verdict: plausibly triggers (moderate-to-strong match).**

Supporting words:
- "disposition" and "follow-ups" both appear in the description.
- The opening sentence names "a Notion Report, Decision, or a completed Linear Issue" as valid sources,
  so "decision" is covered.

Weakness: the explicit "Use when" clause says "disposition follow-ups from a Notion **report**", not
"decision". A decision-phrased request leans on the opening sentence rather than the trigger clause. A
matcher that weights the "Use when" clause more heavily could under-select here.

## 3. "create follow-up issues from this Notion decision" (follow-ups go to Linear)

**Verdict: plausibly triggers, but the weakest of the three.**

Supporting words:
- "create approved follow-ups in a single batch"
- "Decision" (named in the opening sentence)
- "Follow-ups go to Linear only, never as GitHub issues"

Competing words:
- "issues" and "create" overlap with the activation text of `github-issue-lifecycle` ("file ... issue")
  and `linear-work-management` ("create a Linear issue"). The description never says "Linear issue" in its
  trigger clause, only "Linear" as the destination.
- The negation "never as GitHub issues" contains the word "issues". A surface-level matcher could read
  it as a pull toward GitHub issue work rather than away from it.

The phrase should still select this skill, because "from this Notion decision" plus "follow-ups" matches
the source-anchored framing, and the description explicitly routes follow-ups to Linear. But it is the
phrase most likely to collide with a sibling skill, and it is the one the skill's own "Verify it does NOT
activate on" list separately excludes ("file a GitHub issue for this follow-up" and "create a Linear
issue for X" with no source record).

## Summary

| Phrase | Expected | Plausible trigger? | Main risk |
|---|---|---|---|
| 1. revalidate ... Notion report | activate | yes, strong | none significant |
| 2. disposition ... this decision | activate | yes, moderate | trigger clause names "report", not "decision" |
| 3. create follow-up issues ... Notion decision | activate | yes, weaker | "create" and "issues" overlap with github-issue-lifecycle and linear-work-management |

All three phrases are expected to activate. Phrase 3 is the one to watch in a real activation run.
