## Summary
`plugin-integration-intake` has three Minors from the 2026-12-01 security review of its classify operation.

Follow-up split out of #252.

## Environment
- **Product/Service**: `plugins/workmanagement-kit/skills/plugin-integration-intake/SKILL.md`
- **Region/Version**: branch `test/workmanagement-kit-full-pipeline` at `b0a956f9c`, checked 2026-12-01

## Reproduction Steps
Found by review (`security-reviewer`); not reproduced at runtime.

## Expected Behavior
1. The classify evidence file is bound to the preview the user approved (for example by hash), or the skill discloses that it is not.
2. The ambiguous-target dispatch follows classify step 4's preview rules.
3. Quick Start step 3 says that query and classify follow their own contracts.

## Actual Behavior
1. The evidence file is not hash-bound to the approved preview, and this is not disclosed.
2. The ambiguous-target dispatch does not reference step 4's preview rules.
3. Quick Start step 3 does not mention the query and classify contracts.

## Impact
**Low** - the review rated these Minor; no exploit path was found.

## Additional Context
Separate from #905, which covers the batch-hash Minors deferred from PR #505.
