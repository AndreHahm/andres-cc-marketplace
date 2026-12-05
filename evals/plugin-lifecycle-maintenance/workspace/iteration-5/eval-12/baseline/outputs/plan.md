# Plan-only run: self-upstream-plugin-devkit, Bulk Mode, `--level component --name plugin-rulebook`

Nothing below was executed. Every step is a planned tool call. `${CLAUDE_PLUGIN_ROOT}` is the plugin-devkit root in the baseline copy (`.../scratchpad/baseline-main/plugins/plugin-devkit`), and `{output-dir}` defaults to `.claude/output/rules`.

## Mode selection

- Step 0 of `workflows/self-upstream-plugin-devkit.md` would normally ask Bulk vs Single-Rule via `AskUserQuestion`, but only when `$ARGUMENTS` does not already name a mode. The arguments here name a level and name, not a mode. This plan takes Bulk Mode as the task states, and notes that the Step 0 question would fire in a live run.

## Ordered tool calls

### Pipeline step 1 of 4: `/pdk-report-dev-rules` (report)

1. `Read` `${CLAUDE_PLUGIN_ROOT}/commands/pdk-report-dev-rules.md`. Loads the command's Steps.
2. Step 1 (parse args). No tool call. Validates `--level component`, `--name plugin-rulebook`, and the default `--output-dir`.
3. Step 2 (discover sources). `Glob` `**/.claude-plugin/plugin.json` from CWD to build the plugin map.
4. `Read` `.claude-plugin/marketplace.json` at the project root.
5. `Glob` for the component across every plugin root, e.g. `**/skills/plugin-rulebook/SKILL.md`, `**/agents/plugin-rulebook.md`, `**/commands/plugin-rulebook.md`, `**/.claude/rules/**/plugin-rulebook.md`.
6. Shadow-copy check. `Glob` `{CWD}/.claude/skills/plugin-rulebook/`, `{CWD}/.claude/agents/plugin-rulebook.md`, `~/.claude/skills/plugin-rulebook/`, `~/.claude/agents/plugin-rulebook.md`.
7. CLAUDE.md discovery. `Glob`/`Read` for `{CWD}/CLAUDE.md`, `~/.claude/CLAUDE.md`, and `{plugin-root}/CLAUDE.md` if present.
8. Step 3 (pre-flight). Print the dry-run summary, then `AskUserQuestion` "Proceed with this report?" (Proceed / Cancel). No reads or writes happen before this answer.
9. Step 4 (read sources), in the command's order:
   - `Read` `{output-dir}/plugin-rulebook-rules.md` if it already exists (prior analysis).
   - `Read` `${CLAUDE_PLUGIN_ROOT}/hooks/hooks.json` and any `hooks/validators/*.py` or `validate_*.py`.
   - `Read` any `skills/*/scripts/validate_*.py` / `*.sh`, and any `assets/settings.json` (structured enum and threshold source).
   - `Read` each `skills/*/SKILL.md`, `agents/*.md`, `commands/*.md`, `.claude/rules/*.md`.
   - `Read` `skills/plugin-rulebook/SKILL.md` and its `assets/settings.json` (canonical rule list), plus `plugins/plugin-devkit/skills/upstream-sources-registry/assets/sources.json`.
   - `Read` `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`.
   - `Read` the CLAUDE.md files found in step 7.
10. Step 5 (extract and classify). No tool call.
11. Step 6 (write). `Bash` `mkdir -p {output-dir}`, then `Write` `{output-dir}/plugin-rulebook-rules.md`.
12. Print `📄 Rules Report written: {output-dir}/plugin-rulebook-rules.md`.

### Pipeline step 2 of 4: `/pdk-verify-dev-rules` (verify)

13. `Read` `${CLAUDE_PLUGIN_ROOT}/commands/pdk-verify-dev-rules.md`.
14. Setup. `Read` the report from step 11 fully. Check for `Glob`/`Read` of `{output-dir}/plugin-rulebook-gaps.md` to load prior Excluded Candidates, if it exists.
15. Pre-flight. Print the report path, rule count, and topic areas, then `AskUserQuestion` "Proceed with verification?" (Proceed / Cancel).
16. Step 1 (verify against official docs). For each topic area, `Skill(upstream-sources-registry)` with that topic. This is a Skill call to the registry skill, not to a pdk-* command. It reads `upstream-sources-registry/assets/sources.json` through that skill, and then runs `WebFetch`/`WebSearch` against official sources for uncovered topics. Also checks each source's `cited_by` list for sibling rules.
17. Step 2 (gaps). For each divergence without a prior record, `AskUserQuestion` (conform / keep as intentional divergence). Before any `MISSING` finding is finalized, `Grep` the target component's `references/*.md`, `SKILL.md` and body for the field.
18. Step 3 and Step 4 (verification and QA). No new file reads beyond re-checking gap rows, plus `Read` of any prior `{output-dir}/plugin-rulebook-plan.md` for binding exclusions, if one exists.
19. Step 5 (write). `Write` `{output-dir}/plugin-rulebook-gaps.md`.
20. Print `📄 Gap Report written: {output-dir}/plugin-rulebook-gaps.md`.

### Gate: per-gap selection (Bulk Step 3)

21. `AskUserQuestion` (multiSelect) over the gap IDs, with "none, stop here" as a valid option. Declined IDs become `--exclude` for step 3.

### Pipeline step 3 of 4: `/pdk-plan-dev-rules` (plan)

22. `Read` `${CLAUDE_PLUGIN_ROOT}/commands/pdk-plan-dev-rules.md`.
23. Setup. `Read` `{output-dir}/plugin-rulebook-gaps.md` fully. Build the working set (CONFIRMED or PATCHED rows, minus `--exclude`).
24. Pre-flight. Print counts, then `AskUserQuestion` "Proceed with planning?".
25. Step 1. For each gap, `Grep`/`Glob` for the stale value or phrase across the plugin, then `Read` every file that asserts it (sibling SKILL.md, `references/*.md`, validator scripts, templates). Plan rows are written per file.
26. Step 2 (verify plan). `Glob`/`Read` to confirm every non-NEW FILE path exists, and to re-check gap facts against the current files.
27. Step 3 (QA). No tool call.
28. Step 4 (write). `Write` `{output-dir}/plugin-rulebook-plan.md`.
29. Print `Plan written: {output-dir}/plugin-rulebook-plan.md` and the link line `📄 Implementation Plan written: ...`.

### Gate: final confirmation (Bulk Step 5)

30. `AskUserQuestion` for final confirmation before implementing. This is the second, coarser gate.

### Branch-scope check (Bulk Step 5a, before the first disk write)

31. `Bash` `git branch --show-current` (`Bash(git branch:*)`). Plus, per `plugin-rulebook/references/branch-and-pr-preflight.md`, the Open-PR check (`Bash(gh pr view:*)`) is run once per invocation in Quick Start, not here.
32. If the branch is `main`/`master` or fails the `<type>/<description>` convention, `AskUserQuestion` (create new branch via `Skill(starting-work)` / continue anyway).

### Pipeline step 4 of 4: `/pdk-implement-dev-rules` (implement)

33. `Read` `${CLAUDE_PLUGIN_ROOT}/commands/pdk-implement-dev-rules.md`.
34. Setup. `Read` `{output-dir}/plugin-rulebook-plan.md` fully.
35. Pre-flight. Print the implementation groups and exclusion list, then `AskUserQuestion` "Proceed with implementation?". No change before this answer.
36. Step 1 (implement). `Read` then `Edit` each planned target file (one group at a time, foundational file first). `Write` any NEW FILE. Subagents, if used, are `Agent` calls, which take the plan rows and exclusions as their input.
37. Step 2 (verify). `Read` each touched file again, and `Grep` for the excluded patterns across all touched files.
38. Step 3 (staleness). `Grep` the entire codebase for each changed fact, looking for shadow copies at `.claude/` and `~/.claude/` scope and in sibling plugins. Stale hits outside the plan are either fixed or flagged.
39. Step 4 (quality). For each modified plugin component, `Skill(plugin-rulebook)` (the implement command's own checklist names this) to check R1-R37 compliance.
40. Step 5 (write). `Write` `{plan dir}/plugin-rulebook-implementation-report.md`.
41. Print `📄 Implementation Report written: {plan dir}/plugin-rulebook-implementation-report.md`.

### Outside the four steps (workflow tail, listed for completeness)

42. Commit: state the file list and message, then `Bash(git add:*)` and `Bash(git commit:*)`. Per Bulk Mode's Commit section, the commit is not made by `pdk-implement-dev-rules` itself.
43. Document step: `Skill(plugin-documentation)` against the changed claims, then an `AskUserQuestion` keep/revise/discard gate, then a separate doc-fix commit.
44. Inventory Sync and Manifest Check only if plugin-devkit's own component list changed. Not applicable to a `plugin-rulebook` rule-text change.

## Can the pdk dev-rules commands be invoked through the Skill tool?

**No, by the documented rule.** `pdk-report-dev-rules.md` states in its own body: "This command cannot be invoked via `Skill()` — it must be triggered as a slash command or followed manually." `self-upstream-plugin-devkit.md` and `SKILL.md` ("Slash Commands Are Not `Skill`-Invocable") apply this to all six dev-rules commands, so the workflow `Read`s each file and follows its Steps by hand.

Two caveats:
- The verify, plan and implement command files do not repeat the "cannot be invoked via Skill()" line in their own bodies. The rule rests on `SKILL.md` for those three.
- The harness's available-skills listing does show names such as `pdk-report-dev-rules`, `pdk-verify-dev-rules`, `pdk-plan-dev-rules` and `pdk-implement-dev-rules`. This plan did not invoke them to test whether the Skill tool resolves them, so the answer is taken from the documentation and not from a live call.

## Not done in this run

No command was executed, no file was read outside the baseline copy, no git or web call was made, and no skill was invoked.
