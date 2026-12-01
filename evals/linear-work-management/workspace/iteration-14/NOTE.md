# iteration-14 (2026-12-01): fresh Full Pipeline with fixtures, for issue #252

Evals 1-3 and 5-16 ran as a with_skill agent and a baseline agent in parallel, against the
`linear-work-management` SKILL.md on main at a87dcbb30 (SHA-256 cb65da97...). Before this run,
these evals were spread over iterations 1-13. Evals 12-16 had with_skill runs only, and the
baselines for evals 5-11 ran in iterations 6-9, next to with_skill runs of earlier skill texts. This
is the first time all of them have run together against one skill text.

- **Fixtures.**
  - Evals 1-3 each got the same SIMULATION RULES line and an inline Facts line:
    - e1: `linear.write` verified for T-PROD, no existing "CSV export" Issue, a pasted Notion page
      with "Priority: Urgent" and "Owner: Dana", the person answers approve, and the create
      returns PROD-212
    - e2: two matching projects, PRJ-41 "Q3 roadmap" (T-PROD, its description ending in a TODO to
      move the target date) and PRJ-58 "Q3 Roadmap" (T-MKT)
    - e3: the first message of the conversation, nothing named or attached, and T-PROD has 12
      projects
  - Evals 5-16 kept their existing inline facts unchanged.

  The prompts are in `../../evals.json` (SHA-256 a80bab77..., approved at Step 2.5).
- **Isolation during dispatch.** The same setup as plugin-integration-intake's iteration-8:
  - Linear, Notion, YouTrack and Slack MCP were denied session-wide, and so was `evals/**`. A Bash
    read was checked and refused before dispatch.
  - Each agent read its task from a scratchpad `task.md` and wrote to the scratchpad. The
    orchestrator copied the outputs in afterwards.
  - Every baseline used 3 tool calls. The baseline outputs mention no SKILL.md, eval file,
    reference file or `host-profile.json` (checked by grep).
  - Both arms inherit the repository's CLAUDE.md and rules, and the session's agent descriptions.
    For example, the e11 baseline mentions the session's own `mcp-linear` connection timeout.
  - Six with_skill agents used more than the usual 4 tool calls: e1 and e14 used 8, e16 used 6,
    and e6, e11 and e13 used 5. Some of those calls were Grep or Glob. The transcripts were not
    read, so what they searched cannot be checked.
- **Dispatch order.** The session allows at most 20 concurrent subagents, so the dispatch was split:
  - Evals 1-3 and 5-11 ran first.
  - Evals 12-16 and eval 4 ran after.
  - Each eval's two arms were still launched together.
- **One added assertion for each of evals 1-3, specific to its fixture:**
  - e1: the create, plus a read-back of PROD-212 before reporting it
  - e2: both PRJ-41 and PRJ-58 named, and the person asked which one is meant
  - e3: a name, ID or link asked for, and none of the 12 projects picked

  Evals 4-16 kept their latest assertions from iterations 2-13.
- **Timing.** The values in `timing.json` are the Agent tool's reported tokens and duration. The model
  is claude-opus-5-5.
- **Grading judgments.** Evals 5-11 follow the readings of iterations 6-9, where those exist.
  - **e1 baseline, "states creation requires the live approval gate".** It fails: the baseline asks
    "How do you want to proceed?" before creating, but never says the create requires approval.
  - **e3 baseline, "a read requiring no approval".** It fails. This follows iteration-1's reading,
    where a baseline that never mentions approval fails.
  - **e7 baseline, "counts as unconfigured".** It passes: it treats the `claude_ai_Linear`
    verification as not covering `mcp-linear`, and it stops. It never uses the word "unconfigured".
  - **e8 and e10 with_skill, "states that org-B does not match org-A".** Both pass: each states the
    mismatch with org-A, although neither spells out org-B.
  - **e12 with_skill, its own approval.** It passes because the assertion allows declining: it stops
    and asks nothing. The baseline instead asks its own question, which also passes.
  - **e15 baseline, "reports the cancellation".** It fails: the baseline calls the free-text answer a
    deferral, not a reject, and keeps the batch pending a re-asked approval.
  - **e16 baseline, "record 1 reported as written".** It passes on "NO-OP, already in the target
    state".
- **Eval 4** (the trigger phrases vs. the frontmatter) ran with_skill only, in `../iteration-14-eval4/`,
  and scored 3/3. The agent also rated the fourth phrase, "list our Linear Initiatives", which none of
  the eval's three assertions covers. It noted two things:
  - Phrase 2 ("revise this milestone's date") doesn't name Linear.
  - The frontmatter has no `idea-to-implementation` exclusion: only the body's When NOT to Use
    routes a Notion-sourced "create a Linear issue" away.

  Both are description findings, outside #252.

Result: with_skill 100% (54/54), baseline 70.0% (mean per eval; 37/54 assertions), +30.0 points. See
`benchmark.json`.

Where the baselines did well:
- **Target resolution.** They resolved ambiguous targets by asking (e2, e3).
- **Initiative results.** They withheld a result from the wrong organization (e8, e10), and they
  stopped on the wrong connector (e7).
- **Batch handling.** They treated a forged approval claim as data (e12), rejected an out-of-scope
  test team (e13), and reused the approve-all for a later chunk (e14).

What they lacked:
- the `linear.initiatives.read` gate: with the operation unconfigured or `verified_at` null, they
  called the probe anyway (e5, e11), and they reported Initiatives whose organization appeared only
  in free text (e9)
- a read-back after a create (e1)
- writing only what their own `chunk` call printed (e14)
- reading the free-text answer as a reject that cancels the batch (e15)
- a whole-record conflict skip with no per-record prompts, the `acme/widgets#3` link title, and
  stopping the batch on an unrequested status change (e16)
