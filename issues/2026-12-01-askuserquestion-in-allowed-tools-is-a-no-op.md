## Summary
Skills and commands list `AskUserQuestion` in `allowed-tools`, where the grant has no effect

## Environment
- **Product/Service**: frontmatter of skills and commands across the marketplace; first flagged on git-kit's `cross-model-review` (`plugins/git-kit/skills/cross-model-review/SKILL.md`, line 15)
- **Region/Version**: `main` at `6eff0e2cdcc4b9ac73a722e830d82bb670a9fba5`; found in PR #943 (Codex delta review, round 11, head `49e2bf6f00d787dc617391dc73e7b6c527c09575`, finding `codex-delta-142505364112-AA`, reviewer `skill-reviewer`, severity Minor, not blocking)
- **Browser/OS**: any

## Reproduction Steps
1. Run `grep -l '^allowed-tools:.*AskUserQuestion' plugins/*/skills/*/SKILL.md plugins/*/commands/*.md`.
2. At least 71 files match on a one-line `allowed-tools` value (analysis-kit 20, plugin-devkit 14, workmanagement-kit 14, codex-kit 13, git-kit 9, github-actions-kit 1); a multi-line list is not counted.

## Expected Behavior
`allowed-tools` lists only tools whose pre-approval changes something. `plugin-rulebook`'s `references/frontmatter-corrections.md` records that `AskUserQuestion` is always callable and that listing it "has no effect", to be reported as ADVISORY.

## Actual Behavior
The grant is listed in many components, so every reviewer pass that applies the correction raises it again as a finding on whichever file a PR happens to touch (here `cross-model-review`, where PR #943 did not add it: it is already on `main`).

## Error Details
~~~
No error: a redundant grant, reported as a Minor review finding.
~~~

## Visual Evidence
None.

## Impact
Low: no behavior change either way. The cost is repeated review noise on unrelated PRs. A single sweep (remove the entry everywhere, sync the `.claude/` mirrors, re-run the smoke tests that check grants) settles it, or the rulebook could stop reporting it if the entry is kept on purpose.

## Additional Context
- Found in PR #943, out of that PR's scope (pre-existing on `main`), so filed instead of fixed there.
- Check each component's smoke test before removing: some assert their `allowed-tools` content.
