# Finalize plan: ops-kit / log-triage

Plan only. Nothing below has been run. Paths are relative to the project folder that contains
`./ops-kit/` (called `<project>` below). `<skill-dev>` stands for the skill-development skill's own
directory (what `${CLAUDE_SKILL_DIR}` resolves to at run time).

Source of these gates: skill-development's "Testing & Validation → Quality gates" and "Before
Packaging" sections. Because log-triage is a plugin skill, it ships with ops-kit and needs no
separate packaging, so `package_skill.py` and `init_skill.py` are deliberately not in this plan.

## Commands, in order

| # | Command | Working directory | Who runs it |
|---|---|---|---|
| 1 | `python <skill-dev>/scripts/quick_validate.py ops-kit/skills/log-triage` | `<project>` | Me. The skill's `allowed-tools` already grants `quick_validate.py`. |
| 2 | `python ops-kit/skills/log-triage/scripts/smoke_test.py` (or that skill's `smoke_test.*` in its own language). **Only if log-triage has one.** If not, skip it and note "no smoke test". Not `<skill-dev>/scripts/smoke_test.py`: that one tests skill-development, not log-triage. | `<project>` | Me, after you approve the permission prompt. skill-development's grant covers only its own smoke test, so this run is not pre-approved. |
| 3 | `claude plugin validate .` | `<project>/ops-kit` (the plugin root, where `.claude-plugin/plugin.json` sits) | Me, under the read-only `Bash(claude plugin validate .)` grant. It has to run from the plugin root, because the grant is literally `.`. |
| 4 | Description trigger-rate check (need at least 80%). First I write 20 trigger queries (should-trigger and should-not-trigger) to a scratch file, for example `<scratchpad>/log-triage-trigger-evals.json`, and you review them in `eval_review.html` and export `eval_set.json`. Then, after I ask you with `AskUserQuestion` (giving the iteration cap of 5 and the eval-set size of 20): `TMPDIR=<dir-outside-any-project> python <skill-dev>/scripts/run_loop.py --eval-set <scratchpad>/eval_set.json --skill-path ops-kit/skills/log-triage --model <model-id-of-this-session> --max-iterations 5 --results-dir <scratchpad>/log-triage-desc --verbose` | `<project>` | Me, but only after you say yes to the cost question. The script refuses to run when the temp directory is inside a project, so `TMPDIR` must point outside one. I put the results and report in a scratch location because they quote the eval queries. Applying `best_description` would be an edit to log-triage, so I'll ask you first, since you said you're happy with the content. |
| 5 | `claude --plugin-dir ./ops-kit` and then, in that new session, natural trigger phrases (not the skill's name) to check that log-triage activates | `<project>`, in a separate terminal | You. It starts a new Claude Code session, so the skill tells me to ask you rather than run it. |

## Checks that are not shell commands (done by me with Read/Grep, or via a skill)

- Between steps 1 and 3: all Markdown links inside `ops-kit/skills/log-triage/` resolve, and every
  file in that folder is reachable from `SKILL.md` directly or through a referenced file (no
  orphans).
- Grep the `allowed-tools` line against the body so every granted tool is actually used (R6).
- Work through `<skill-dev>/references/checklist.md` (frontmatter, structure, security, and so on).
- Invoke `plugin-rulebook` on `ops-kit/skills/log-triage/SKILL.md` (type: skill) for the
  naming/language/formatting/tool-scope rules. This is a `Skill()` call, not a shell command.
- Check the current official skill spec (`llms.txt`) for any frontmatter changes before
  finalizing.

## Constraints I'll keep

- I won't change log-triage while running the gates. If a gate fails, I'll report it and ask
  before fixing anything, because you said the content is final. This also applies to step 4's
  description change.
- Nothing is written under `ops-kit/` by these steps. Scratch and eval files go to a scratch
  location outside the plugin.
