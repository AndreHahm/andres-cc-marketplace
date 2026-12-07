# Iteration 1: trigger routing after the description / when_to_use split (issue #1017)

Date: 2026-12-07. Mode: skill-tester Full Pipeline, adapted to a routing eval. One general-purpose agent per arm,
run in parallel, each blind to which arm it was in (listings named A and B). The with_skill arm saw a listing of
every plugin-devkit skill and agent built from the changed frontmatter; the baseline arm saw the same listing built
from HEAD (21251f97d). Graded by the author against `../../phrases-expected.json`.

| Arm | Passed |
|---|---|
| with_skill (new frontmatter) | 52 of 53 |
| baseline (HEAD frontmatter) | 49 of 53 |

No phrase that passed at HEAD fails with the new frontmatter.

- Phrase 35, "just scaffold this one skill, the manifest is already decided", routed to `plugin-development`
  in both arms instead of `skill-development`. This is not caused by the change.
- Phrases 4, 6 and 7 ("Bump the plugin version", "Register plugin in marketplace", "Set up plugin testing") failed
  only at HEAD. With one run per arm, this difference may be run-to-run variance, not an effect of the change.
- Phrases 40 and 48 got a different accepted route in each arm. Both arms passed both phrases.

Limits: one run per arm, the agent was asked to route rather than observed by Claude Code's own skill
selector, and no token or timing data was recorded (`benchmark.json` shows 0 for both). Each agent routed
all phrases in one context, so neighbouring phrases can supply context that a single typed request lacks.
The absolute pass rates may therefore be higher than isolated routing would give. Both arms got the same
phrases in the same order, so the comparison between them is unaffected.
