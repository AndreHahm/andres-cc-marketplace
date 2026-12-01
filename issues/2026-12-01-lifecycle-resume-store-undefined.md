## Summary
`linear-github-lifecycle`'s Resume Behavior persists per-Issue state but names no storage location, and the skill has no write grant.

Follow-up split out of #252.

## Environment
- **Product/Service**: `plugins/workmanagement-kit/skills/linear-github-lifecycle/SKILL.md`, section "Resume Behavior"
- **Region/Version**: branch `test/workmanagement-kit-full-pipeline` at `b0a956f9c`, checked 2026-12-01

## Reproduction Steps
1. Read "Resume Behavior": it says to persist, per Issue, the current phase, repository/branch/PR identity, provider, policy profile, confirmation state, evidence, invalidations, unresolved items and the resume point.
2. Look for where that state is stored, and check `allowed-tools`.

## Expected Behavior
The skill names where resume state lives and holds the grant needed to write it, or resume is documented as derived from existing records with nothing persisted.

## Actual Behavior
No store is named. `allowed-tools` is `Read`, `AskUserQuestion` and `Skill(...)` entries only, with no `Write` or `Edit`.

## Impact
**Medium** - two Major findings (skill-reviewer, completeness-reviewer): the resume claims are not backed by any mechanism.

## Additional Context
Needs a design decision first. Options:
- store it on the Linear Issue through `linear-github-linking`'s `git-github-evidence` array (already read on resume),
- a local state file with a scoped write grant,
- derived-only resume: rebuild the state from Linear, Git and GitHub on each run and persist nothing.

Related Minor: the resume logic hard-codes `merge-to-completion` step numbers.
