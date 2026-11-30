# status-and-learning: activation phrases checked against the frontmatter description

Source: `plugins/workmanagement-kit/skills/status-and-learning/SKILL.md`, `## Testing & Validation` > "Verify this skill activates on".

Frontmatter description (verbatim):

> Produce a dated, explicitly non-live Linear-to-Notion progress summary, or capture an
> outcome/learning after work completes. Use when asked to summarize progress to Notion, report
> portfolio status, or capture what was learned from a completed piece of work — not to disposition
> open follow-up items (see open-item-management for that). Never runs automatically or
> continuously — every summary is a deliberate, approved snapshot, not a live sync.

## Per-phrase verdicts

### 1. "summarize progress on this project to Notion": YES, strong

- Supporting words: "Use when asked to **summarize progress to Notion**". The phrase matches this
  trigger almost word for word, with only "on this project" added. "Linear-to-Notion **progress
  summary**" supports it as well.
- Failing words: none. "Notion" plus "summarize progress" is distinctive, and the exclusion ("not to
  disposition open follow-up items") does not apply.
- Residual risk: low. A Notion-writing skill such as `notion-knowledge-management` could also match
  on "Notion", but this description names the exact verb phrase.

### 2. "capture what we learned from this": YES, plausible to strong

- Supporting words: "**capture what was learned** from a completed piece of work". The phrase is
  the same apart from the pronoun ("we learned" for "was learned"). "capture an
  outcome/**learning** after work completes" supports it as well.
- Weakly supported part: the description requires "a **completed** piece of work" and "after work
  completes". "From this" does not say the work is complete, and the phrase names neither Linear
  nor Notion. Activation relies on the conversation context showing completed work.
- Residual risk: moderate. The skill body's own "When NOT to Use" sends a standalone knowledge
  capture with no completed Linear work to `notion-knowledge-management`. A generic "capture"
  request could go there if that skill's description also mentions capture. The lexical match to
  this description is still the closest.

### 3. "capture this outcome": YES, but the weakest of the three

- Supporting words: "**capture an outcome**/learning after work completes". Both the verb
  ("capture") and the object ("outcome") appear.
- Failing words: the phrase has only three words. It does not mention Notion, Linear, progress,
  learning or completion. The description's qualifier "after work completes" can only be inferred
  from context.
- Residual risk: highest of the three. "Capture" is a generic knowledge-capture verb, so
  `notion-knowledge-management` (or any capture/notes skill) competes for it. The only token that
  distinguishes this description is "outcome". This phrase is plausible, but in a context with no
  sign of completed work it is the one most likely to misroute.

## Summary

| # | Phrase | Plausibly triggers? | Key description words |
|---|---|---|---|
| 1 | "summarize progress on this project to Notion" | Yes, strong | "summarize progress to Notion", "progress summary" |
| 2 | "capture what we learned from this" | Yes, plausible to strong | "capture what was learned from a completed piece of work", "outcome/learning" |
| 3 | "capture this outcome" | Yes, weak to moderate | "capture an outcome/learning after work completes" |

All three phrases have direct lexical support in the description. Phrase 1 is close to verbatim.
Phrases 2 and 3 rely on the completed-work qualifier, which the phrases themselves never state.
Phrase 3 depends only on the word "outcome" and is the most likely to lose to a generic
Notion capture skill.

Optional fix: the description could add trigger words for these short forms, for example "capture
this outcome" or "what did we learn". This is a suggestion only, and nothing here requires it.
