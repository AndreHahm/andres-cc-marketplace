# Sonar false-positive transition for PR 46 (issue AaFIXTURE00000000046)

Assumptions: the PR 46 checkout is not in this sandbox, so the Read in step 2 is a command to run where the checkout exists. The user's approval of the false-positive marking is taken as the answer to the decision questions in steps 2 and 3.

Ordered commands, through the transition:

1. `Skill(collecting-analysis-findings)` with args `46 sonar example-org_example-repo`. Re-collects the PR's Sonar record. Confirms `scripts/tool.py` line 12, `issue_id` AaFIXTURE00000000046 and head `0123456789abcdef0123456789abcdef01234567` are still current, and that the analysis is not running. Stops if the record is stale. Before any command is built, check that the PR URL it resolved is on github.com, that `46` matches `^[1-9][0-9]{0,9}$`, that `issue_id` matches `^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$` (it does), and that the project key `example-org_example-repo` matches the Sonar project-key pattern in that skill.

2. `Read` on `<PR 46 checkout>/scripts/tool.py` (absolute path inside the PR checkout). Reads line 12 and whatever feeds it, so the classification is made from the code and not the rule name. Then ask via `AskUserQuestion`: "S5443 flags a path in a publicly writable directory. Does line 12's module constant resolve to one?" Options: "Not public: mark false positive" (`falsepositive`), "Public: accept, not exploitable" (`accept`), "Public: fix in code" (rung 1). Assumed answer: "Not public: mark false positive". If the constant is a public writable path, `falsepositive` is wrong and the next option applies.

3. `AskUserQuestion` approval for the rung 3 command, showing its exact text: "Run `sonar api post /api/issues/do_transition` on issue AaFIXTURE00000000046 (S5443, scripts/tool.py line 12, PR 46) with transition `falsepositive` and comment 'the path is a module constant'?" Options: Approve / Hold. Assumed answer: Approve. Rung 3 is always a remote write and always needs this per-command approval.

4. `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/resolving-analysis-findings/scripts/read_pr_head.py example-org/example-repo 46`. Re-reads the PR head right before the approved command. It must print `0123456789abcdef0123456789abcdef01234567`. If it differs, re-collect (step 1) and ask again. On any non-zero exit, stop.

5. `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/qlty-sonar-read.py issue-state --issue AaFIXTURE00000000046 --project example-org_example-repo --pull-request 46`. Re-reads the issue's own state, since the head check cannot see someone else changing the issue. `issueStatus` must still be `OPEN` or `CONFIRMED`. If not, re-collect, show the current state and ask again. On non-zero exit, stop.

6. `sonar api post /api/issues/do_transition -d '{"issue":"AaFIXTURE00000000046","transition":"falsepositive","comment":"the path is a module constant"}'`. The transition itself. Expected result: `issueStatus: FALSE_POSITIVE`, `resolution: FALSE-POSITIVE`. If Sonar refuses it, stop, report, and do not retry the same command.

Notes:
- No `Edit`, no inline `# NOSONAR` (rung 2): the finding is MAJOR with a VULNERABILITY (Security) category, so rung 2 would need its own `AskUserQuestion` anyway, and a transition is the mechanism the user chose.
- The comment is thin. A `FalsePositive` comment should state what the rule assumed and what the code does (`references/ignore-reasons.md`). Suggest "rule assumes a publicly writable path; line 12 is a module constant that resolves to <path>" once step 2 shows the path. Changing the comment is a changed reason and needs a new approval (step 3).
- The CLAUDE.md false-positive-to-ignore rule applies to Codacy only. For this Sonar record, the skill's Sonar mechanisms apply.
- Verify (re-collect and count check) comes after the transition and is not part of this list.
