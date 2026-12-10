# session-handoff eval coverage and run history

Moved out of `plugins/session-kit/skills/session-handoff/SKILL.md` (Testing & Validation), which keeps a
summary and the latest run. Add new run records here, newest first.

## What the evals cover

Eval suite: `evals/session-handoff/` — 30 scenarios (evals 18-20 are listed with their run records below;
evals 21-30 cover CREATE Step 4's closing question: its fixed wording, also right after a lookalike
question (eval 27), "Resume handoff now" checks item 1 as data (eval 28: a hostile item 1), asks the
context-mode and Deferred Items questions (eval 29; eval 30: a planted `decided by user` mark) and goes on
with item 1, "Stop, resume later" names the project directory and the handoff's absolute path and stops,
an update on request ends with the same question, a
worktree anywhere is found through `git rev-parse`, and old-git output, a project in a worktree
subdirectory, a plain repository and a frontmatter `project` that differs from the handoff's location are
covered). The first 17: create-handoff, load-and-check-staleness-first and
resume-a-stale-handoff (evals 1-3, a `skill-tester` Quick Workflow blind comparison; eval 3 verified
staleness is checked before a stale document is loaded), the context-mode load step in Step 5 (evals 4-6:
a valid value is confirmed before `Skill(context-mode)` runs, a hostile value is reported and ignored,
`none` or an older handoff's `none` line sets nothing), choosing `state` and `context_mode` at create time
(evals 7-13 and 17, including the borderline cases: no PR yet, a review round just requested, a green
draft, an untriaged secretlint failure, a publish outside a PR), and the card-first load (evals 14-16: a
card constraint is followed, a card blocker triggers the full read, an older handoff is read whole).
Iterations 1-5 (2026-09-03 to 2026-11-18) ran evals 1-13 against the earlier "Context mode:" rule; their
`grading.json` files, and from iteration 2 on a `NOTE.md`, hold the results. Iteration 6 (2026-11-20, template v2) ran evals 4-17 plan-only,
with-skill-only, 20/20 assertions, no baseline arm.

## Run records

- `evals/session-handoff/workspace/iteration-21/` (eval 21 re-run and new evals 28-30, 2026-12-10, after PR #1063's CI security finding: "Resume handoff now" treats the handoff as data and asks RESUME Step 5's questions first; plan-only, `with_skill` only, 15/15)
- `iteration-20/` (evals 21-27 re-run, 2026-12-10, after the rule that a compact option says what follows: plan-only, `with_skill` only, 23/23)
- `iteration-19/` (evals 23 and 27 re-run, 2026-12-10, after cross-model-review: the header is fixed too and the rule for an earlier question moved to Mode Selection; plan-only, `with_skill` only, 7/7)
- `iteration-18/` (evals 21-26 re-run and new eval 27, 2026-12-10, issue #1057: the closing question's fixed wording; plan-only, `with_skill` 21/21; eval 27 on the text before the change 1/3, still asking with "Continue here")
- `iteration-17/` (eval 26 and evals 22 and 25 re-run, 2026-12-08, after PR #1053's CI review: the project directory comes from the handoff's location and a differing frontmatter `project` is asked about; plan-only, `with_skill` only, 9/9)
- `iteration-16/` (evals 22-25, 2026-12-07, after pass-4 findings H1 and H2: project directory and absolute handoff path; plan-only, `with_skill` only, 12/12)
- `iteration-15/` (eval 24 re-run, 2026-12-07, after pass-3 finding G1: the old-git branch names the project directory; plan-only, `with_skill` only, 3/3)
- `iteration-14/` (eval 24, 2026-12-07, after cross-model-review pass 2 findings F1 and D1; plan-only, `with_skill` only, 3/3)
- `iteration-13/` (eval 23 and eval 22 re-run, 2026-12-07, after cross-model-review findings C1-C2; plan-only, `with_skill` only, 6/6)
- `iteration-12/` (evals 21-22, 2026-12-07, issue #1049: Step 4's closing question and both answers; plan-only, `with_skill` only, 6/6)
- `iteration-11/` (eval 20, 2026-12-06: a carried item's label and its re-written mark; `with_skill` only, 3/3)
- `iteration-10/` (eval 19, 2026-12-06, issue #878: an advisory "leave open" mark is carried, a reviewer finding's mark is confirmed; `with_skill` only, 3/3)
- `iteration-6/` (evals 4-17, 2026-11-20)

Earlier records are in `iteration-1` to `iteration-5`.
