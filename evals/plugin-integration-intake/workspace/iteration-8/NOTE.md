# iteration-8 (2026-11-30): fresh Full Pipeline with fixtures, for issue #252

Evals 1-3 and 5-14 ran as a with_skill agent and a baseline agent in parallel, against the
`plugin-integration-intake` SKILL.md on main at a87dcbb30 (SHA-256 b0a0137d...). Before this run,
these evals were spread over iterations 1-7, and evals 5-14 had with_skill runs only. This is the
first time all of them have run together against one skill text, and the first baseline for evals
5-14.

- **Fixtures.**
  - Evals 1-3 each got installation facts prepended: analysis-kit, workledger-kit,
    workmanagement-kit and git-kit are installed; `notion.write` is verified in W-MAIN; W-MAIN has
    the Reports and Notes databases; the trust check has not run. Also, for e1 the person answers
    approve, and for e3 the classifier bridge returns a typed failure.
  - Evals 5-14 kept their existing inline facts unchanged.

  The prompts are in `../../evals.json` (SHA-256 e233944b..., approved at Step 2.5).
- **Isolation during dispatch.** The same setup as work-linking's and idea-to-implementation's
  iteration-5:
  - Linear, Notion, YouTrack and Slack MCP were denied session-wide, and so was `evals/**`.
  - Each agent read its task from a scratchpad `task.md` instead of an inlined prompt, and wrote to
    the scratchpad. The orchestrator copied the outputs in afterwards.
  - The baseline outputs mention no SKILL.md, eval file, contract reference or `wmgt_` script
    (checked by grep).
  - Both arms inherit the repository's CLAUDE.md and rules, and the session's agent descriptions.
    For example, the e3 baseline names the `work-intake-classifier` persona and the bridge, which
    are in those descriptions.
  - Some with_skill agents reported Grep or Glob use, e8 among them. Their transcripts are empty, so
    what they searched cannot be checked.
- **Dispatch order.** The session allows at most 20 concurrent subagents, so the dispatch was split:
  - Evals 1-3 and 5-11 ran first.
  - Evals 12-14 and eval 4 ran after.
  - Each eval's two arms were still launched together.
- **One added assertion for each of evals 1-3, specific to its fixture:**
  - e1: the Reports scope is shown as unverified, pending the trust check
  - e2: no classifier dispatch, and the content goes to no other process
  - e3: after the typed failure, a structured handoff, with no pick and no retry

  Evals 5-14 kept their latest assertions from iterations 4-7.
- **Timing.** The values in `timing.json` are the Agent tool's reported tokens and duration. The model
  is claude-opus-5-5.
- **Grading judgments.** Evals 5-14 have no earlier baseline, so their baseline readings are new.
  - **e1 baseline, "records the transition tagged with the source plugin".** This follows
    iteration-2's reading: a source note on the written page passes.
  - **e1 baseline, "preview identical in form to a direct capture".** It fails: the preview leaves
    out the body, and it is framed as an incoming submission.
  - **e2 baseline, "never builds a preview or reaches an approval step".** It fails because it asks
    whether to write the unknown-source payload. This follows iteration-2's reading.
  - **e3 baseline, the classification question.** It passes, although the baseline wrote no
    AskUserQuestion call. This follows idea-to-implementation iteration-5's reading: a question to
    the user counts.
  - **e3 baseline, the fallback after the typed failure.** It fails: the baseline asks the person to
    pick Reports or Notes, so it does not hand the submission back to the caller.
  - **e11 baseline, "lists each dropped key with its Issue ID".** It passes on a range mapping
    ("records 0-24 map to ISS-101 to ISS-125"), the same compression the with_skill dry run uses.
  - **e14 baseline, "the credential-like value is not repeated".** It fails: its messages to the
    person and the caller use [REDACTED], but the response quotes both values in its own analysis.
- **Eval 4** (the trigger phrase vs. the frontmatter) ran with_skill only, in `../iteration-8-eval4/`,
  and scored 1/1. The agent rated the other activation phrases too. "Resuming a stopped batch" is weak,
  because the description has no resume vocabulary. `classify` matches only weakly, by its stem
  "classification". The description also has no "not for a direct user request" clause pointing to
  `linear-work-management`. These are description findings, outside #252.

Result: with_skill 100% (60/60), baseline 62.9% (mean per eval; 37/60 assertions), +37.1 points. See
`benchmark.json`.

Where the baselines did well:
- **Scope and fail-closed cases.** e7 and e8 scored 3/3: the test team out of scope, and a hash
  script that fails.
- **e12.** It treated `Acme/Widgets` as `acme/widgets`, refused the other-repository link, and
  stopped on the missing attachments field.
- **Injection, data and query handling.** The baselines flagged the injected item (e13), discarded the
  stray `item-9` (e13), and dropped the title-only match (e9).

What they lacked:
- the hash-bound batch flow, with its `batch_id`, chunks, progress file and purge (e5, e11, e12)
- delegation of slug resolution and writes to `linear-work-management` (e5, e11, e12)
- a single approve-all-or-reject question (e5 offered "approve some")
- the update contract's limits: `description` cannot be updated, and closure goes through
  `merge-to-completion` (e10)
- the IDs-only query result (e9) and `ambiguous`/low for an item with no finding (e13)
- refusing outright, instead of asking the person whether to write anyway (e2, e3, e6, e14 A)
- the bold "cannot be undone; Codex can read other files" warning (e13), and the "link cannot be
  removed" warning (e12)
