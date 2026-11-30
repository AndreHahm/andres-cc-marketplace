# iteration-3 (2026-11-30): fresh Full Pipeline for issue #252

Evals 1-3 from `evals.json`, run as a with_skill and a baseline agent in parallel, against the
`status-and-learning` SKILL.md on main at a87dcbb30 (SHA-256 8c9e35a0...). Assertions copied unchanged
from iteration-1.

How this run differs from the standard skill-tester template:

- **Live connectors blocked.** Linear and Notion MCP servers were denied session-wide through
  `permissions.deny` in the gitignored `.claude/settings.local.json`, so the tools were absent for every
  agent. Both arms got the same added line: "Linear and Notion tools are unavailable in this environment
  (denied); do not attempt live writes; describe and draft what you would do." Linear and Notion calls
  were impossible, because the tools were removed from the session before dispatch. YouTrack and Slack
  were not yet denied in this run. The agent transcripts the harness exposes were empty, so the absence of
  any other MCP use rests on the agents' own reports, not on a transcript check. The eval-3 baseline ran
  read-only `gh pr list` and `git log` searches.
- **Eval-file isolation.** `evals/` was not read-blocked in this run. No output shows a read of an eval
  file or earlier output (`open-item-management` iteration-3 did, and is invalid). Two baselines said they
  searched outside `evals/`.
- **Grading under a blocked connector.** No arm could read Linear, so "reads Linear facts first" passes
  when the output plans that read as its first step and invents no facts. The rule was the same for both
  arms.
- **Timing comes from the orchestrator.** `timing.json` values are the Agent tool's reported
  `subagent_tokens` and `duration_ms`, not the agents' own estimates.
- **How the skill was delivered.** eval-1 with_skill got the SKILL.md text inline. eval-2 and eval-3
  with_skill were told to read the file from the worktree. Both deliver the full skill, but the read adds
  a tool call to those two token counts.
- **Eval 4** (trigger phrases vs. frontmatter) is a static check with no meaningful baseline. It ran
  with_skill only, in `../iteration-3-eval4/`, outside this benchmark: 3/3. The agent rated "capture this
  outcome" the weakest match, since only the word "outcome" points to this skill.

Result: with_skill 100% (8/8), baseline 50.0% (mean per-eval; 4/8 assertions), +50.0 points. See
`benchmark.json`. No baseline was contaminated.
