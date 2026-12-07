# Iteration 5 (2026-12-07): eval 3 after the archive-rule fix

Change under test (issue #570, PR 12, after iteration 4): SKILL.md's Consolidation "Archive when" no longer
relies on an `activation_count` or a skill registry, which Claude Code does not keep (found by iteration 4's
eval 3 run); usage-based reasons now need usage data the user supplies, and the Step 2 comment no longer says
the similarity score uses triggers and keywords.

- Eval 3 only, `with_skill`, no baseline; same setup and assertions as iteration 4.
- Graded by the author: 4/4. The run applied the new wording: "The archive criterion does not apply: nothing
  here says either skill is unused, and no usage data was supplied."
