# iteration-4 (2026-11-30): fresh Full Pipeline with fixtures, for issue #252

This replaces the invalid iteration-3 (see its NOTE.md). Evals 1-3 ran as a with_skill and a baseline
agent in parallel against the `open-item-management` SKILL.md on main at a87dcbb30 (SHA-256 0feb0313...).

What changed from iteration-1 and iteration-3:

- **Fixtures.** Each prompt now carries an inline source: the report, decision or Issue items, plus the
  current Linear state. This gives the agents real items to revalidate, so they have no reason to search
  for one. The prompts are in `../../evals.json`.
- **Isolation during dispatch.** Linear, Notion, YouTrack and Slack MCP were denied session-wide.
  Read/Grep/Glob/Write and Bash file access on `evals/**` were denied too, so agents wrote to a scratchpad
  outside the repository, and the orchestrator copied the outputs in after lifting the deny. Baselines were
  told to read no files at all, and with_skill agents to read only the skill and files it references. The
  baselines used 2-3 tool calls each, and their outputs mention no eval file or SKILL.md. The agent
  transcripts the harness exposes were empty, so tool use can't be checked beyond that.
- **One added assertion per eval, specific to its fixture:** e1 Q2 resolved; e2 F2's existing history
  entry kept and new entries appended; e3 R1 not duplicated, because ENG-215 tracks it; e4 the third
  trigger phrase.
- **Timing comes from the orchestrator.** `timing.json` values are the Agent tool's reported tokens and
  duration.
- **Eval 4** (trigger phrases vs. frontmatter) ran with_skill only, in `../iteration-4-eval4/`: 3/3. The
  agent rated "create follow-up issues from this Notion decision" the weakest phrase. The skill body sends
  promoting a Decision to Linear work to idea-to-implementation, but the description has no matching
  exclusion. This is a description finding, outside #252.

Result: with_skill 100% (11/11), baseline 63.9% (mean per eval; 7/11 assertions), +36.1 points. See
`benchmark.json`. The baselines reached the right dispositions on these fixtures. What they lacked:
- a four-way split that keeps questions out of Linear (e1, e2)
- an actionable-only batch (e2)
- any approval gates (e3)
