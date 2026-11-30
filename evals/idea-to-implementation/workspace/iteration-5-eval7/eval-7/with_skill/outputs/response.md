# idea-to-implementation: activation check against frontmatter description

Source read: `C:\Dev\Repos\andres-cc-marketplace\.claude\worktrees\workmanagement-kit-full-pipeline\plugins\workmanagement-kit\skills\idea-to-implementation\SKILL.md` (only file read).

Frontmatter description vocabulary relevant to activation:
- "promote accepted Notion knowledge (an Idea, an accepted Decision, a proposed Goal) into a linked Linear ... hierarchy"
- "Use when asked to promote an idea to Linear"
- "turn a decision into tracked work"
- "accept a proposed Goal into execution"
- "create a Linear issue explicitly based on a named Notion source"

## Per-phrase verdicts

| # | Phrase | Matching description vocabulary | Verdict |
|---|---|---|---|
| 1 | "promote this idea to Linear" | "promote an idea to Linear" (exact core wording; "this" vs "an") | yes |
| 2 | "turn this decision into tracked work" | "turn a decision into tracked work" (exact core wording; "this" vs "a") | yes |
| 3 | "accept this proposed goal into execution" | "accept a proposed Goal into execution" (exact core wording; "this" vs "a") | yes |
| 4 | "create a Linear issue based on/from this idea" | "create a Linear issue explicitly based on a named Notion source" (shares "create a Linear issue" and "based on"; no "from this idea" or "named source" wording in the query) | weak |

Notes per phrase:
- Phrases 1-3 match the description's own worked verbs and objects almost verbatim, so the trigger is deterministic on vocabulary alone.
- Phrase 4 is the weakest. "create a Linear issue" is the generic phrasing of `linear-work-management`'s territory, and the only thing separating it from that skill is the qualifier "explicitly based on a named Notion source." The query names "this idea" (a deictic reference, not a named source), and it lacks the word "explicitly." A matcher reading the description would plausibly fire on it, but it is the phrase most likely to tip toward a generic Linear-issue skill.

## Weakest phrase

"create a Linear issue based on/from this idea" (verdict: weak). Its distinguishing signal rests on "explicitly" and "named Notion source", neither of which the query carries.

## Routing risk toward sibling skills

- **linear-work-management** (the main risk): the SKILL.md's own negative case "create a Linear issue for this" (no Notion source) routes there, and phrase 4 shares the generic "create a Linear issue" head. Activation for phrase 4 depends on the Notion-source qualifier, so a query that does not clearly name a Notion record may route to linear-work-management instead.
- **open-item-management**: the description's own "Not the open questions or follow-ups a Report or Decision leaves (open-item-management)" clause covers the decision-follow-up overlap. The overlap that matters is "turn a decision into tracked work" (phrase 2), where a decision's follow-ups could be read as tracked work. The description clause is the only guard there.
- **work-linking, notion-knowledge-management**: named in the body's "When NOT to Use" but absent from the frontmatter description, so the description provides no routing guard against them. They are not in the Testing & Validation trigger list, so they are outside this check's scope.
