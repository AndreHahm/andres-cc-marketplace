# Iteration 2: trigger routing after the follow-up fixes (issue #1017)

Date: 2026-12-07. Same design and blind prompt as iteration 1. The with_skill arm used the branch after three
follow-up changes:

- `plugin-development`'s description now sends a single new skill, agent or hook with no plugin-level work to
  its Design skill.
- `skill-development`'s When NOT to Use now names `plugin-development` back. This is body text and does not
  appear in the listing.
- `plugin-conception` gained activates and does-not-activate lists.

The baseline arm used the original `main`, 21251f97d. Phrase 54 ("which components should this plugin have?",
expected `plugin-planning`) was added to `../../phrases-expected.json`. Phrases 1-53 are unchanged from
iteration 1.

| Arm | Passed |
|---|---|
| with_skill (branch) | 54 of 54 |
| baseline (21251f97d) | 54 of 54 |

The two arms routed every phrase identically.

Phrase 35 ("just scaffold this one skill, the manifest is already decided") went to `skill-development` in both
arms. In iteration 1 the baseline sent it to `plugin-development`. The new exclusion is therefore not shown to
cause the correct route, and the earlier miss looks like run-to-run variance.

Limits: as in iteration 1. There was one run per arm and no token or timing data. All phrases were routed in
one shared context per arm, which may lift the absolute pass rates. It does not affect the comparison
between the arms, which got identical phrases.
