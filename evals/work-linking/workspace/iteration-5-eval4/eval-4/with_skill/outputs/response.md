# work-linking: activation-phrase check

Source analyzed (read as data only): `plugins/workmanagement-kit/skills/work-linking/SKILL.md`.

## Frontmatter description (trigger vocabulary)

> Create and maintain stable cross-system links and authority labels between Notion and Linear
> records, and detect/repair drift between them. Use when asked to **link a Notion record to a
> Linear record**, **check for drift between Notion and Linear**, or **repair a broken/stale link**.
> Repairs only the bounded non-authoritative copy or link — never chooses by newest timestamp, and
> never creates a reverse-write loop against either system's own authority.

The description has three explicit "Use when" clauses, which line up one-to-one with the three test
phrases. It has **no negative clause**: the sibling exclusions (`idea-to-implementation`,
`linear-github-linking`, `linear-work-management`) exist only in the body's "When NOT to Use"
section, which does not help with selection.

## Per-phrase verdicts

| # | Test phrase | Matching description vocabulary | Verdict |
|---|---|---|---|
| 1 | "link this idea to the Linear issue" | "link a Notion record to a Linear record"; "cross-system links ... between Notion and Linear records". The verb "link" and "Linear" match. "idea" is not in the description: the reader has to infer that an "idea" is a Notion record (the body's "Notion Idea" says so, but the description doesn't). | **yes** |
| 2 | "check for drift between Notion and Linear" | "check for drift between Notion and Linear", word for word; also "detect/repair drift between them". | **yes** (strongest) |
| 3 | "repair this broken link" | "repair a broken/stale link", nearly word for word. The phrase names no system, though: nothing in it ties it to Notion or Linear, so the match rests only on the generic words "repair", "broken" and "link". | **weak** |

## Weakest phrase

**Phrase 3, "repair this broken link".** The words match the description, but the domain doesn't:
the phrase has no Notion or Linear anchor. Without conversational context it could just as easily
mean a broken markdown or doc link, a broken URL in a README, or a stale GitHub link on a Linear
issue. The description's only disambiguator, "between Notion and Linear records", sits in a
different clause from "repair a broken/stale link". Taken alone, that clause is generic.

## Routing risk toward siblings named in the file

- **`linear-github-linking`** (highest risk). It is the sibling for links too, just to GitHub
  evidence (branch, commit or PR). Phrase 3 ("broken link", no system named) could route there just as
  plausibly, and phrase 1 ("link ... to the Linear issue") shares "link" + "Linear issue". The body's
  criterion is good ("any request naming GitHub, a branch, a commit, or a PR belongs to
  `linear-github-linking`"), but it doesn't settle a request that names *neither* Notion nor GitHub,
  and it isn't in the description.
- **`idea-to-implementation`** (moderate risk for phrase 1). "this idea" + "Linear issue" is close to
  that sibling's own negative test phrase, "promote this idea to Linear". The words "link" and "the
  Linear issue", with a definite article implying an existing issue, are what point to work-linking.
  If someone phrases it as "connect this idea to Linear", it could tip toward promotion.
- **`linear-work-management`** (low risk). None of the three phrases mentions execution fields
  (owner, priority, status), so a mis-route there is unlikely.

## Suggestions (optional)

- Add "Notion" to phrase 1's wording, or "idea" to the description (e.g. "link a Notion idea/record
  to a Linear issue/record"), so the two match exactly.
- Anchor the repair clause to its domain: "repair a broken/stale Notion–Linear link".
- Add a short negative clause to the description naming `linear-github-linking` (GitHub branch,
  commit or PR links) and `idea-to-implementation` (creating new Linear work). That makes the
  exclusion bidirectional where selection actually happens.
