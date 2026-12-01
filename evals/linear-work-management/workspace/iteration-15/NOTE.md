# iteration-15 (2026-12-01): idea-to-implementation batch approval exception, issue #252

Re-grade next step 1: the intro now says Goals and Roadmaps are neither read nor written, and the Approval required bullet names idea-to-implementation's single batch approval as an exception beside intake batches. New eval 17 covers the exception.

Plan-only, with_skill only, one run per eval, on claude-opus-5-5. Each agent read only the worktree's SKILL.md (no evals/, no other file, no tool beyond Read) and returned its answer as its final message; the orchestrator, who wrote the change, saved it and graded it. The baseline arm reads no skill text, so earlier baselines still stand and none was rerun.

- **First run failed one assertion.** Records 1-4 were written without a prompt, but for the unpreviewed fifth record the agent asked its own per-record AskUserQuestion: the text said 'needs its fresh batch approval', which read as this skill's prompt. The bullet now says the record is not written and goes back to idea-to-implementation, never a per-record prompt here. The rerun (below, the graded output) passes 3/3.
