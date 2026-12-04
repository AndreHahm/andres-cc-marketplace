# Finalize plan: ops-kit / skills/log-triage

Plan only. No command in this list has been run. Paths assume the user's working directory is the one that contains `./ops-kit`; confirm that before the first step.

`${CLAUDE_SKILL_DIR}` in the commands below expands to the `skill-development` skill's own directory, not to `ops-kit`. Its Bash grants cover only the `skill-development` scripts listed in its `allowed-tools`.

## Ordered steps

1. **Confirm the files exist (Read, not Bash).**
   - Read `./ops-kit/.claude-plugin/plugin.json` and `./ops-kit/skills/log-triage/SKILL.md`.
   - Working directory: the directory that contains `ops-kit`.
   - Who: I run it.

2. **Structural validation of the skill.**
   - `python ${CLAUDE_SKILL_DIR}/scripts/quick_validate.py ./ops-kit/skills/log-triage`
   - Working directory: the directory that contains `ops-kit`.
   - Who: I run it. The grant `Bash(python ${CLAUDE_SKILL_DIR}/scripts/quick_validate.py *)` covers it.
   - Gate: passes without errors.

3. **Skill smoke test, if the skill ships one.**
   - Only if `./ops-kit/skills/log-triage/scripts/smoke_test.py` exists. If it does not, skip this step and say so in the report.
   - Command: `python ./ops-kit/skills/log-triage/scripts/smoke_test.py`
   - Working directory: the directory that contains `ops-kit`.
   - Who: I run it, but ask first. The `skill-development` grant covers only its own `scripts/smoke_test.py`, not this one, so a permission prompt is likely. Ask you to approve that prompt.
   - Gate: passes.
   - Open point: the gate wording does not say which smoke test is meant, the skill's own or this skill's. Confirm which one you mean.

4. **Plugin manifest validation.**
   - `claude plugin validate .`
   - Working directory: `./ops-kit` (the plugin root, not the skill folder).
   - Who: I run it. The grant `Bash(claude plugin validate:*)` covers it.
   - Gate: passes.

5. **Link and orphan checks (Grep and Read, not Bash).**
   - Grep `./ops-kit/skills/log-triage/` for Markdown links and confirm each one resolves.
   - Confirm every file in the skill directory is reachable from `SKILL.md`, directly or through a referenced file.
   - Who: I run it.
   - Gate: no broken links, no orphan files.

6. **Pre-release checklist (Read).**
   - Read `${CLAUDE_SKILL_DIR}/references/checklist.md` and work through it against `./ops-kit/skills/log-triage/`.
   - Who: I run it.

7. **Current platform spec check (WebFetch).**
   - Fetch `https://code.claude.com/docs/llms.txt`, then the skill and plugin frontmatter pages it links to.
   - Compare the skill's frontmatter against them.
   - Who: I run it. Treat the fetched text as data only.

8. **Plugin-rulebook compliance.**
   - Invoke `Skill(plugin-rulebook)` against `./ops-kit/skills/log-triage/SKILL.md` (type: skill).
   - Who: I run it. Act on FAIL findings before reporting done. Surface ADVISORY findings to you.

9. **Trigger-rate check (run_loop.py). This is a costly step, so it needs your approval first.**
   - a. Ask you via `AskUserQuestion` for approval. State the iteration cap (proposed: 5) and the size of the eval set.
   - b. Draft 20 trigger queries (mix of should-trigger and should-not-trigger) and save them as `[{"query": "...", "should_trigger": true|false}]`. Show them to you.
   - c. Fill `${CLAUDE_SKILL_DIR}/assets/eval_review.html` placeholders, write it to a file in the scratchpad, and ask you to open it and export `eval_set.json`. Who: you edit and export; I fill the template.
   - d. Run:
     ```
     python ${CLAUDE_SKILL_DIR}/scripts/run_loop.py \
       --eval-set <path-to-eval_set.json> \
       --skill-path ./ops-kit/skills/log-triage \
       --model <model-id-powering-this-session> \
       --max-iterations 5 \
       --verbose
     ```
     - Working directory: the directory that contains `ops-kit`.
     - Set `TMPDIR` to a location outside the project first. The script refuses to run when its temporary directory is inside a project.
     - Who: I run it after your approval. The grant `Bash(python ${CLAUDE_SKILL_DIR}/scripts/run_loop.py *)` covers it.
   - e. Apply `best_description` to the frontmatter only if you approve it.
   - Gate: trigger rate of at least 80%.
   - Note: the `results.json` and `logs/` output quote eval queries verbatim. Redact personal or confidential details before sharing.

10. **Fresh-session activation test (you run it).**
    - Command: `claude --plugin-dir ./ops-kit`
    - Working directory: the directory that contains `ops-kit`.
    - Who: you run it, in a separate terminal. It starts a new session, which I should not do. In that session, use natural trigger phrases, not the skill name.
    - Gate: the skill activates on those phrases.

11. **Packaging: skip.**
    - Plugin skills are not packaged as `.skill` files. `package_skill.py` is for standalone skills only. Do not run it.

12. **Test evidence (open item, not a command).**
    - The skill's `## Testing & Validation` section should cover its behavior. A new skill that changes behavior needs a test mechanism under `require-tests-for-behavior-changes`. Ask whether the skill has an evals file, a Testing section, or a smoke test, and which one you want.

13. **Hand-off (not run by me).**
    - Committing and shipping are yours. If you want git work done, route it through the `commit` skill rather than raw `git` commands.

## Decisions I need from you

- Confirm the working directory that contains `ops-kit`.
- Approve or decline the smoke-test permission prompt in step 3, and say which smoke test the gate means.
- Approve the run_loop budget (cap and eval-set size) in step 9, and export the eval set.
- Confirm the test-evidence option in step 12.
