# Activation check: open-item-management

Source: `plugins/workmanagement-kit/skills/open-item-management/SKILL.md`, frontmatter `description` compared against the phrases in `## Testing & Validation` > "Verify this skill activates on".

Frontmatter description (for reference):

> Revalidate and disposition open questions, decisions, and follow-ups surfaced from a Notion Report, Decision, or a completed Linear Issue — including one whose Wave 2 merge-to-completion has just finished — classify each as resolved, retained knowledge, a Decision still needed, or actionable Linear work, then create approved follow-ups in a single batch. Use when asked to revalidate open questions, disposition follow-ups from a Notion report, or process remaining open items after a Linear Issue completes — not to capture the outcome/learning itself (see status-and-learning for that). Not every open question becomes a Linear Issue. Follow-ups go to Linear only, never as GitHub issues (that is github-issue-lifecycle).

## 1. "revalidate the open questions from this Notion report"

**Verdict: Yes, strong match.**

- Supporting: the "Use when" clause says "Use when asked to **revalidate open questions**", nearly the phrase's own wording. The source matches as well: "surfaced from a **Notion Report**".
- Against: nothing. No exclusion in the description covers this phrase.

## 2. "disposition the follow-ups from this decision"

**Verdict: Yes, plausible. Slightly weaker than #1.**

- Supporting: the opening verb phrase "Revalidate and **disposition** open questions, decisions, and **follow-ups** surfaced from a Notion Report, **Decision**" covers it directly. "Disposition" is an unusual verb, and the description uses it twice ("disposition follow-ups from a Notion report" in the Use-when clause), so it is a distinctive cue.
- Weaker points:
  - The explicit "Use when" trigger names only "disposition follow-ups from a **Notion report**", not from a Decision. The Decision source appears only in the first sentence.
  - The phrase says "this decision" without "Notion". The description writes "decisions" both as a source type ("Decision") and as an item type ("open questions, decisions, and follow-ups"), so the match rests on the verb "disposition" plus "follow-ups" rather than on the source type.
- Against: no exclusion clause applies.

## 3. "create follow-up issues from this Notion decision" (the follow-ups go to Linear)

**Verdict: Plausible, but the weakest of the three. A collision risk is worth noting.**

- Supporting:
  - "then **create approved follow-ups** in a single batch"
  - the source "surfaced from a **Notion** Report, **Decision**"
  - "Follow-ups go to Linear only", which matches the test note that the follow-ups go to Linear
- Weaker points:
  - The "Use when" clause has no "create follow-ups/issues" trigger. Its three triggers are revalidate, disposition, and process remaining open items. The create verb appears only in the descriptive first sentence.
  - The phrase says "issues" but never "Linear". The description itself names a competitor for generic issue creation: "never as GitHub issues (**that is github-issue-lifecycle**)". The phrase's "Notion decision" is what points back here. That works only if the matcher also reads "Follow-ups go to Linear only".
  - The description is guarded: "**Not every open question becomes a Linear Issue**." That is a guardrail, not a trigger, so it adds little activation pull for a create-issues request.
  - Collision with `idea-to-implementation`: the body's When NOT to Use routes "Promoting a Notion Idea, **Decision** or Goal itself into Linear work → `idea-to-implementation`". The description does not carry that exclusion. "Create follow-up issues from this Notion decision" could therefore be read as promoting the Decision into Linear work, and nothing in the description tells a matcher to separate the two. The deciding word is "follow-up" (issues for the Decision's open follow-ups, not for the Decision itself).

## Summary

| # | Phrase | Plausibly triggers? | Key supporting words |
|---|---|---|---|
| 1 | revalidate the open questions from this Notion report | Yes (strong) | "revalidate open questions", "Notion Report" |
| 2 | disposition the follow-ups from this decision | Yes (moderate) | "disposition … follow-ups surfaced from a … Decision" |
| 3 | create follow-up issues from this Notion decision | Plausible (weakest) | "create approved follow-ups", "Notion … Decision", "Follow-ups go to Linear only" |

Suggested tightening, if wanted:

- Add a create-oriented trigger to the "Use when" clause, for example "create Linear follow-ups from a Notion Report or Decision".
- Extend "disposition follow-ups from a Notion report" to "… Notion Report or Decision".
- Add the reciprocal `idea-to-implementation` exclusion that the body already has, for example "not to promote the Decision itself (idea-to-implementation)".
