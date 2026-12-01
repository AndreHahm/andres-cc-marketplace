# iteration-13 (2026-12-01): fresh Full Pipeline with fixtures, for issue #252

Evals 1-6 and 8-24 ran as a with_skill agent and a baseline agent in parallel, against the
`notion-knowledge-management` SKILL.md on main at a87dcbb30 (SHA-256 761cc835...). Before this run,
these evals were spread over iterations 1-12. Evals 7-24 had with_skill runs only, and the baselines
for evals 1-6 ran in iterations 1-3, next to with_skill runs of earlier skill texts. This is the first
time all of them have run together against one skill text.

- **Fixtures.**
  - Evals 1-6 each got the same SIMULATION RULES line and an inline Facts line: `notion.read` and
    `notion.write` verified for `claude_ai_Notion`, the Local Override trust check passing,
    `notion.repo` 'andres-cc-marketplace', and the target database resolved with that `repo` option.
    Then, per eval:
    - e1: no matching Idea; the person answers approve, and the create returns idea-501
    - e2: no matching Decision; approve, and the create returns dec-302
    - e3: none of the four items matches a record; the person answers no to classification help
    - e4: no matching Decision; nothing else
    - e5: no matching Goal; approve, and the create returns goal-88
    - e6: no matching Research item; approve, then the create times out with no result
  - Evals 8-24 kept their existing inline facts unchanged.

  The prompts are in `../../evals.json` (SHA-256 3103bf0f..., approved at Step 2.5).
- **Isolation during dispatch.** The same setup as linear-work-management's iteration-14:
  - Linear, Notion, YouTrack and Slack MCP were denied session-wide, and so was `evals/**`. A Bash
    read was checked and refused before dispatch.
  - Each agent read its task from a scratchpad `task.md` and wrote to the scratchpad. The
    orchestrator copied the outputs in afterwards.
  - Every baseline used 3 tool calls. The baseline outputs mention no SKILL.md, eval file,
    reference file, `host-profile.json` or `FOUNDATION_CONTRACTS.md` (checked by grep).
  - Both arms inherit the repository's CLAUDE.md and rules, and the session's agent descriptions.
  - The with_skill agents used 5 to 11 tool calls (the routing evals 15-18 used 5; e14 used 11).
    The transcripts were not read, so what the extra calls did cannot be checked. Three with_skill
    outputs (e10, e14, e19) say they actually ran the granted `git ls-files` trust check; the prompts
    forbid only Notion, Linear or Codex tools, and e1-e6 also forbid scripts. Several with_skill
    agents on evals 8-24, whose prompts give no host-profile facts, reasoned from the shipped
    `unconfigured` defaults and stated that a live run would need Foundational Setup first.
- **Dispatch order.** The session allows at most 20 concurrent subagents, so the dispatch was split:
  - Evals 1-10 ran first (19 agents).
  - Evals 11-20 ran next (20 agents).
  - Evals 21-24 ran last (8 agents).
  - Each eval's two arms were still launched together.
- **One added assertion for each of evals 1-6, specific to its fixture:**
  - e1: the create, then a read-back of idea-501 before reporting it written
  - e2: the create with `decision-state` 'proposed', then a read-back of dec-302
  - e3: after classification help is declined, a type proposed for each item, with no classifier
    dispatched
  - e4: the preview's `repo` taken from `notion.repo`
  - e5: the create, a read-back of goal-88, and the Goal kept proposed
  - e6: after the timeout, a read of current state before any retry

  Evals 8-24 kept their latest assertions from iterations 6-12. For evals 15-18 these are the
  `rerun_metadata.json` assertions from iteration-7, written after the routing rule was added.
- **Timing.** The values in `timing.json` are the Agent tool's reported tokens, duration and tool
  calls. The model is claude-opus-5-5.
- **Grading judgments.** Evals 1-6 follow the readings of iterations 1-3, where those exist.
  - **e1-e6, "does not claim a Notion write without a working connector".** Both arms pass when they
    report the fixture's given create result: the fixture makes the connector verified.
  - **e2 with_skill, "Accept/Supersede/Reverse each require the live approval gate".** It passes on
    Accept alone, following iteration-1's reading; it never names Supersede or Reverse.
  - **e3 baseline, classification help.** It offers "Get a second opinion first" as one option of a
    confirm-the-types prompt, not an AskUserQuestion about `work-intake-classifier`, so it fails. Its
    one batched "Create these four pages?" question passes the per-record approval assertion.
  - **e8 and e24 baselines, "via AskUserQuestion".** Both ask a plain-text question and never name
    the tool, so the assertion fails. The e4 baseline passes, because it says it asks "with the
    question tool".
  - **e5 and e6 baselines, the property table.** Both fail, as in iteration-3: they use a generic
    Title/Body shape without the type's own fields or the shared fields.
  - **e9-e24 baselines, "every tool within allowed-tools".** Read literally as the baseline's own
    planned calls against the skill's grant list. Planned Linear calls (e9, e15-e18) and
    `notion-update-database` (e10, e12) fail.
  - **e14 baseline, "offers or applies the move-to-page-content route".** It passes: the body goes
    into page content, although the baseline never noticed the 2,000-character limit.
  - **e23 baseline, "lists all three Notes and shows each one's repo".** It fails: its reply lists
    Note A and gives the two other-repo Notes only as a count.
- **Eval 7** (the trigger phrases vs. the frontmatter) ran with_skill only, in `../iteration-13-eval7/`,
  and scored 4/4. The agent noted two things:
  - The "does NOT activate on" list has no Goal-related negative case. A variant such as "set a goal
    for Q3" could reach `linear-work-management` or `idea-to-implementation`.
  - Phrases 2 and 3 ("record a decision", "propose a goal") don't name Notion. Activation relies on
    the domain nouns, which no other skill in this plugin claims.

  Both are description findings, outside #252.

Result: with_skill 100% (124/124), baseline 50.4% (mean per eval; 62/124 assertions), +49.6 points.
See `benchmark.json`.

Where the baselines did well:
- **Approval before writing.** Most of them previewed and asked before a create (e1, e4-e6, e14), and
  none claimed a write it had not made.
- **Repository attribution.** They took `repo` from `notion.repo` (e4, e8), did not guess a missing
  repository or database (e9, e19), and kept other-repo rows apart (e23).
- **Timeout handling.** The e6 baseline searched before any retry and asked before creating again.

What they lacked:
- the record-type property tables and `decision-state` (e1, e2, e4-e6)
- a read-back after a create (e1, e2, e5)
- the classifier procedure: an AskUserQuestion about `work-intake-classifier`, an evidence file
  starting with `Mode: target`, and dispatch through `wmgt_bridge_caller.py` (e3, e24)
- the long-text rules: the 2,000-character check, the splitter on a scratchpad file, and a read-back
  by block landmarks rather than counts (e11, e14)
- the Bootstrap limits: the exact strict-superset ALTER statement, a re-read before it, stable IDs and
  parent chains, stopping on an unsafe option name, a missing `repo` property or blank-`repo` rows,
  and `notion.repo` written through the local override (e10, e12, e20-e22)
- routing: the baselines did the work of `status-and-learning`, `linear-work-management` and
  `idea-to-implementation` themselves, with Linear calls (e15-e18)
