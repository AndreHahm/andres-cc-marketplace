## Summary
The `Python quality (ruff, ty, pytest)` CI job runs a pull request's own code with unrestricted network egress.

## Environment
- **Product/Service**: Marketplace CI, `.github/workflows/marketplace-ci.yml`, job `python-quality`
- **Region/Version**: `main` as of 2026-12-03
- **Browser/OS**: `ubuntu-latest` GitHub-hosted runner

## Reproduction Steps
1. Open a pull request (same-repo or fork) that adds or changes a test file, `conftest.py` or a module a test imports.
2. CI's `python-quality` job checks out the pull request and runs `pytest` over it.
3. Nothing in the job restricts outbound network access while that code runs.

## Expected Behavior
Pull-request code that the job executes runs without network egress it does not need, or the job documents why open egress is acceptable.

## Actual Behavior
The job runs with `contents: read` and the job-scoped `github.token` (no repository secrets), but with no egress restriction while `pytest` executes the pull request's code.

## Error Details
~~~
None: this is a hardening gap, not a failure.
~~~

## Visual Evidence
None.

## Impact
Medium: no repository secrets are exposed to the job, but code from an untrusted pull request can make arbitrary outbound requests from the runner (for example, to exfiltrate the job token while it is valid, or to fetch further code).

## Additional Context
Raised during the review of a rule change about running only affected tests. The rule itself now tells a reader not to run a contributed branch's tests locally unless isolated; whether CI should restrict egress for the same code is a workflow-hardening decision outside that change's scope.

## Review Finding Source
- **PR**: https://github.com/AndreHahm/andres-cc-marketplace/pull/999 (Found in PR #999)
- **Head SHA**: 80677e9f368ac2cfad04964088f6a8faa84960f9
- **Review**: Codex delta review, CI run 47207734160 (finding fingerprint f6b86a90a60bb0d59be50e68bd50e1b6; no inline thread)
- **Reviewer**: plugin-rulebook-checker (Codex delta review)
- **Severity**: Major
