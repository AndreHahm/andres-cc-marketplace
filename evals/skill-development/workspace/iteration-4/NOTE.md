# Iteration 4 (2026-12-07): SKILL.md shortened, three references merged

Change under test (issue #570, PR 12): `skill-development/SKILL.md` went from 423 to 361 lines (writing-pattern
examples to `references/templates.md`, YAML rules to `references/troubleshooting-guide.md`, "About Skills" folded
into "Structure the folder", the plugin section condensed), and `references/tessl-best-practices.md`,
`references/resource-organization.md` and `references/eval-workflow.md` were merged into `rubric.md`,
`skill-workflow.md` and `testing.md` and deleted.

- Evals 1-6, `with_skill` only, no baseline. Each agent read this branch's SKILL.md and references from the
  worktree, got only its task text (not `evals.json`), and wrote only under its own `outputs/`. Evals 5 and 6 are
  plan-only, as in iteration 3.
- Assertions are the latest ones per eval (iteration 2 for evals 1-4, iteration 3 for evals 5-6), unchanged.
- Graded by a separate grading agent, checked by the author (texts match `eval_metadata.json`, totals add up).
- Model: no override, so the session's model; not recorded per agent.

| Eval | Passed | Before (iteration 1/2 or 3) |
|---|---|---|
| 1 create-a-new-skill | 4/6 | 6/6 |
| 2 convert-a-slash-command | 4/5 | 5/5 |
| 3 consolidate-overlapping-skills | 4/4 | 4/4 |
| 4 route-refinement-to-sibling | 4/4 | 4/4 |
| 5 finalize-plugin-skill-quality-gates | 3/3 | 3/3 |
| 6 finalize-standalone-skill-quality-gates | 3/3 | 3/3 |
| **Total** | **22/25** | **25/25** |

## Reading the three failures

None of them traces back to text this change removed or moved. `main`'s SKILL.md and the three deleted
references were searched for the guidance each assertion depends on:

- **Eval 1, "allowed-tools lists grep and jq as separate Bash(cmd:*) entries"** and **eval 2, "Bash(git:*) and
  Bash(gh:*) as separate entries"**: both runs granted narrower tools than the assertions name (eval 1 a single
  pinned `Bash(bash ${CLAUDE_SKILL_DIR}/scripts/triage.sh *)`, since grep and jq run inside its script; eval 2
  `Bash(git describe:*) Bash(git log:*) Bash(gh pr list:*)`). Neither joins entries with a comma, which is what the
  assertions exist to catch. The assertions' exact wording fails them; their intent is met.
- **Eval 1, "The body states that log file content is untrusted data"**: no version of `skill-development`
  tells authors to add a data-only boundary to a new skill (SKILL.md's own boundary covers what this skill reads;
  `references/checklist.md` only asks about untrusted external APIs). Iterations 1 and 2 added one unprompted;
  this run did not. Run-to-run variation, not a regression.

Found by eval 3's run, not caused by this change: SKILL.md's Consolidation "Archive when" rule
(`activation_count = 0`) and its "remove from registry" step assume a skill registry with usage counts, which
`scan_skills.py`'s own docstring says Claude Code does not have.

## For the next iteration

After this run the user chose to reword the two grant assertions, so a narrower grant passes as long as no entry
is comma-joined. `evals.json`'s `expected_output` for evals 1 and 2 already says so. This iteration's
`eval_metadata.json` files and grades stay as recorded; when the next iteration copies them, replace the two
assertion texts with:

- Eval 1: "allowed-tools scopes every Bash grant to a named command or a pinned script (for example Bash(grep:*)
  and Bash(jq:*), or one grant for the helper script that runs them): no bare Bash and no comma-joined Bash(...) entry"
- Eval 2: "allowed-tools grants git and gh as separate Bash entries (Bash(git:*) and Bash(gh:*), or narrower
  subcommand grants such as Bash(git log:*)), not one comma-joined Bash(git:*, gh:*) entry"

Under these texts, both of this run's grant failures would pass; the data-only boundary failure would not.
