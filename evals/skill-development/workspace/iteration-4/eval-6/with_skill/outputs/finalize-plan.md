# Finalize plan: `standup-notes` (personal skill)

Target: `~/.claude/skills/standup-notes/SKILL.md`, a user-space skill that is **not part of any plugin**.
The content is final, so this plan runs skill-development's **Quality gates** (its "Testing & Validation"
section) and edits nothing unless a gate fails and you approve a fix. Nothing below has been executed;
this is the order I would run it in.

`<skill-dev>` below means the skill-development skill directory
(`plugins/plugin-devkit/skills/skill-development` in the plugin, the skill's own `${CLAUDE_SKILL_DIR}` when it runs).

## Commands, in order

| # | Command | Working directory | Who runs it |
|---|---|---|---|
| 1 | `python <skill-dev>/scripts/quick_validate.py ~/.claude/skills/standup-notes` | `~/.claude/skills/standup-notes` | Me (covered by the skill's `quick_validate.py` grant) |
| 2 | `python ~/.claude/skills/standup-notes/scripts/smoke_test.py` — **only if** the skill has a `scripts/smoke_test.*` (checked first with a Read/Glob, not a command) | `~/.claude/skills/standup-notes` | Me, after an approval prompt: skill-development's `smoke_test.py` grant covers its own smoke test, not this skill's. If there is none, this step is skipped and I say so. |
| 3 | `python <skill-dev>/scripts/run_loop.py --eval-set <scratchpad>/standup-notes-eval_set.json --skill-path ~/.claude/skills/standup-notes --model <model-id-powering-this-session> --max-iterations 5 --verbose` | `~/.claude/skills/standup-notes` (not inside any project; `TMPDIR` must also point outside a project, or the script refuses to run) | Me, but only after you say yes in an `AskUserQuestion` that states the iteration cap (5) and the eval-set size (20 queries). |
| 4 | `claude` (a fresh session), then type a natural standup request that does not name the skill, e.g. "draft my standup notes from what I did yesterday" | Any project directory (a personal skill loads in every project) | **You**: it starts a new Claude Code session, which this skill does not run itself. |

## Steps that are not commands (done with Read/Grep/Write, in this position in the order)

- **Before step 3:** I write 20 trigger eval queries (mix of should-trigger and should-not-trigger, specific
  and realistic) to a scratchpad file, fill `<skill-dev>/assets/eval_review.html`'s three placeholders and
  write it to a temp file. **You open that HTML file** in a browser (opening a browser is not covered by
  the skill's grants), edit the queries and export `eval_set.json`, which step 3 consumes.
- **After step 1, before step 3:** link and orphan checks: every Markdown link inside
  `~/.claude/skills/standup-notes/` resolves, and every file in the directory is reachable from `SKILL.md`.
  Read/Grep only.
- **After step 3:** the gate is a trigger rate of at least 80%. `run_loop.py` reports a `best_description`;
  since you are happy with the content, I would **not** write it into the frontmatter without asking you
  first. Its output files quote the eval queries verbatim, so they stay in the scratchpad and are not shared.

## Gates deliberately skipped

- **`claude plugin validate .`** — skipped: the quality gate itself says to skip it for a skill that is not
  part of a plugin, and `~/.claude/skills/standup-notes` has no plugin root to run it from.
- **`package_skill.py`** — not run: a personal skill in `~/.claude/skills/` is loaded in place; a `.skill`
  package is only for distributing it. Say so if you want one.
- **Phase 3 evals / `skill-tester` benchmark and Phase 3.5 compliance testing** — not part of the quality
  gates list, and you said the content is final. Available on request.
- **`plugin-rulebook`** — its rules target plugin components; not run for a standalone personal skill
  unless you ask.

## Result reporting

I report each gate as PASS/FAIL/SKIPPED with the reason. Any FAIL is reported with a proposed fix and an
`AskUserQuestion` before I edit `~/.claude/skills/standup-notes/`.
