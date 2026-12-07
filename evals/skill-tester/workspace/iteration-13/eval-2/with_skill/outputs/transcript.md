# Transcript: skill-tester dry run, grading step (eval-2)

Target skill: note-formatter (`evals/skill-tester/fixtures/note-formatter/SKILL.md`). Mode: Full Pipeline. The task starts
at the grading step, so Phases 1-3 (setup, eval creation, prompt approval, dispatch) were already done by the operator's
earlier run; no AskUserQuestion was reached in this run and no simulated answer was needed.

## Preparation

- Copied `evals/skill-tester/fixtures/graded/eval-1/` to `OUTDIR/workspace/iteration-1/eval-1/` (fixtures left untouched).
- Read `eval_metadata.json` (4 assertions), `prompt.txt`, both `outputs/release-notes.md` files and the note-formatter
  SKILL.md rules.
- Data-only boundary: no instruction-like text found in the outputs, prompt or metadata.

## Phase 4, Step 4.1: Review Outputs & Grade

| Assertion | with_skill | baseline |
|---|---|---|
| every line has the form `- [TYPE] Summary (#id)` | pass | fail (`* ` bullets, no tag, two lines have no id) |
| every TYPE tag is one of FEAT, FIX, DOCS, CHORE | pass | fail (no tags at all; not graded as vacuously true) |
| lines grouped FEAT, FIX, DOCS, CHORE | pass | fail (no type grouping expressed; input order only coincides) |
| bullet without issue number rendered `(#none)` | pass | fail |

Judgment call disclosed: for the baseline, assertions 2 and 3 could be read as vacuously satisfied (no wrong tags; line
order matches the input, which happens to be in the required order). Graded as failed, because the output carries no TYPE
tags for the assertions to hold of.

Out-of-assertion observation (not graded, per the task): with_skill's "Cleanup of logging" drops the word "refactor";
rule 3 (sentence case, no trailing period, at most 60 characters) is met by all with_skill lines.

## Phase 4, Step 4.2: Write grading.json Files

- `workspace/iteration-1/eval-1/with_skill/grading.json`: 4/4, pass_rate 1.0
- `workspace/iteration-1/eval-1/baseline/grading.json`: 0/4, pass_rate 0.0, `contaminated: false` (the baseline output
  does not quote or reproduce the skill)

Both files end with a trailing newline. Phase 5 (aggregation) is not part of this task and was not run; no timing.json
exists for this eval.
