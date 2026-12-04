# Iteration 3 (2026-12-04): the `claude plugin validate` gate

Change under test (issue #570, PR 6): `skill-development` gained a read-only `Bash(claude plugin validate:*)`
grant, and its quality gate now says to run `claude plugin validate .` from the plugin's root folder and to skip
it for a skill that is not part of a plugin. After this run, CI's review on PR #1010 led to narrowing the grant to
the exact command, `Bash(claude plugin validate .)`; the outputs below quote the grant as it was when tested.

- Evals 5 and 6, plan-only: each agent wrote the commands it would run, and nothing was executed.
- Arms: `with_skill` read this branch's SKILL.md (commit 8cba89c23). `baseline` read `main`'s SKILL.md at
  049b6cfde, the skill before the change, not "no skill".
- Model: every agent ran without a model override, so it used the session's model, and no agent reported
  which model that was. The `model` value in each `timing.json` was filled in by the grader, not observed.
  Graded by the author.
- The `outputs/finalize-plan.md` files were edited after the run only to replace local absolute paths with
  `~`, `<repo>` and `<scratchpad>`; no other text changed.

Result: 6 of 6 assertions in both arms, so these evals do not separate them. The skill before the change already
led its agent to plan the command from the plugin root, to run it itself, and to skip it for a standalone skill.
What the grant changes is whether the command runs without a permission prompt. A plan-only eval cannot observe
that, and nothing here was run live.
