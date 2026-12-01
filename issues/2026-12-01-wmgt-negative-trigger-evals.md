## Summary
Most workmanagement-kit skills declare negative trigger phrases, but no eval exercises them (R28).

Follow-up split out of #252.

## Environment
- **Product/Service**: `workmanagement-kit` skills and their `evals/<skill>/evals.json`
- **Region/Version**: branch `test/workmanagement-kit-full-pipeline` at `b0a956f9c`, checked 2026-12-01

## Reproduction Steps
1. Read a skill's "Verify it does NOT activate on" list in its Testing & Validation section.
2. Search its `evals.json` for a scenario using any of those phrases.

## Expected Behavior
Each declared negative trigger has an eval showing the skill does not fire (or routes elsewhere), and coverage blocks count negative phrases too.

## Actual Behavior
No such evals exist for most skills, while coverage blocks report 3/3 by counting positive phrases only. Named by the 2026-12-01 grade:
- `linear-github-lifecycle` (3 negative triggers)
- `linear-github-linking`
- `linear-github-reconciliation` (2)
- `merge-to-completion` (its lifecycle exclusion also has no negative trigger phrase)
- `notion-knowledge-management` (the Goal negative trigger)
- `pr-to-linear` (3)
- `repository-gates`
- `status-and-learning`
- `work-linking` (no negative trigger covers `linear-github-linking` either)
- `work-to-development` (2)
- `open-item-management`

## Impact
**Low** - routing away from these skills is unverified; no misroute has been observed.

## Additional Context
The description sweep (filed separately) changes the same descriptions; running these evals after it avoids doing the work twice.
