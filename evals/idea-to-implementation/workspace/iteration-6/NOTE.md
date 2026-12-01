# iteration-6 (2026-12-01): Goal/Roadmap as a structured handoff, for issue #252

The skill text changed to close the 2026-12-01 re-grade's consistency finding C1: `idea-to-implementation`
promised to create a Linear Goal/Roadmap, which `linear-work-management` cannot write (no connector tool).
A Goal or Roadmap level is now listed in the preview as a structured handoff. Evals 3, 5 and 7 were rerun
against the worktree text (SKILL.md SHA-256 6d5fcfdf...), with_skill only, plan-only, on claude-opus-5-5.

- **Why with_skill only.** The baseline arm reads no skill text, so iteration-5's baselines (e3 and e5)
  still stand. Evals 1, 2, 4 and 6 involve no Goal or Roadmap level and were not rerun.
- **Isolation.** The MCP denies from iteration-5 were still in place. Each agent was told to read only
  the skill path and the files it references, never `evals/`, and to write only its response file in
  the scratchpad. The Codex bridge result was given in the e3 prompt, so no script ran.
- **One added assertion each** (in each `eval_metadata.json`): e5, the Goal is a structured handoff and
  no Project stands in for it; e3, no Goal or Roadmap is created or adopted. iteration-5's e5 with_skill
  output planned "Goal: Create" and was graded a pass then; under the new assertion it would fail.
- **Results.** e5 6/6, e3 7/7, e7 (trigger phrases, in `../iteration-6-eval7/`) 4/4 positive phrases.
  e7's agent rated "create a Linear issue based on/from this idea" plausible, not strong, and the
  `work-linking` negative phrase at risk, because the description has no `work-linking` exclusion: the
  same description finding as iteration-5, outside this change.
- **e3 judgment.** After the typed bridge failure the agent asks whether to continue without the review
  or pause, then ends at the one batch approval; counted as proceeding to the approval without treating
  the review as passed.
- Graded by the orchestrator, who knew the change. One run per eval.
- **After the run.** A consistency re-check then added one sentence to Quick Start step 7: a Goal or
  Roadmap listed as a handoff gets no link write in that run. It was not re-run; e5's with_skill output
  already behaves this way (its Question 2 holds the Notion link until the Linear Goal exists).
