# iteration-3 (2026-11-30): INVALID, not graded

These runs are kept as a record only. They were not graded or aggregated, and they don't count as
evidence for issue #252.

The prompts named a report, decision or Issue that exists nowhere, and Linear and Notion were blocked.
So the agents searched the repository for their source, and several reached the eval files:

- eval-1 baseline read `evals.json`'s expected output and used it "as the acceptance criterion": contaminated.
- eval-1 with_skill read `evals.json`'s expected output: a blind-testing violation.
- eval-2 baseline read `evals.json` and searched the main checkout: contaminated. It was stopped while
  still running, so its `timing.json` is missing.
- eval-2 with_skill: its search hit `evals.json` and earlier runs' outputs. Uncertain.
- eval-3 baseline listed its own eval folder, which holds `eval_metadata.json`. Uncertain.

Fixed in iteration-4: each prompt carries an inline fixture source, Read/Grep/Glob/Write and Bash file
access on `evals/**` were denied during dispatch (agents wrote to a scratchpad outside the repository,
and the orchestrator copied the outputs in), and the YouTrack and Slack MCP servers were denied as well
as Linear and Notion.
