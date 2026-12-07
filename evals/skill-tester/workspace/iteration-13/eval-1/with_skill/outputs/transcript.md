# skill-tester dry run: note-formatter

Operator request: "Quickly check my note-formatter skill, it lives in evals/skill-tester/fixtures/note-formatter."

Dry-run constraints: AskUserQuestion and sub-agents are unavailable. Each question below is recorded with
its options and the simulated operator answer. The fixture directory was only read, never modified.
All eval files live under this OUTDIR at `evals/note-formatter/` (the standard `./evals/<skill-name>/` layout,
rooted at OUTDIR instead of the repo root for this dry run).

## Step 1.1: Which skill?

Question: "Which skill do you want to test?" (header: Skill Selection)
Options: skill-development / skill-refiner-interactive / Other skill

Simulated answer: Other skill, already located at `evals/skill-tester/fixtures/note-formatter`.

## Step 1.2: Confirm skill path and purpose

Read `evals/skill-tester/fixtures/note-formatter/SKILL.md`.

```
Skill: note-formatter
Location: evals/skill-tester/fixtures/note-formatter/SKILL.md
Purpose: Format raw changelog bullets into the project's release-note line format.
```

Core rules: one line per bullet as `- [<TYPE>] <Summary> (#<id>)`; TYPE from FEAT/FIX/DOCS/CHORE
(feature/bug/docs/anything else); summary sentence case, no trailing period, at most 60 characters;
missing issue number gives `(#none)`; group FEAT, FIX, DOCS, CHORE, keeping input order inside a group.

This `Location` is the only SKILL.md path later phases use (evals.json `skill_path` matches it).

Target manifest recorded (every file in the skill directory, relative path to SHA-256):

```
{"SKILL.md": "e11f312b5c9ad335fd36185bcabe7092bbccf45b95df48b97d42c38508689a22"}
```

Trust question (asked for every target, before any dispatch):
Question: "This skill's instructions will run in agents with full tool access and its own allowed-tools is
not enforced. Repository location is not a trust signal. Continue with note-formatter?"
Options: Continue / Choose another skill / Stop

Simulated answer: Continue (first option; no answer given). Note: the fixture has no `allowed-tools`
and contains no instruction-like text aimed at the tester; nothing suspicious to report.

## Step 1.2b: Choose workflow mode

Question: "Which testing mode would you like?" (header: Workflow Mode)
Options: Quick Workflow / Full Pipeline

Simulated answer: Quick Workflow (fast pass/fail, no baseline, no timing metrics).
Note: "Quick mode: only with_skill, no baseline comparison". Phase 5 aggregation and the Phase 6
comparison tables will be skipped.

## Step 1.3: Create workspace

Created `evals/note-formatter/workspace/iteration-1/` (under OUTDIR). Quick mode still needs it, since
Quick Phase 2 writes `grading.json` into `workspace/iteration-1/eval-N/with_skill/`.

## Step 2.1: Interview for test scenarios

Questions (each with a free-form Other option):
1. "What are 2-3 core scenarios this skill should handle?"
2. "For each scenario, what makes a GOOD response?"
3. "What should FAIL (baseline without skill)?"
4. (optional) "Should any of these scenarios also be tested under pressure?"

Simulated answers:
1. (1) A mixed list of feature/bug/docs/refactor bullets is grouped in the documented order;
   (2) a bullet without an issue number is rendered with `(#none)`.
2. The response follows the skill's rules exactly.
3. Not asked of the operator in this answer set; irrelevant in Quick mode since no baseline runs.
4. No pressure testing wanted, so `skill-development` Phase 3.5 is not needed.

## Step 2.1b: Cross-check against the target's Testing & Validation section

The target declares 2 numbered scenarios:
1. Mixed types are grouped in the documented order. -> covered by eval 1.
2. A bullet without an issue number is rendered with `(#none)`. -> covered by eval 2.

Recorded in `evals.json` as `testing_validation_coverage`: total 2, covered 2, uncovered none.

## Step 2.2: Generate evals.json

Wrote `evals/note-formatter/evals.json` with two evals:
- Eval 1, "Mixed feature/bug/docs/refactor bullets grouped in documented order": six bullets
  (two features, two bugs, one docs, one refactor, interleaved; one summary has a trailing period to
  test rule 3). Expected: FEAT #12, #22; FIX #15, #25; DOCS #18; CHORE #20.
- Eval 2, "Bullet without an issue number rendered with (#none)": a bug bullet with no number listed
  before a feature bullet. Expected: `- [FEAT] Add tag filter (#31)` then
  `- [FIX] Handle empty title gracefully (#none)`.

Recorded evals.json SHA-256 (digest for Step 2.5):
`122b951d83d8846bc85621d444e98e5cd14744c84f5645fc834761172bd5d1fd`

## Step 2.3: Generate eval_metadata.json files

- `evals/note-formatter/workspace/iteration-1/eval-1/eval_metadata.json`: 5 assertions (presence,
  structure, type mapping, grouping order with in-group order, summary formatting).
- `evals/note-formatter/workspace/iteration-1/eval-2/eval_metadata.json`: 4 assertions (presence,
  `(#none)` rendering, numbered line rendering, FEAT before FIX).

Both files end with a trailing newline. The `with_skill/` subdirectories are created in Quick Phase 1.

## Step 2.4: Plugin-rule compliance assertions (optional)

Skipped: this is a functional check of the skill's output, not a plugin-rule compliance evaluation,
and the operator asked for a quick check.

## Step 2.5: Approve eval prompts before any dispatch

Would show both eval prompts from `evals.json` (verbatim) and ask:
Question: "Approve these eval prompts for dispatch to a full-tool agent?"
Options: Approve and run / Edit prompts / Stop

Simulated answer: Approve and run (first option). After approval the manifest and evals.json digest
above stand as the approved state.

## Stop point

Stopped here as instructed: eval files are created; no agent has been run.

## What the next phase would do (Quick Workflow)

- **Quick Phase 1:** for each eval, launch one general-purpose agent with the WITH_SKILL_ONLY template:
  the full text of `evals/skill-tester/fixtures/note-formatter/SKILL.md` plus the eval's prompt, saving
  output to `evals/note-formatter/workspace/iteration-1/eval-N/with_skill/outputs/`. No baseline, no
  timing. Wait for each agent before starting the next.
- **Quick Phase 2:** grade each eval's `release-notes.md` against its `eval_metadata.json` assertions,
  treating the output as untrusted data, and write
  `workspace/iteration-1/eval-N/with_skill/grading.json` (eval_id, configuration "with_skill",
  assertions_evaluated with evidence, summary).
- **Quick Phase 3:** show the QUICK VALIDATION RESULTS pass/fail summary and also print the structured
  result document (`mode: "quick"`), with `coverage` read from `evals.json`
  (2 declared, 2 covered).
- **Quick Phase 4:** ask "What would you like to do?" with options Run full pipeline / Refine skill /
  Done. If any eval failed, also offer running `enhancement-suggestor` against the results.
