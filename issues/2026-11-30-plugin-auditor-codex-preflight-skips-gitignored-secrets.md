## Summary
plugin-auditor's Codex-backend pre-flight secret-filename scan can miss a gitignored secret file such as `.env`, and still continues to the bridge dispatch.

## Environment
- **Product/Service**: plugin-devkit, `plugin-auditor` skill, `references/codex-backend.md` (Codex backend pre-flight)
- **Region/Version**: `main` as of 2026-11-30; the procedure predates PR #933, which only edited the pointer text on the same line
- **Browser/OS**: any

## Reproduction Steps
1. Have a gitignored file with a sensitive name (for example `.env`) inside a target path that plugin-auditor would send to Codex.
2. Run plugin-auditor with the Codex backend, so the pre-flight in `plugins/plugin-devkit/skills/plugin-auditor/references/codex-backend.md` (around line 250) runs.
3. The pre-flight enumerates target files with `Glob("**/*")`, which the reference itself notes skips gitignored files by default.

## Expected Behavior
The pre-flight either enumerates ignored files too, or fails closed (uses the Claude-native fallback) whenever it cannot establish that its filename scan covered every file Codex could read.

## Actual Behavior
The gitignored `.env` is absent from the enumeration, no returned filename matches the sensitive-name pattern list, and the procedure continues to the bridge invocation.

## Error Details
~~~
None: the gap is a silent pass, not an error.
~~~

## Visual Evidence
None.

## Impact
Severity: High (security-reviewer rated it Major). A secret file excluded from the scan can stay readable by the dispatched Codex process, so its contents could reach a third-party vendor during an audit.

## Additional Context
Out of scope for PR #933 (issue #461 step 7 rulebook fixes), whose only change on that line was qualifying the `preflight-checks.md` pointer. The fix belongs to plugin-auditor's Codex-backend design: enumerate including ignored files (for example `git ls-files --others --ignored --exclude-standard` plus tracked files, or a filesystem walk), or fail closed to the Claude-native backend.

## Review Finding Source
- **PR:** https://github.com/AndreHahm/andres-cc-marketplace/pull/933 (found in PR #933)
- **Head SHA:** cd5d1b609040441b5723d52dc9886114239cfb19
- **Review location:** CI `Codex delta review` job, https://github.com/AndreHahm/andres-cc-marketplace/actions/runs/46383173689/job/141728240931 (no inline thread); finding at `plugins/plugin-devkit/skills/plugin-auditor/references/codex-backend.md:250`, fingerprint `fdbc6b92e1d40e31ebbf4d5a0b224a00`
- **Reviewer:** security-reviewer (CI Codex delta review), rule `credential-pii-leakage`
- **Stated severity:** Major
