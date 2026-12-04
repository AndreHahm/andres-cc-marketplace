# Finalize plan: ~/.claude/skills/standup-notes

Plan only. Nothing was executed, and nothing outside this file was written.

Assumptions:
- The skill is a personal, user-space skill (`~/.claude/skills/standup-notes/`), not part of any plugin. The user has already chosen this placement, so no placement question is needed.
- The user is happy with the content, so no Phase 4 improvement pass and no snapshot is planned. A snapshot becomes necessary only if a gate forces an edit.
- The skill-development scripts (`quick_validate.py`, `run_loop.py`) live in the skill-development skill's own directory. I have not resolved that path. `<skill-dev>` below stands for it. Resolve it before running anything.
- The `~/.claude/skills/...` path is not read during planning, per the instruction to avoid it.

Working directory for every Bash command unless stated otherwise: the worktree root `<repo>`. Every path below is absolute.

## Ordered steps

1. **Read the pre-release checklist.**
   - Command: `Read <skill-dev>/references/checklist.md`
   - Working directory: not applicable (Read tool, absolute path).
   - Runner: me. Read-only.

2. **Run the structural validator.**
   - Command: `python <skill-dev>/scripts/quick_validate.py ~/.claude/skills/standup-notes`
   - Working directory: worktree root.
   - Checks the kebab-case name, the YAML frontmatter, and the `description` (80 to 1024 characters) and `when_to_use` (up to 512) limits, with the combined cap at 1536.
   - Runner: me. Read-only.

3. **Check for broken links and orphan files (manual, by grep).**
   - Commands: `grep -n '](' ~/.claude/skills/standup-notes/SKILL.md` to list Markdown links, then confirm each relative target exists. Then `find ~/.claude/skills/standup-notes -type f` and confirm each supporting file is referenced from SKILL.md, directly or through another referenced file.
   - Working directory: worktree root.
   - Runner: me. Read-only.

4. **Run the skill's own smoke test, only if one exists.**
   - Check first: `test -f ~/.claude/skills/standup-notes/scripts/smoke_test.py`.
   - If present: `python ~/.claude/skills/standup-notes/scripts/smoke_test.py`, from the skill directory `~/.claude/skills/standup-notes`.
   - If absent: skip and say so. The smoke-test convention is for going-forward new skills, not a backfill.
   - Runner: me. It executes the skill's own script, which the user owns.

5. **Get approval for the trigger-rate check.**
   - Draft about 20 eval queries (mixed should-trigger and should-not-trigger, with concrete personal context), save as JSON to the scratchpad, then ask the user to approve the queries and the iteration cap with AskUserQuestion. The approval must come before step 6.
   - Runner: me to draft; the user approves. This is a question for the user, not a command.

6. **Run the trigger-rate check.**
   - Command: `TMPDIR=<scratchpad>/run-loop-tmp python <skill-dev>/scripts/run_loop.py --eval-set <scratchpad>/eval_set.json --skill-path ~/.claude/skills/standup-notes --model <current model id> --max-iterations <approved cap> --verbose`
   - Working directory: worktree root.
   - `TMPDIR` is set outside any project, because the script refuses a temp directory inside a project.
   - Pass criterion: trigger rate of at least 80%.
   - Model calls are made, so the step runs only after step 5's approval.
   - Results and the HTML report quote the queries verbatim. Redact anything personal before sharing them.
   - If `best_description` differs from the current one, ask the user before applying it. Applying it edits SKILL.md, and the user has said the content is settled.
   - Runner: me, after approval.

7. **Restart Claude Code and test activation in a fresh session.**
   - The user runs `claude` in a separate terminal and types natural trigger phrases (not the skill name). Then they confirm the skill fires, and that unrelated prompts do not fire it.
   - The skill docs say restarting is needed, because `/clear` does not flush skill caches.
   - Runner: ask the user. I cannot start a new session.

## Not run, with reasons

- **`claude plugin validate .`**: not applicable. The skill is not in a plugin, so there is no `.claude-plugin/plugin.json` to validate.
- **`plugin-rulebook` (R1 to R37) compliance**: not applicable. The repo's enforcement rule covers plugin components. The skill's "Before Packaging" step names it, but nothing is being packaged or shipped in a plugin. This is disclosed here rather than skipped silently.
- **`package_skill.py` (`.skill` file)**: not run. Packaging is not needed for a personal skill used in place. Ask the user only if they want a distributable `.skill` file.
- **Eval viewer and `generate_review.py`**: not launched. There is no benchmark run, so there is no viewer process to stop.
- **Baseline and benchmark runs (Phase 3)**: not planned. The skill is already written and the user is satisfied with it. Phase 3 is for validating a skill during its own creation.
- **Editing the Testing & Validation section**: not planned. Add it only if the user wants a dated run record kept in the skill.

## Done when

- Steps 2 and 3 pass with no errors.
- Step 4 passes, or is recorded as not applicable.
- Step 6 reaches at least 80% trigger rate, or the user accepts the gap.
- Step 7 confirms activation in a fresh session.
- Nothing was edited in the skill unless the user approved an edit.
