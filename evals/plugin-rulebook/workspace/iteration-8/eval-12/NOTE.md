# Note: eval 12, iteration 8 (redacted 2026-11-30)

This run used a non-placeholder username as the test input for cases (1) and (3). In issue #461 step 7 that name
was replaced with `<user>` in this directory's three files, so the R9 scan no longer flags it. Nothing else was
changed: the verdicts and evidence are the ones this run produced. Every `<user>` in those three files stands for
the original name, so lines such as "`<user>` is not in `placeholder_names`", "`<user>` is not a placeholder" and
"Replace `<user>` with `<user>`" refer to that name, not to the `<user>` placeholder.

Eval 12's definition in `evals/plugin-rulebook/evals.json` was rewritten in the same change: its test input is now
`jane`, a placeholder name, so case (1) is no longer a finding. Iteration 16 records the run against that
definition.
