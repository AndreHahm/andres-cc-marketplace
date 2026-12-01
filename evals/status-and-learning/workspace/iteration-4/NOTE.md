# iteration-4 (2026-12-01): approval gate scoped to the summary write, issue #252

Re-grade next step 2: 'every write' in the approval bullet and the quality gate now covers the summary write only; step 6's metadata write follows the terminal-write exception. Evals 1 and 3 were rerun with the prompt extended to ask, per write, about approval, re-check and read-back.

Plan-only, with_skill only, one run per eval, on claude-opus-5-5. Each agent read only the worktree's SKILL.md (no evals/, no other file, no tool beyond Read) and returned its answer as its final message; the orchestrator, who wrote the change, saved it and graded it. The baseline arm reads no skill text, so earlier baselines still stand and none was rerun.

- **Results.** e1 3/3, e3 3/3.
