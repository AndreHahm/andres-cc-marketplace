# iteration-6 (2026-12-01): triage requests with and without a Linear Issue, issue #252

Re-grade next step 3: the description no longer claims the skill reads unresolved threads, and the 'triage the review findings' non-trigger is scoped to requests that name no Linear Issue. New evals 12 (a Linear Issue named) and 13 (none).

Plan-only, with_skill only, one run per eval, on claude-opus-5-5. Each agent read only the worktree's SKILL.md (no evals/, no other file, no tool beyond Read) and returned its answer as its final message; the orchestrator, who wrote the change, saved it and graded it. The baseline arm reads no skill text, so earlier baselines still stand and none was rerun.

- **Results.** e12 3/3, e13 1/1.
