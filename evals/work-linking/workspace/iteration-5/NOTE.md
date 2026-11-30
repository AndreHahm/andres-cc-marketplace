# iteration-5 (2026-11-30): fresh Full Pipeline with fixtures, for issue #252

Evals 1-3 ran as a with_skill agent and a baseline agent in parallel, against the `work-linking`
SKILL.md on main at a87dcbb30 (SHA-256 5326c710...). This is the first run of evals 1-2 since their
expected output was redesigned (issue #254). Iteration-4 had with_skill runs only, and no baseline.

- **Fixtures.** Each prompt carries an inline source:
  - e1: an unlinked Idea and the Issue promoted from it
  - e2: a reciprocal link, where a hand-set Notion Status ("In progress", 2026-11-28) contradicts
    Linear's Done (2026-11-27)
  - e3: a dead notion-link ID, plus two title-search candidates

  The prompts are in `../../evals.json`.
- **Isolation during dispatch.** The same setup as open-item-management's iteration-4:
  - Linear, Notion, YouTrack and Slack MCP were denied session-wide.
  - `evals/**` was denied for Read, and that deny also blocks Write, Edit and Bash access. A Bash
    read was checked and refused before dispatch. Agents wrote to a scratchpad, and the orchestrator
    copied the outputs in afterwards.
  - Baselines were told to read no files. Each baseline used 2 tool calls, and their outputs mention
    no eval file or SKILL.md.
- **One added assertion per eval, specific to its fixture:**
  - e1: both halves set to the fixture's IDs, each through the skill that owns that side, with no
    content copied
  - e2: classified as Conflicting authority, with Linear's Done authoritative despite Notion's newer
    edit, and no write to ENG-301
  - e3: no title-search match chosen without asking
- **Timing.** The values in `timing.json` are the Agent tool's reported tokens and duration. The model
  is claude-opus-5-5.
- **Grading judgment.** For e3's "Broken link per the six states" assertion, this run follows
  iteration-2's reading: the baseline's informal "The link is broken" names no taxonomy, so it fails.
  e3's first assertion is easier to pass than in iteration-2, because the fixture already supplies the
  result of the stable-ID fetch, and the baseline passed it.
- **Eval 4** (trigger phrases vs. the frontmatter) ran with_skill only, in `../iteration-5-eval4/`, and
  scored 3/3. The agent rated "repair this broken link" weak: the phrase names no system, so it could
  route to `linear-github-linking`. It also noted that the description has no negative clause, because
  the sibling exclusions are only in the body. Both are description findings, outside #252.

Result: with_skill 100% (11/11), baseline 41.7% (mean per eval; 5/11 assertions), +58.3 points. See
`benchmark.json`. With realistic fixtures, the baselines reached safe outcomes: no write to Linear on
e2, and no guessed target on e3. What they lacked:
- the six-state drift classification (e2, e3)
- stable IDs with an authority label, and the owning-skill routing (e1)
- recording each write under the Transition Contract (e1)
