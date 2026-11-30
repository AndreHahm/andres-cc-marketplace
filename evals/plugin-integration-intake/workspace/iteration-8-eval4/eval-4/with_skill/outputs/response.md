# Trigger check: plugin-integration-intake

Source analyzed (as data only): `plugins/workmanagement-kit/skills/plugin-integration-intake/SKILL.md`, frontmatter `description` against `## Testing & Validation` > "Verify this skill activates on".

Frontmatter description (key vocabulary): "Sole host-invoked entry point for **another plugin's own workflow to submit content** (e.g. an output report) **for Notion or Linear storage or action** ... Use when **another plugin's workflow needs to store something in Notion or act on something in Linear**, including **a batch of records to create or update Linear Issues** (one hash-bound approval), **an exact dedup-key query**, **an Issue update**, or **an approved advisory classification of ambiguous items**; this is the only path any other plugin in this repository may use for that."

## Per-phrase verdicts

| # | Activation phrase | Matching description vocabulary | Verdict |
|---|---|---|---|
| 1 | another plugin's workflow requesting content storage in Notion or Linear (host-mediated, not a user-typed phrase) | "another plugin's own workflow to submit content ... for Notion or Linear storage or action"; "another plugin's workflow needs to store something in Notion"; "host-invoked entry point" | **yes** - near-verbatim overlap on actor (another plugin's workflow), action (store/submit content), targets (Notion, Linear) and the host-mediated framing ("host-invoked"). |
| 2 | a caller submitting a `records` batch (create or update) for a Linear repository slug | "a batch of records to create or update Linear Issues (one hash-bound approval)" | **yes** - "batch of records", "create or update" and "Linear" all match. Gaps: "repository slug" / `owner/repo` appears nowhere in the description, and "a caller" is generic, whereas the description keys every case on "another plugin's workflow". The batch vocabulary is strong enough to carry it. |
| 3a | a caller submitting an exact-key `query` | "an exact dedup-key query" | **yes** - direct match on "exact" + "query"; "dedup-key" is more specific than the phrase but compatible. |
| 3b | ... or a `classify` | "an approved advisory classification of ambiguous items" | **weak-to-yes** - matches only by stem ("classify" vs. "classification"); the description's "ambiguous items" qualifier does not appear in the phrase, and "classification" also reads like the Ambiguous-target classifier dispatch inside step 2 rather than a standalone `operation: classify`. |
| 3c | ... or resuming a stopped batch (a new submission with a new `batch_id`) | **none** - "resume", "stopped", "progress" and `batch_id` are absent from the description; only the generic "batch of records" overlaps | **weak** (borderline no on its own) - activation would depend on the caller describing the resume as a fresh batch submission, which the parenthetical does, but the description gives no resume vocabulary at all. |

Phrase 3 as a whole (it bundles three operations): **weak**, dragged down by 3c.

## Weakest phrase

**Phrase 3, specifically the "resuming a stopped batch" clause (3c).** It has zero dedicated description vocabulary; it only activates by being re-described as a new batch submission. The `classify` clause is the second-weakest, resting on a stem match plus an "ambiguous items" qualifier the phrase does not carry. Bundling three operations into one activation phrase also hides that the three clauses have very different trigger strength.

## Routing risks toward siblings named in the file

- **`linear-work-management`** (highest risk). It is the delegate for every Linear write, owns `owner/repo` slug-to-team resolution (`wmgt-linear-slug-resolution.md`) and the `chunk` output, and the file's own "do NOT activate" list sends "a user ... typing a dedup-key or status lookup" there. Phrase 2 (Linear repository slug) and 3a (dedup-key query) both use vocabulary closer to that skill's domain, and 3c (resume a stopped batch) could plausibly land there as "continue the Linear write". The disambiguating axis (host-mediated plugin caller vs. direct user) lives in the description only as "another plugin's workflow" / "host-invoked"; there is no explicit "Not for a direct user request (`linear-work-management`)" clause in the frontmatter itself, so the exclusion is one-sided at description level (the body's When NOT to Use carries it).
- **`notion-knowledge-management`** - risk on phrase 1's Notion half if the request is phrased without the plugin-caller framing; mitigated by "host-invoked" and "another plugin's workflow".
- **`work-intake-classifier`** (agent) - phrase 3b's "classify" overlaps its classification domain; low practical risk because that agent's own description forbids native `Agent()` dispatch, but a classification request could still be misread as a direct classifier task rather than an intake `classify` envelope.
- **`merge-to-completion`** - no overlap with any activation phrase; relevant only to the negative list (closing/completing Issues), and "an Issue update" in the description could pull in a status-to-done request that the body then refuses.

## Summary

- Phrase 1: yes. Phrase 2: yes (slug vocabulary missing). Phrase 3: weak overall (query yes, classify weak-to-yes, resume weak).
- Suggested tightening (not applied): add "resume a stopped batch" and the literal `classify` operation name to the description, and a short "not for a direct user request (`linear-work-management` / `notion-knowledge-management`)" clause so the plugin-vs-user criterion is stated in the frontmatter, not only in the body.
