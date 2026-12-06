## Summary
git-kit: create-pr and cross-model-review SKILL.md sit at the top of R13's soft band, and create-pr's labels grant is broader than its one use

## Environment
- **Product/Service**: git-kit plugin (`create-pr`, `cross-model-review`)
- **Region/Version**: branch `feat/878-decide-open-items-once-fewer-pushes`, head `41d6be337c934ccab3482d06ea98b85153f15dd4`
- **Browser/OS**: n/a

## Reproduction Steps
1. Count lines: `plugins/git-kit/skills/create-pr/SKILL.md` (487) and `plugins/git-kit/skills/cross-model-review/SKILL.md` (489).
2. Read create-pr's `allowed-tools` (line 9): it grants `Bash(gh api repos/*/labels/*:*)`.
3. Read the shared bypass-attestation protocol (`plugins/git-kit/references/git-bypass-attestation-protocol.md`, step 4): the grant is used only for a GET existence check of a label.

## Expected Behavior
- Both SKILL.md files leave room below R13's 490-line warning tier, so the next change does not need a trim first.
- The labels grant covers only the GET the protocol runs.

## Actual Behavior
- create-pr is 3 lines and cross-model-review 1 line below the 490 warning tier (soft warning above 300); every new line needs a trim first.
- `Bash(gh api repos/*/labels/*:*)` admits any HTTP method on label endpoints (a prefix grant cannot pin the method); the protocol itself notes it is broader than its use.

## Error Details
~~~
plugin-rulebook-checker / skill-reviewer (Minor): R13 / C1-size, create-pr SKILL.md 487 lines, cross-model-review SKILL.md 489 lines
security-reviewer (Minor): permission-risk, create-pr SKILL.md:9, labels grant matches any method
~~~

## Visual Evidence
None.

## Impact
Low: non-blocking findings. The size leaves no headroom for later edits; the grant is a pre-approved write surface on label endpoints that no step uses.

## Additional Context
Found in PR #1030 (CI `Codex delta review`, run 47639708615, head `41d6be337c934ccab3482d06ea98b85153f15dd4`).
- PR: https://github.com/AndreHahm/andres-cc-marketplace/pull/1030
- Reviewers: plugin-rulebook-checker and skill-reviewer (R13 size), security-reviewer (labels grant)
- Severity: Minor (all three); no review thread (check output only)
- The labels grant is already on `main`; the size reached this level through PR #1030 and its R13 trims (500 to 487, 494 to 489).
