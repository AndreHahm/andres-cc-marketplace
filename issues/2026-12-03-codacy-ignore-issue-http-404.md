## Summary
quality-kit: Codacy Cloud CLI `--ignore-issue` fails with HTTP 404 for a valid PR issue id, so rung 3 of resolving-analysis-findings is unusable

## Environment
- **Product/Service**: Codacy Cloud CLI (`codacy pull-request`), used by quality-kit's `resolving-analysis-findings` (rung 3, per-issue ignore)
- **Region/Version**: CLI 1.15.0
- **Browser/OS**: Linux

## Reproduction Steps
1. On PR #992 (head `509cb83c3`, Codacy analysis finished), read the PR's findings: `codacy pull-request gh AndreHahm andres-cc-marketplace 992 --output json`. Issues `131578593334` (Bandit_B105) and `131578593127` (Prospector_dodgy) are listed at `scripts/marketplace_ci/review_contract.py:61`.
2. Resolve each id read-only: `codacy pull-request gh AndreHahm andres-cc-marketplace 992 --issue <id>`. Both resolve to the expected file, line and rule.
3. Ignore one: `codacy pull-request gh AndreHahm andres-cc-marketplace 992 --ignore-issue <id> --ignore-reason FalsePositive --ignore-comment '<text>'`.

## Expected Behavior
The issue is ignored with reason `FalsePositive`, as the seven `--ignore-issue` runs with the numeric `resultDataId` did on PR #759 (issue #760, 2026-11-17).

## Actual Behavior
The command prints "Fetching PR issues..." and then the 404 error below, and exits 1. Both ids failed the same way. A fresh collect afterwards shows both issues still not ignored.

The id is the right one: the plain-text PR output shows the same numbers on the issue cards, and `codacy pull-request --help` in 1.15.0 says to use "the #id shown on issue cards".

## Error Details
~~~
- Fetching PR issues...
Error: Resource not found. (HTTP 404)
~~~

## Visual Evidence
None.

## Impact
**Medium**: rung 3 of `resolving-analysis-findings` (a per-issue Codacy ignore, which `CLAUDE.md` names for a genuine false positive) cannot be used. A workaround exists: on PR #992 the user fell back to a code change (renaming the flagged constant, rung 1).

## Additional Context
- Found in PR #992, on 2026-12-03.
- `references/ignore-reasons.md` in `resolving-analysis-findings` records `--ignore-issue` as verified on PR #759 and a `--reanalyze` on CLI 1.14.1. This run used 1.15.0.
- Unknown: whether 1.15.0 changed the ignore endpoint, whether the API token lacks a permission the ignore needs, or whether this was a Codacy-side outage.
- Suggested checks: retry with CLI 1.14.1; check the API token's repository permissions; try the same ignore in the Codacy UI. Once the cause is known, update the "Verified" note in `references/ignore-reasons.md`.
