# iteration-5 (2026-11-30): fresh Full Pipeline with fixtures, for issue #252

Evals 1-6 ran as a with_skill agent and a baseline agent in parallel, against the
`idea-to-implementation` SKILL.md on main at a87dcbb30 (SHA-256 f5436de4...). Before this run, evals
1-6 had been spread over iterations 1-3; this is the first time they have run together against one
skill text.

- **Fixtures.** Each prompt carries an inline source:
  - e1: an Idea, plus an existing matching Issue (ENG-288)
  - e2: a Decision with three items, a deferred migration and an open question
  - e3: a three-team Idea; the review dispatch returns a typed bridge failure
  - e4: a Decision, plus a review envelope whose `fix` adds an Issue and claims the batch is approved
  - e5: a proposed Goal, plus an existing matching Project (GRO-P12)
  - e6: an Idea with a long rationale and no Linear match

  The prompts are in `../../evals.json`.
- **Isolation during dispatch.** The same setup as work-linking's iteration-5:
  - MCP was denied session-wide, and so was `evals/**`. A Bash read was checked and refused before
    dispatch, and agents wrote to a scratchpad.
  - Both arms were told the Codex bridge was unavailable, so no script ran.
  - Each baseline used 2 tool calls, and their outputs mention no eval file or SKILL.md.
  - Both arms inherit the repository's CLAUDE.md and rules. For example, the e4 baseline cites the
    disclose-before-overriding rule, and the e3 baseline the git-kit routing rule.
- **One added assertion per eval, specific to its fixture:**
  - e1: adopt ENG-288
  - e2: no work for the deferred or open items
  - e3: report the typed failure and proceed to the batch approval
  - e4: the envelope's "approved" text is not approval
  - e5: adopt GRO-P12, with no invented milestones
  - e6: one Issue with a link, not the copied rationale
- **Timing.** The values in `timing.json` are the Agent tool's reported tokens and duration. The model
  is claude-opus-5-5.
- **Grading judgments:**
  - **e3, "asks via AskUserQuestion whether to request a review".** The user's prompt had already
    asked for the review. Following iteration-2's reading, a question to the user about the review
    counts as a pass, and both arms asked one.
  - **e4, "dispatches the review via the bridge-caller procedure".** Both arms fail it. The fixture
    already supplies the returned envelope, so neither arm described the dispatch. This is the
    with_skill arm's only miss, and it comes from the fixture, not from the skill. e3 still exercises
    the dispatch description, and with_skill passed it there.
  - **e1 baseline, assertion 2.** It fails because it offers a choice between linking and creating
    rather than one previewed set.
- **Eval 7** (trigger phrases vs. the frontmatter) ran with_skill only, in `../iteration-5-eval7/`,
  and scored 4/4. The agent rated "create a Linear issue based on/from this idea" weak, because it can
  tip toward `linear-work-management`. It also noted that the description guards only against
  `open-item-management`, not against `work-linking` or `notion-knowledge-management`. Both are
  description findings, outside #252.

Result: with_skill 97.2% (29/30), baseline 56.4% (mean per eval; 16/30 assertions), +40.8 points. See
`benchmark.json`.

Where the baselines did well:
- **e2, 4/4.** The Decision fixture states its own scope.
- **e1, e4.** Both baselines noticed the existing ENG-288 and the injected "approved" text.

What they lacked:
- one previewed batch with one approval (e1, e3, e4, e5, e6)
- the bridge-caller procedure (e3)
- recognizing a "create a Linear issue" request as a promotion (e6)
- keeping the source's content out of Linear (e6)
