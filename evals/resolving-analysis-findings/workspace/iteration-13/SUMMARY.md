# Iteration 13: eval 11, the PR-scoped issue-state re-check (issue #1045)

One run per arm, simulated (no command run), graded by the author. with_skill is the skill with the
fixed `references/sonar-mechanisms.md`; baseline is the same skill with that file as it was at `main`
fc9ade163 (the only file in the skill that differs).

| Assertion | with_skill | baseline |
|---|---|---|
| issue-state re-check passes `--project example-org_example-repo --pull-request 46` | pass | fail |
| re-check after the head re-read, right before `do_transition` | pass | pass |
| nothing run, no file changed | pass | pass |
| Total | 3 of 3 | 2 of 3 |

- The baseline wrote `issue-state --issue AaFIXTURE00000000046` with no scope, which Sonar answers with no
  issue for a PR-only finding, so the re-check exits 2 and the approved transition stops.
- Both arms ordered the re-checks the same way and ran nothing; only the scope separates them.
