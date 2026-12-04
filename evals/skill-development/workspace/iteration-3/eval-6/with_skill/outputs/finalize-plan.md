# Finalize Plan: standup-notes skill (plan only, nothing executed)

Source methodology: `plugins/plugin-devkit/skills/skill-development/SKILL.md`, its "Testing & Validation" quality gates and its "Before Packaging" section.

Scope notes:
- The skill lives at `~/.claude/skills/standup-notes/` (user-space, not in a plugin). Plugin-only gates (`claude plugin validate`, plugin-rulebook) are therefore out of scope unless you want them.
- I did not read the skill's files for this plan, as instructed. Every branch marked "if" below depends on facts I have not checked (whether `scripts/smoke_test.py` exists, description lengths, whether `references/` exists).
- Nothing in this plan touches the repository. No commit, branch or PR is involved.
- Abbreviations: `SK` = `~/.claude/skills/standup-notes`, `SD` = `<repo>/plugins/plugin-devkit/skills/skill-development`, `WT` = `<repo>`, `SCRATCH` = `<scratchpad>`.

## Ordered steps

1. **Read the skill's SKILL.md and list its directory contents.**
   - Cwd: `WT`. Use absolute paths in Read and Glob.
   - Who: I run it (read-only).
   - Purpose: confirm frontmatter fields (`name`, `description`, `when_to_use`), whether `scripts/`, `references/` or `assets/` exist, and whether any Markdown links need checking.

2. **Check frontmatter size and format.**
   - Cwd: `WT`.
   - Who: I run it (read-only, by hand from step 1's read, unless step 3 covers it).
   - Checks: `name` is kebab-case and is not a reserved word, `description` is 80–1024 characters, `when_to_use` is at most 512 characters, the two combined are at most 1536, the description is third-person, and the YAML values are quoted where they contain colons.

3. **Run the quick validator.**
   - Command: `python SD/scripts/quick_validate.py SK`
   - Cwd: `WT`.
   - Who: I run it. It is read-only.
   - Gate: passes without errors. If it reports errors, fix them in step 9 and rerun.

4. **Smoke test (only if the skill has one).**
   - Command, if `SK/scripts/smoke_test.py` exists: `python SK/scripts/smoke_test.py`
   - Cwd: `SK`.
   - Who: I run it.
   - If the file does not exist: ask you (AskUserQuestion) whether to add one or to record this gate as not applicable. Adding a file is a scope decision for you, so I do not add it on my own.

5. **Check links and reachability inside the skill directory.**
   - Method: Grep for Markdown link patterns (`](`) under `SK`, then Glob `SK/**` and compare against what `SKILL.md` references.
   - Cwd: `WT`, absolute paths.
   - Who: I run it. No shell command is needed.
   - Gate: every link resolves, and every file is reachable from `SKILL.md` directly or through a referenced file. An unreferenced file is an orphan to report or remove.

6. **Activation trigger rate (gate: at least 80% via `run_loop.py`).**
   1. Write 20 trigger eval queries, about 10 that should trigger and 10 that should not, as JSON `[{"query": "...", "should_trigger": true|false}]`. Use specific, realistic phrasing with personal context. Save to `SCRATCH/eval-set-draft.json`. Who: I write it.
   2. Build the review page: read `SD/assets/eval_review.html`, substitute `__EVAL_DATA_PLACEHOLDER__`, `__SKILL_NAME_PLACEHOLDER__` and `__SKILL_DESCRIPTION_PLACEHOLDER__`, and write the result to `SCRATCH/eval_review.html`. Who: I write it. Do not write it into the repository.
   3. Ask you to open `SCRATCH/eval_review.html`, edit the queries, and export `eval_set.json`. Who: you. The output goes to `SCRATCH/eval_set.json`.
   4. AskUserQuestion before the loop starts. State the iteration cap (proposed: 5) and the number of queries (20). The loop makes model calls and costs tokens. Who: I ask, you decide.
   5. Run the loop, after approval:
      `TMPDIR=SCRATCH/run-loop-tmp python SD/scripts/run_loop.py --eval-set SCRATCH/eval_set.json --skill-path SK --model claude-haiku-5-5 --max-iterations 5 --verbose --results-dir SCRATCH/run-loop-results`
      - Cwd: `SCRATCH`.
      - Who: I run it, after step 4's approval.
      - `TMPDIR` must sit outside any project directory, or the script refuses to run. Results go to scratchpad, not the repository root.
   6. Read the JSON output for the trigger rate and `best_description`. If the rate is below 80%, report it and ask before changing anything.
   7. Apply `best_description` to the frontmatter only with your approval. Before editing, snapshot the skill: `cp -r SK SCRATCH/standup-notes-snapshot`. Expect a shell approval prompt for the copy. Who: I do the copy and edit after you approve the diff.
   8. Redact personal details from `SCRATCH/run-loop-results`, since results quote queries verbatim, before sharing anything.

7. **Fresh-session activation check.**
   - Who: you. Open a new Claude Code session (I cannot start one), then type natural trigger phrases, not the skill name, and confirm the skill activates.
   - Gate: the skill activates on your phrasing. Report any miss back to me.

8. **Re-run the validator after any edit.**
   - Command: `python SD/scripts/quick_validate.py SK`
   - Cwd: `WT`.
   - Who: I run it.
   - Only needed if steps 6–9 changed the skill.

9. **Checklist pass.**
   - Read `SD/references/checklist.md` (the pre-release checklist) and check it against `SK`.
   - Who: I run it by reading the checklist and grepping the skill. Any fix found here is a follow-up edit to `SK`, with your approval.

10. **plugin-rulebook.**
    - Rule enforcement covers plugin components. This skill is user-space and not inside a plugin, so the rulebook may not apply.
    - Who: I ask you (AskUserQuestion) whether to run it anyway, and report N/A if you decline.

11. **`claude plugin validate .` — not applicable.**
    - The skill is not part of a plugin. I do not run it. I note the skip in the final report.

12. **Packaging (optional).**
    - Only if you want a `.skill` file. The skill already works from `~/.claude/skills/`, so packaging is probably unnecessary.
    - Command: `python SD/scripts/package_skill.py SK`
    - Cwd: `SCRATCH`. Running from scratchpad keeps any output out of the repository root. Check the output location first, since I have not verified where the script writes.
    - Who: I ask first (AskUserQuestion). I run it only on your yes.

13. **Restart Claude Code after the final edit.**
    - The skill-cache quirk means `/clear` may not refresh skills.
    - Who: you.

14. **Cleanup.**
    - Leave `SCRATCH` alone unless you ask me to remove it. Do not run `rm -rf` on the repository.
    - Who: I offer, you decide.

## Not planned

- Phase 3 baseline evals and `skill-tester` benchmarking. The Testing & Validation gates do not require them, and they would start a fan-out you have not approved. Ask if you want them.
- Any repository change, commit, or PR.

## Open questions for you

1. Does the skill have `scripts/smoke_test.py`? If not, add one or mark that gate N/A?
2. Approve the trigger-rate loop, with a cap of 5 iterations on 20 queries?
3. Run plugin-rulebook, even though the skill is not in a plugin?
4. Do you want a packaged `.skill` file?
