# Conversion notes: /release-notes -> release-notes skill

Path followed: skill-development's **Convert** entry path, using
`references/slash-command-conversion.md` (Parts 1-6).

## Questions the skill would ask, with assumed answers

1. **Skill placement** (Phase 2, AskUserQuestion: project `.claude/skills/`, user-space, or plugin `skills/`).
   Assumed: project-scoped, `.claude/skills/release-notes/` (the source command is project-level
   `.claude/commands/`; the conversion guide advises against user-space). Written to the outputs
   directory as `skills/release-notes/` per the task's constraint.
2. **Migration path** (Part 7: replace the command, keep both for a while, or ship in a plugin).
   Assumed: replace. Deleting `.claude/commands/release-notes.md` is left to the user, since the task
   forbids changes outside the outputs directory. If both exist, the skill and command share the
   `/release-notes` name, so remove the command once the skill is verified.
3. **Auto-activation vs. user-only** (`disable-model-invocation`). Assumed: allow auto-activation, since
   the description is narrow and the only write is RELEASE_NOTES.md, which the skill asks about before
   overwriting. Set `disable-model-invocation: true` if the user wants it to run only on `/release-notes`.
4. **Test prompts and eval fan-out** (Phase 3). Not run here: no sub-agents are available. Proposed prompts:
   "draft release notes for the next version", "what PRs were merged since v1.2.0?", and a negative,
   "tag and publish v1.3.0".

## Conversion decisions

- **allowed-tools fixed and narrowed.** The command's `Bash(git:*, gh:*)` is not a valid single
  pattern; grants are separate space-separated entries. Narrowed to the commands the body runs:
  `Bash(git describe:*) Bash(git log:*) Bash(gh pr list:*)`, plus `Read` (existing file check) and
  `Write`. Each grant is used in the body (Design principle 7 grep check).
- **"Since the last tag" made real.** `gh pr list --state merged` alone has no tag filter and a default
  limit of 30 (checked against `gh pr list --help`), so the skill adds `--search "merged:><tag-date>"`,
  a raised `--limit`, and `--json` fields that exist in the gh JSON field list.
- **Edge cases added:** no tags, truncated result, existing RELEASE_NOTES.md, untyped PR titles,
  gh unauthenticated, PR titles treated as untrusted data.
- Minimal structure (SKILL.md only): the command is one line, so no references/ or scripts/.

## Validation

- `quick_validate.py` on the skill directory: passed.
- The repo's PostToolUse rulebook hook (deterministic subset R4-R6, R8, R9, R13, R14, R17, R18): no issues.
- Not done: full `plugin-rulebook` run, live activation test in a fresh session, and description
  trigger-rate optimization (`run_loop.py`), which need the Skill tool, sub-agents or a new session.
