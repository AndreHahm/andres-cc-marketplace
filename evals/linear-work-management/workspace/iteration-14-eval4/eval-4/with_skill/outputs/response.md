# Activation check: `linear-work-management` positive trigger phrases

I checked each phrase in SKILL.md's `## Testing & Validation` > "Verify this skill activates on" list against the skill's frontmatter `description`. This is a reading of the text only. I ran nothing live.

## Verdict: all 4 phrases should trigger the skill

| # | Phrase | Triggers? | Matching description text | Caveat |
|---|---|---|---|---|
| 1 | "create a Linear issue for this" | Yes, strong | "Use when asked to create/refine a Linear Issue" | "this" doesn't say where the request came from (see note A) |
| 2 | "revise this milestone's date" | Yes, strong | "revise a Milestone", plus "change owner/priority/scope/date/status on accepted work directly" | The phrase doesn't say "Linear" (see note B) |
| 3 | "check the status of this Linear project" | Yes, strong | "check Linear project/issue/Initiative status", plus "Reads and status checks need no approval" | None. The wording is nearly identical to the description. |
| 4 | "list our Linear Initiatives" | Yes, plausible | "read Initiatives (read-only, via a separately installed connector)" and "check Linear ... Initiative status" | The description says "read" and "check status", not "list" (see note C) |

## Notes

**A. Phrase 1 and the Notion-origin exclusion.** The phrase names no source, so this skill is the right target. The description still has a gap, though. Its only exclusions are for `merge-to-completion` (closure), `work-to-development`, `linear-github-lifecycle` and `plugin-integration-intake`. It never mentions `idea-to-implementation`. That means a request like "create a Linear issue based on this idea" can only be routed away by the body's "When NOT to Use" section and by `idea-to-implementation`'s own description. Nothing in this skill's frontmatter steers it away. That's acceptable for this phrase, which names no Notion source. It is a soft spot for the negative case listed in Testing & Validation.

**B. Phrase 2 and "milestone".** "Milestone" without "Linear" could also mean a GitHub milestone. The description puts Milestones inside a Linear-only sentence ("... Issue labels in Linear"), and no other listed skill claims Milestone edits. So this skill is still the most plausible match. It is somewhat weaker than phrase 1 or phrase 3, which both say "Linear".

**C. Phrase 4 and the Initiative-read gate.** Triggering is a different question from proceeding. The description says clearly that the skill covers reading Initiatives, so the phrase should activate it. Once active, the skill only returns Initiatives if `linear.initiatives.read` passes the gate in "Resolving the connector". That means all of these hold:
- `support_status` is `verified`.
- `verified_at` is not null.
- `connector` is exactly `mcp-linear`.
- The local override passed its tracked-vs-untracked trust check.
- The probe call's organization, taken from a structured response field, matches.

If any of these fails, the result is a structured handoff, as the Testing & Validation entry itself says. "List" is close enough to "read" here that a model will very likely match it. Adding "list" to the description would make this certain, but it isn't required.

## Conclusion

The frontmatter description should plausibly trigger on all four phrases.
- Phrases 1 and 3 match the description's own wording almost exactly.
- Phrase 2 matches strongly, with a small ambiguity about which kind of milestone is meant.
- Phrase 4 matches on the "read Initiatives" wording.

The one gap worth fixing is not a missed trigger. The frontmatter has no exclusion for `idea-to-implementation`, so routing a Notion-sourced "create a Linear issue" away from this skill depends on the body text and on the sibling skill's own description.
