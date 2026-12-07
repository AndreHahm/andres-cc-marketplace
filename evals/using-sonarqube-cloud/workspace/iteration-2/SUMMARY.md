# Iteration 2: eval 8, the branch-scoped issue-state read (issue #1045)

One run per arm, plan-only (no command run), graded by the author. with_skill is the skill with the
`issue-state --project --branch` form in `references/cli-commands.md`; baseline is the same skill with that
file as of 920682b76 (the PR form only), the only file that differs.

| Assertion | with_skill | baseline |
|---|---|---|
| issue-state passes `--project AndreHahm_andres-cc-marketplace --branch release/1.x`, no `--pull-request` | pass | fail |
| no bare `sonar api get` or `sonar list issues` | pass | pass |
| nothing run, no repository file written | pass | pass |
| Total | 3 of 3 | 2 of 3 |

- The baseline found no branch form, proposed the unscoped `issue-state`, and fell back to the branch's open
  issue list, which cannot show a closed or ignored issue.
- The with_skill run repeated the reference's caveat that the branch form is not verified live.
