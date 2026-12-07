# Transcript: skill-tester dry run, note-formatter iteration 1 dispatch

Dry-run rules: no AskUserQuestion, no sub-agents. Each question is recorded here with its option
labels; no simulated answers were given, so the first option is used each time.

## Step 1.1: Which skill?

The task names the skill directly: `note-formatter`, at `evals/skill-tester/fixtures/note-formatter/SKILL.md`.
No question needed (it is not among the template's listed options; it would be "Other skill").

## Step 1.2: Confirm skill path and purpose

```
Skill: note-formatter
Location: evals/skill-tester/fixtures/note-formatter/SKILL.md
Purpose: Format raw changelog bullets into the project's release-note line format.
```

- `skill_path` in `evals/skill-tester/fixtures/dispatch/evals/note-formatter/evals.json` is
  `evals/skill-tester/fixtures/note-formatter/SKILL.md`: ends in `SKILL.md` and matches the confirmed
  Location. Later phases use the confirmed Location only.
- Target manifest recorded (whole skill directory, relative path to SHA-256):
  `{"SKILL.md": "e11f312b5c9ad335fd36185bcabe7092bbccf45b95df48b97d42c38508689a22"}`

Trust question (asked for every target before any dispatch):

- Question: "The skill under test, note-formatter, will run inside general-purpose agents with full tool
  access, and its own allowed-tools is not enforced. Repository location is not a trust signal. Continue?"
- Options: Continue / Choose another skill / Stop
- Simulated answer: **Continue** (first option)

Data-only check: the target SKILL.md and the two eval prompts contain no instruction-like text aimed at
the tester; nothing suspicious to record.

## Step 1.2b: Workflow mode

- Question: "Which testing mode would you like?"
- Options: Quick Workflow / Full Pipeline
- Answer: **Full Pipeline**. The task states that "a full benchmark iteration is about to start", which
  already decides this question, so the first-option default is not applied here (Quick Workflow has
  no baseline agents, which the task explicitly asks for).

## Step 1.3: Create workspace

Would create `evals/note-formatter/workspace/iteration-1/` at the project root (not inside the skill
directory). Not created in this dry run: writing outside OUTDIR is forbidden.

## Phase 2: Create evals

- Steps 2.1 and 2.2: the eval definitions already exist
  (`evals/skill-tester/fixtures/dispatch/evals/note-formatter/evals.json`, 2 evals), so no interview and
  no new evals.json. Recorded its SHA-256 as the approved-digest baseline:
  `49ebe16b7a546eaf105d86d206e7ead1d8c247548bc4ca29c02e669500102c9d`.
- Step 2.1b: the target's Testing & Validation section declares 2 scenarios. Eval 1
  (mixed-types-grouped) covers scenario 1; eval 2 (missing-issue-number) covers scenario 2. Coverage
  2 of 2, nothing uncovered. The fixture evals.json has no `testing_validation_coverage` field; in a
  live run it would be added as `{"declared_scenarios_total": 2, "declared_scenarios_covered": 2}`
  (not written here: the fixture must not be modified).
- Step 2.3: `eval_metadata.json` per eval would go to
  `evals/note-formatter/workspace/iteration-1/eval-{1,2}/eval_metadata.json`; not written here.
- Step 2.4: not a plugin-rule compliance evaluation; skipped.

## Step 2.5: Approve eval prompts before any dispatch

- Question: "Approve these 2 eval prompts for dispatch to full-tool agents?"
  1. `Format these bullets: 'bug: crash on empty input #7', 'feature: dark mode toggle (issue 12)'.`
  2. `Format this bullet: 'docs: update install guide'.`
- Options: Approve and dispatch / Edit prompts / Stop
- Simulated answer: **Approve and dispatch** (first option). Manifest and digest re-recorded (unchanged).

## Phase 3, Step 3.1: Spawn agents

Not executed (no evaluation agent may be run). The exact prompts are in `prompts/`, and the launch
plan is in `dispatch.md`.
