# Finalize plan: ops-kit `log-triage` skill

Plan only. No command in this plan has been run.

## Assumptions and paths

- Worktree root W: `<repo>`. Relative paths such as `./ops-kit` resolve against W.
- Plugin root P: `W/ops-kit`. Manifest: `P/.claude-plugin/plugin.json`. Skill directory S: `P/skills/log-triage`.
- `<SKILL-DEV>` stands for the installed skill-development directory, which `${CLAUDE_SKILL_DIR}` points to in its instructions. The scripts (`quick_validate.py`, `smoke_test.py`, `run_loop.py`) live there, not in ops-kit. The copy I was given contains only SKILL.md, so I need the real path from you before any `scripts/` command can run.
- ops-kit is already listed in `.claude-plugin/marketplace.json` and is not mirrored into `.claude/`. If either is wrong, see the questions below.
- The current branch is `fix/570-reference-docs-policy-wording`, which is unrelated to ops-kit. Shipping log-triage from it would mix two topics.

## Decisions needed before the gates (ask via AskUserQuestion)

1. Path to the skill-development scripts directory (`<SKILL-DEV>`).
2. Does `S/scripts/smoke_test.py` exist? If not, the smoke-test gate is N/A for this skill, and I will say so in the report.
3. Trigger-rate check: approve the 20-query eval set (mixed should/should-not trigger), the iteration cap (5), and the model ID. The skill requires this approval because the loop makes many model calls.
4. Is log-triage behavior-critical? If yes, it needs a skill-tester eval persisted under `evals/log-triage/` at repo root. If no, a Testing & Validation section in SKILL.md is enough.
5. Is log-triage a new component in an existing plugin, and does ops-kit already have a `plugin_id`? This decides which inventory path applies.
6. Should I commit and ship? If yes, which branch? A new `starting-work` branch is recommended.

## Ordered steps

Step 0. Pre-flight (read-only)
- `ls -la ./ops-kit/.claude-plugin/plugin.json ./ops-kit/skills/log-triage/SKILL.md`
  - cwd: W. Run by me.
- Read `S/SKILL.md` and `<SKILL-DEV>/references/checklist.md` with the Read tool. Run by me.

Step 1. Structural validation of the skill
- `python <SKILL-DEV>/scripts/quick_validate.py ./ops-kit/skills/log-triage`
  - cwd: W. Run by me, after decision 1.
  - Checks frontmatter (kebab-case name, quoted description, length limits).

Step 2. Smoke test (only if decision 2 says the file exists)
- `python ./ops-kit/skills/log-triage/scripts/smoke_test.py`
  - cwd: W. Run by me.
  - If the file does not exist: record "N/A, no persisted smoke test" in the report. Do not skip silently.

Step 3. Link integrity and orphan check
- `find ./ops-kit/skills/log-triage -type f`
  - cwd: W. Run by me. Lists every file, so each one can be checked for a reference from SKILL.md.
- `grep -rn "](" ./ops-kit/skills/log-triage`
  - cwd: W. Run by me. Each relative link target must exist. Each file from the `find` output must be reachable from SKILL.md directly or through a referenced file.

Step 4. Plugin validation
- `claude plugin validate .`
  - cwd: P (`W/ops-kit`), because the plugin root is the target. Run by me.
  - Must pass. Errors here stop the plan until they are fixed.

Step 5. Description trigger rate (quality gate: at least 80%)
- Ask for approval first (decision 3). Then run the loop with TMPDIR set outside the project, so the script's own guard does not refuse to run:
  - `TMPDIR=<scratchpad> python <SKILL-DEV>/scripts/run_loop.py --eval-set <scratchpad>/eval_set.json --skill-path ./ops-kit/skills/log-triage --model <session-model-id> --max-iterations 5 --verbose --results-dir <scratchpad>/loop-results`
  - cwd: W. Run by me, after approval.
- Before this runs, you edit and export `eval_set.json` from the review page built from `assets/eval_review.html`. Ask for that export yourself. The step needs your query list.
- If the run returns a `best_description` that differs from the current one, apply it with Edit to the frontmatter. That is a modification, so steps 1 and 4 must run again (Step 9 covers the final order).
- Results quote eval queries verbatim. Redact anything personal before sharing the output.

Step 6. Behavior test evidence
- `grep -n "Testing & Validation\|Last dated run record\|Quality gates" ./ops-kit/skills/log-triage/SKILL.md`
  - cwd: W. Run by me. Confirms the section exists and names a run record.
- If decision 4 is yes: invoke the skill-tester skill (`Skill(skill-tester)`) for a blind-comparison eval. This is a skill invocation, not a shell command. Run by me, after approval.

Step 7. Activation check in a fresh session (cannot be run from this session)
- `claude --plugin-dir ./ops-kit`
  - cwd: W. Run by you, in a separate terminal.
  - Then type natural trigger phrases for log-triage (not the skill name) and tell me which ones fired. Restart Claude Code after the final edit, because `/clear` may not flush the skill cache.

Step 8. Marketplace inventory (required by the new-component rule)
- If log-triage is a new component in an ops-kit that already has a `plugin_id`: invoke `Skill(plugin-inventory)` in check mode, then plan and apply with the same pass hash. Run by me, after your approval of each write.
- If ops-kit has never been inventoried: `Skill(marketplace-inventory)` to mint the `plugin_id`, then `Skill(plugin-inventory)` bootstrap. Bootstrap writes immediately, so ask for approval before invoking it.

Step 9. Marketplace-root docs
- No command. Log-triage does not change the plugin list in `marketplace.json`, so I state "no marketplace-root doc sync needed". The plugin-list check would only apply if ops-kit itself were new.

Step 10. Packaging
- Not applicable. Plugin skills are not packaged as `.skill` files, so `package_skill.py` is not run.

Step 11. Final pass after the last modification (only if steps 5 or 6 edited anything)
- Repeat steps 1 and 4 (`quick_validate.py`, `claude plugin validate .`).
- `Skill(plugin-rulebook)` targeting `./ops-kit/skills/log-triage/SKILL.md` (type: skill), run by me. This is required before finalizing under `plugin-rulebook-enforcement.md`. Each R-rule gets its own PASS, ADVISORY or FAIL line. Fix every FAIL and re-run until none remain.
- R20 sweep: not triggered, since no canonical value changed.

Step 12. Commit and ship (only if decision 6 is yes)
- Create a new branch with `Skill(starting-work)`. Do not commit on `fix/570-reference-docs-policy-wording`.
- `Skill(commit)` from W. Run by me. Raw `git commit` is not used, per `route-through-git-kit-lifecycle-skills.md`.
- Post-commit verification, run by me: `git status` (expect a clean tree for the committed paths) and `git show --stat` (compare against the intended file list).

## What is not run in this plan

- No `package_skill.py`, since plugin skills are not packaged.
- `skill-reviewer` is optional and is not part of the required gates. I can run it if you want an independent read of SKILL.md.
- Nothing is pushed or merged.
