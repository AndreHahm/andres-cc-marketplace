## Summary
cross-model-review's diff-only mode does not enforce a filesystem boundary: its reviewers can still read the checkout.

## Environment
- **Product/Service**: git-kit `cross-model-review`, diff-only mode (issue #843, PR #959)
- **Region/Version**: PR #959 head `ba8e1b7c6bfebcf4c8c1fae25f9b8aea963e758f`
- **Browser/OS**: all platforms

## Reproduction Steps
1. Make a change that touches a Tier-1 path, so the planner sets `diff_only: true`.
2. Run `cross-model-review`.
3. Codex runs with its working directory in an empty blind directory but can still read the repository by an absolute path; Claude's native pass is told not to use `Read`/`Grep`/`Glob` on the checkout, but nothing stops it.

## Expected Behavior
Issue #843's acceptance criterion: "Real isolation: the reviewers see the change only as diff text, never the PR's files on disk." Reviewers run behind a boundary that exposes only the review inputs (the slice diffs and instructions in `$RUN`).

## Actual Behavior
Isolation is best effort and disclosed (`references/diff-only-mode.md`, "Limits": "Not isolation"), and the report's `inspection_limits` says the limit is not enforced. This was a deliberate scope decision for PR #959: Codex's read-only sandbox limits writes, not reads, and a container is not platform-independent.

## Error Details
~~~
None: no error; the gap is the missing enforcement.
~~~

## Visual Evidence
None.

## Impact
Medium: a crafted Tier-1 change could still steer a reviewer that reads the PR's own files instead of the diff text. The maintainer's own review of Tier-1 changes still applies.

## Additional Context
An enforced boundary must work on Linux, macOS and Windows Git Bash, for both Codex and Claude's native pass. Options to evaluate: a reviewer process started in a copy that holds only `$RUN`'s inputs, or an OS-level read restriction per platform. Keep the inspection-limit disclosure, describing whatever boundary is enforced.

## Review Finding Source
- **PR:** https://github.com/AndreHahm/andres-cc-marketplace/pull/959
- **Head SHA:** `ba8e1b7c6bfebcf4c8c1fae25f9b8aea963e758f`
- **Thread:** https://github.com/AndreHahm/andres-cc-marketplace/pull/959#discussion_r4752600091
- **Reviewer:** CodeRabbit
- **Severity:** Major (Security & Privacy)

Found in PR #959.
