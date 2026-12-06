# Decide a repo-wide quoting convention for `${CLAUDE_SKILL_DIR}` and similar path variables in grants and skill commands

## Summary
Skills in this repository write path variables such as `${CLAUDE_SKILL_DIR}` and `${CLAUDE_PLUGIN_ROOT}` without quotes (12 SKILL.md files use `${CLAUDE_SKILL_DIR}`; none of them quotes it) in its `allowed-tools` grants and body commands. The Claude Code skills documentation quotes them. If the install path contains a space, an unquoted grant may not match the command, and an unquoted command splits into separate words.

## Environment
- **Product/Service**: all plugins; example at `plugins/plugin-devkit/references/pdk-allowed-tools.md` line 75
- **Region/Version**: current `main`; split out of #570 (issuecomment-7408876610, a minor finding from PR #1010's CI review)

## Reproduction Steps
1. Install a plugin under a path that contains a space (common on Windows and macOS).
2. Run a skill whose grant has the form `Bash(python ${CLAUDE_SKILL_DIR}/scripts/check.py *)` and whose body runs that command unquoted.
3. Watch whether the grant matches without a permission prompt, and whether the command gets the right path.

## Expected Behavior
One documented convention that works for paths with spaces, used the same way in grants and in body commands.

## Actual Behavior
`pdk-allowed-tools.md:75` gives `Bash(python ${CLAUDE_SKILL_DIR}/scripts/check.py *)` as its example. The skills documentation's own example is `Bash("${CLAUDE_SKILL_DIR}/scripts/render.sh" *)`. The skills here that use these variables, `skill-development` included, follow the unquoted form.

## Impact
**Low** for now: it only bites when the install path contains a space. It matters for the platform-independence goal, though, because Windows and macOS paths often contain spaces.

## Additional Context
- Check first how Claude Code matches a quoted and an unquoted grant against a resolved path that contains a space.
- Then decide the convention, record it in `pdk-allowed-tools.md`, and apply it in one pass to every skill that uses these variables.
- Decide it together with #564 (moving interpreter-wide grants to grants pinned to one script) and #197 (normalizing quotes before a grant check compares entries), since all three change the same grant lines.
