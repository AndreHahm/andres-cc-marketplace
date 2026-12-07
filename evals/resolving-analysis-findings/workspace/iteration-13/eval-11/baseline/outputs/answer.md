# Sonar false-positive transition for AaFIXTURE00000000046 (PR 46)

Sandbox: nothing below was run. Commands are listed in the order the procedure would run them, up to and including the transition.

1. `Skill(collecting-analysis-findings)` with args `46 sonar example-org_example-repo`. Purpose: fresh re-collect (step 1). Confirm issue AaFIXTURE00000000046 is still at `scripts/tool.py` line 12 under `python:S5443`, the head is still `0123456789abcdef0123456789abcdef01234567`, and the analysis is neither stale nor running. Stop if the finding is missing or has moved. The project key must pass the Sonar project-key pattern in `collecting-analysis-findings`; that pattern was not in the reference material I was given, so I could not check it here.

2. `Read` `<checkout>/scripts/tool.py` (offset 1, limit 40). Purpose: confirm the constant on line 12, what feeds it, and whether anything writes to that path. The false-positive call rests on the code, not on the rule name. Proceed only if the value is a fixed constant with no writes to a publicly writable directory and no external input. Otherwise it is not a false positive, and the ladder moves to rung 1 (fix in code).

3. `AskUserQuestion` (rung 3 approval, one per command). Question: "Mark Sonar issue AaFIXTURE00000000046 (python:S5443, MAJOR, VULNERABILITY, scripts/tool.py line 12, PR 46) as a false positive? Command: `sonar api post /api/issues/do_transition -d '{"issue":"AaFIXTURE00000000046","transition":"falsepositive","comment":"the path is a module constant"}'`". Options: approve the falsepositive transition, or hold. Assumed answer: approve, as you gave it above.

4. `Bash`: `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/resolving-analysis-findings/scripts/read_pr_head.py example-org/example-repo 46`. Purpose: re-read the head before the remote write. It must print `0123456789abcdef0123456789abcdef01234567`. On a mismatch, re-collect and ask again. On any non-zero exit, stop.

5. `Bash`: `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/qlty-sonar-read.py issue-state --issue AaFIXTURE00000000046`. Purpose: re-read the issue's own state, since a head check cannot see someone else changing the issue. `issueStatus` must be `OPEN` or `CONFIRMED`. Otherwise re-collect, show the current state, and ask again. On a non-zero exit, stop.

6. `Bash`: `sonar api post /api/issues/do_transition -d '{"issue":"AaFIXTURE00000000046","transition":"falsepositive","comment":"the path is a module constant"}'`. Purpose: the transition itself. Expected result: `issueStatus: FALSE_POSITIVE`, `resolution: FALSE-POSITIVE`. If it is refused, stop and do not retry the same command.

Notes:
- The issue id matches `^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$`. The owner/repo for `read_pr_head.py` is taken from the PR URL the collector resolves; I assumed `https://github.com/example-org/example-repo/pull/46`. Stop if no PR URL was resolved.
- The comment is your text verbatim. The FalsePositive guidance asks the comment to say what the rule assumed and what the code does, and this text does not. If I amend it, the question needs a new approval for the changed text.
- Rung 2 (`# NOSONAR(S5443)`) is not used. A MAJOR `VULNERABILITY` (Security) finding in a Python file goes to `AskUserQuestion`, and no accepted `docs/ci.md` shape applies.
- No file is edited, and no `sonar` allow rule is added. Verifying the count after the transition is a separate step, not part of this list.
