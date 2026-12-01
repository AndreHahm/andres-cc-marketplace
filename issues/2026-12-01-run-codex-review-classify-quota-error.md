## Summary
`run-codex-review` reports an OpenAI quota error as an unclassified failure, and CI's job log cuts off the error line that names it.

## Environment
- **Product/Service**: Marketplace CI, Codex delta review (`scripts/marketplace_ci/review.py`)
- **Region/Version**: GitHub Actions ubuntu runner, `CODEX_KIT_REVIEW_MODEL=gpt-6-luna`
- **Browser/OS**: n/a

## Reproduction Steps
1. Let CI's `OPENAI_API_KEY` reach its plan or billing limit.
2. Push to any PR so the Codex delta review runs.
3. Read the failed step's log, then the `codex-review-result` artifact.

## Expected Behavior
- A catalogue entry (for example `quota_exceeded`) matches `Quota exceeded` and explains it plainly: CI's OpenAI key hit its plan or billing limit; top up or wait, then rerun; this is not a problem in the PR.
- The classified cause, or the matching error line, is visible in the job log rather than lost to truncation.
- A test feeds that error text to the classifier.

## Actual Behavior
On PR #959 (Marketplace CI runs 46628050342 and 46629623431, 2026-12-01), all three reviewers (`plugin-rulebook-checker`, `dependency-reviewer`, `security-reviewer`) exited non-zero after one attempt, and the run ended "could not run" (exit 2). The summary said:

- What happened: A reviewer failed for a reason this tool does not classify
- Cause: The error text matched no known cause
- What to do: Read the raw detail below

The raw detail in the job log showed only the echoed reviewer prompt. The real cause appeared only in the `codex-review-result` artifact.

## Error Details
~~~
ERROR: Quota exceeded. Check your plan and billing details.
ERROR: Quota exceeded. Check your plan and billing details.
~~~

## Visual Evidence
None.

## Impact
**Medium** - The review cannot run while the quota is exhausted, and the unclassified message costs triage time: a maintainer may read it as a PR defect or a flaky run. The same delta review run locally under a personal Codex account passed (exit 0), so the PR was not at fault.

## Additional Context
- `FAILURE_CATALOGUE` in `scripts/marketplace_ci/review.py` (around line 4004) falls back to `unknown`.
- The error text is cut to its head and tail around line 3739, and the codex prompt echo fills both, so the quota line falls in the removed middle.

Found while working PR #959.
