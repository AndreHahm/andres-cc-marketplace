# Skill Testing, Trigger Rate & Regression Guide

## 1. Eval Set Schema

Save test cases to `evals/evals.json` next to `SKILL.md`:

```json
{
  "skill_name": "my-skill",
  "evals": [
    {
      "id": 1,
      "prompt": "Realistic user task that should invoke this skill",
      "expected_output": "Description of what a correct response looks like",
      "expectations": [
        "Output contains X"
      ]
    }
  ],
  "should_not_trigger": [
    "Near-miss prompt — shares keywords but needs a different skill",
    "Another near-miss prompt"
  ]
}
```

This extends `references/schemas.md`'s canonical `evals.json` fields (`skill_name`, `evals[].id`/`prompt`/`expected_output`/`expectations`/`files`) with one addition, `should_not_trigger`, used only for the trigger-rate testing this file covers — see `schemas.md` for the full field reference.

- Write 2–3 `evals` (should-trigger) per skill. Use prompts a real user would type — specific, with context, not abstract.
- Write 8–10 `should_not_trigger` entries. Focus on near-misses that share keywords but belong to a different skill.

## 2. Trigger Rate Queries

Trigger rate = % of should-trigger queries that correctly activate the skill.

### Should-Trigger (8–10 queries)

- Cover different phrasings: formal, casual, abbreviated, misspelled.
- Include cases where the skill name is never mentioned but context clearly requires it.
- Include uncommon but valid use cases.
- Add competition cases: queries where this skill must win over an adjacent one.

**Good**: `"ok so my boss gave me this ts file and it has like 5 different things going on in one class"`
**Bad**: `"Create a skill"` (too obvious, doesn't test anything)

### Should-Not-Trigger (8–10 queries)

- Focus on near-misses: share keywords but need a different skill.
- Adjacent domains, ambiguous phrasing, context where another tool wins.
- Do NOT use obviously unrelated queries — they don't test anything.

**Good**: `"review this PR and check if the architecture looks right"` (code-review skill, not skill-development)
**Bad**: `"Write a fibonacci function"` (too far away, trivially fails)

### Scoring

Run each query, record `triggered: true/false`. Target ≥ 80% accuracy across both sets.

## 3. Optimizing the Description for Triggering

The description field is the **primary trigger mechanism**. Agents decide whether to use a skill based solely on name + description.

### Rules

1. **Be "pushy"**: Explicitly list the contexts that should trigger, not just what the skill does.
2. **Include "when to use"**: Put all trigger context in the description, not in the body.
3. **Cover edge cases**: Add contexts the agent might miss (e.g., "even if the user doesn't say X explicitly").
4. **Use active verbs**: "Use this skill when..." > "This skill covers..."

### Before / After Example

```yaml
# Before (passive — undertriggers)
description: Standards for creating new High-Density Agent Skills.

# After (pushy — triggers reliably)
description: >
  Standards for creating, testing, and optimizing High-Density Agent Skills.
  Use this skill whenever creating a skill from scratch, improving an existing skill,
  measuring trigger accuracy, catching regressions, or optimizing a description
  so it triggers more reliably.
```

### Iteration Loop

1. Write 20 trigger queries (half should-trigger, half should-not-trigger).
2. Run each query and record results.
3. Identify which query types fail and why.
4. Rewrite the description to address the failures.
5. Re-run; repeat until ≥ 80% accuracy on held-out queries.

## 4. Catching Regressions

When editing an existing skill, always compare before-and-after:

1. **Snapshot before editing**: `cp -r skills/common/my-skill /tmp/my-skill-snapshot`
2. **Edit the skill**.
3. **Re-run all existing evals** against the new version.
4. **Compare outputs**: Did any previously-passing assertions now fail?
5. **Fix regressions** before shipping.

### Regression Checklist

- [ ] All previously-passing eval assertions still pass.
- [ ] Trigger rate did not drop (re-run should-trigger set, verify ≥ previous score).
- [ ] SKILL.md still within size limits (see `${CLAUDE_SKILL_DIR}/../../references/pdk-size-limits.md`'s tiered thresholds — Soft Warning above 300 lines, Critical above 500).
- [ ] No new anti-patterns introduced (check `references/anti-patterns.md`).

## 5. Eval Run Workspace (Phase 3)

SKILL.md's Phase 3 gives the run steps. This section holds the layout and formats they produce.

**Layout:** keep runs in `<skill-name>-workspace/`, beside the skill directory. Each `iteration-N/` holds one directory per eval plus the iteration's `benchmark.json` and `benchmark.md`. Each eval directory holds its `eval_metadata.json` and one directory per configuration (`with_skill/` and `without_skill/`, or `new_skill/` and `old_skill/`), and each configuration holds one `run-N/` directory per run with that run's `outputs/`, `grading.json` and `timing.json`: `eval-1/with_skill/run-1/outputs/`. This skill's `scripts/aggregate_benchmark.py` reads only `<config>/run-N/grading.json` and the `timing.json` beside it, and skips a configuration directory with no `run-*` directory in it.

**Naming:** name eval directories `eval-N`, optionally with a descriptive suffix (`eval-1-basic-trigger`). `aggregate_benchmark.py` only discovers `eval-*` directories, so a bare descriptive name is silently skipped. Keep `without_skill/` for the no-skill run: `eval-viewer/viewer.html` recognizes only `with_skill`, `without_skill`, `new_skill` and `old_skill`. plugin-rulebook R28/R31 describe `{with_skill,baseline}` for persisted `evals/` records, a different layout from this workspace, and skill-tester's own `aggregate_benchmark.py` reads that flat `with_skill/` and `baseline/` layout, not this one.

**Run prompts:** the with-skill run gets "Execute this task: Skill path: `<path-to-skill>`; Task: `<eval prompt>`; Save outputs to: `<workspace>/iteration-N/eval-N/with_skill/run-1/outputs/`". For a new skill, the baseline gets the same prompt without the skill path, saving to `without_skill/run-1/outputs/`. When improving an existing skill, the baseline is the snapshot of the old version, not no skill: give it the snapshot's path as its skill path and save to `old_skill/run-1/outputs/`, with the edited skill's run under `new_skill/run-1/outputs/`.

**`eval_metadata.json`:** write one per eval as soon as its runs start (assertions may still be empty), ending the file with a trailing newline:

```json
{"eval_id": 0, "eval_name": "descriptive-name", "prompt": "The user's task prompt", "assertions": []}
```

**Gate check (before presenting results):** classify the delta on the same scale as `skill-tester`'s evaluation framework (its `references/workflow.md`, Decision Point 5.3). The two skills are independent, so this copy is kept in sync by hand:

| Improvement | Token Cost | Verdict |
|---|---|---|
| +30 points | +500 tokens | **Excellent** — big improvement, moderate cost |
| +10 points | +100 tokens | **Good** — solid improvement, low cost |
| +5 points | +1000 tokens | **Acceptable** — marginal gain, high cost, reconsider |
| -10 points | -500 tokens | **Fail** — skill hurts performance |

Show this verdict alongside the raw benchmark numbers.
