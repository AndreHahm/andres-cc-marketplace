## Summary
Twelve workmanagement-kit skill descriptions open in the imperative instead of the third person, and several lack exclusions.

Follow-up split out of #252.

## Environment
- **Product/Service**: `plugins/workmanagement-kit/skills/*/SKILL.md` `description` fields
- **Region/Version**: branch `test/workmanagement-kit-full-pipeline` at `b0a956f9c`, checked 2026-12-01

## Reproduction Steps
1. Read the first word of each skill's `description`.
2. Check each description for a "not for ..." exclusion naming its nearest sibling.

## Expected Behavior
Descriptions are written in the third person and name the sibling skills they should not be confused with.

## Actual Behavior
Imperative openings: `development-to-pr` (Supply), `idea-to-implementation` (Deliberately promote), `linear-github-linking` (Record), `linear-github-reconciliation` (Compare), `linear-work-management` (Read), `merge-to-completion` (Coordinate), `open-item-management` (Revalidate), `pr-to-linear` (Read), `repository-gates` (Discover), `status-and-learning` (Produce), `work-linking` (Create), `work-to-development` (Validate).

Missing or weak exclusions:
- `status-and-learning` and `linear-github-reconciliation` carry no exclusion (activation-reviewer).
- `idea-to-implementation` excludes only `open-item-management`.
- `work-linking`'s "repair a broken/stale link" has no Notion/Linear qualifier, so it overlaps `linear-github-linking`.

## Impact
**Low** - style and routing clarity; no misroute has been observed.

## Additional Context
Description rewrites change routing, so they need routing evals; pair this with the negative-trigger evals issue (filed separately).
