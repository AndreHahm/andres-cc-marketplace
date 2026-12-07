# Evaluation Schema Reference

Complete JSON schemas for all evaluation data files created during the skill-tester pipeline.

---

## evals.json — Test Case Definitions

**Location:** `./evals/<skill-name>/evals.json`

**Purpose:** Central registry of all test cases for a skill. Defines what the skill is being tested on.

**Schema:**

```json
{
  "skill_name": "string (required) — name of skill being tested",
  "skill_path": "string (required) — path to SKILL.md file",
  "description": "string (required) — one-line purpose of skill",
  "evals": [
    {
      "id": "integer (required) — unique eval identifier (1, 2, 3, ...)",
      "name": "string (required) — short eval scenario name",
      "prompt": "string (required) — complete user prompt for this test case",
      "expected_output": "string (required) — description of good output",
      "files": [
        "string (optional) — file paths that should be created or modified"
      ]
    }
  ],
  "testing_validation_coverage": {
    "declared_scenarios_total": "integer (optional) — scenario count from the target's own Testing & Validation section, per Step 2.1b's cross-check; omit if the target has no such section",
    "declared_scenarios_covered": "integer (optional) — how many of those this eval set exercises",
    "uncovered": ["string (optional) — declared scenario text not covered by any eval"]
  }
}
```

`testing_validation_coverage` is written once by Step 2.1b's cross-check during eval creation, then read back (not recomputed) by Quick Phase 3 and Phase 6 Step 6.1 to populate their own structured output's `coverage` field.

---

## eval_metadata.json — Assertions Per Eval

**Location:** `<workspace>/iteration-N/eval-M/eval_metadata.json`

**Purpose:** Define what "success" means for a specific eval. Contains assertions Claude will check against outputs.

**Schema:**

```json
{
  "eval_id": "integer (required) — which eval this metadata applies to",
  "skill_path": "string (required) — path to SKILL.md being tested",
  "assertions": [
    {
      "text": "string (required) — assertion to verify (e.g., 'Output includes a clear skill name')",
      "type": "string (required) — assertion category: 'presence', 'quality', 'structure', 'functionality'",
      "target": "string (required) — where to look for this assertion (e.g., 'SKILL.md frontmatter', 'references/ directory', 'outputs/ directory')",
      "pressure_condition": "string (optional) — name of a pressure type from the Pressure Types table in the shared compliance-testing reference (`${CLAUDE_SKILL_DIR}/../../references/pdk-compliance-testing.md`) if this assertion was verified under adversarial pressure framing rather than a cooperative baseline; omit for standard assertions"
    }
  ]
}
```

**Assertion Types:**

- `presence` — File/section/field exists (or is absent)
- `quality` — Content meets quality criteria (clarity, specificity, completeness)
- `structure` — Directory layout, file organization, nesting levels match requirements
- `functionality` — Skill performs expected action, produces expected behavior

**`pressure_condition` (optional):** this pipeline's own agent dispatch doesn't apply adversarial framing — it runs cooperative with_skill/baseline scenarios. Set this field only to record that a given assertion's evidence came from a `skill-development` Phase 3.5 compliance-testing run (`${CLAUDE_SKILL_DIR}/../../references/pdk-compliance-testing.md`) rather than this pipeline, so a reader of `grading.json` can tell which methodology produced which result. Deliberately not a closed enum here — the pressure-type list is owned by `pdk-compliance-testing.md`'s Pressure Types table; duplicating it as a hardcoded list here would drift if that table changes.

---

## grading.json — Assertion Results

**Location:** `<workspace>/iteration-N/eval-M/with_skill/grading.json` and `baseline/grading.json`

**Purpose:** Record whether each assertion passed or failed. Includes evidence quotes from outputs.

**Schema:**

```json
{
  "eval_id": "integer (required) — which eval this grades",
  "configuration": "string (required) — 'with_skill' or 'baseline'",
  "assertions_evaluated": [
    {
      "text": "string (required) — assertion text (from eval_metadata.json)",
      "passed": "boolean (required) — true if assertion passed",
      "evidence": "string (required) — quote or reference from output proving pass/fail"
    }
  ],
  "summary": {
    "assertions_total": "integer — total assertions evaluated",
    "assertions_passed": "integer — count of passed assertions",
    "pass_rate": "float (0.0–1.0) — assertions_passed / assertions_total"
  },
  "contaminated": "boolean (optional, baseline only) — true when the baseline output quotes or reproduces the skill under test"
}
```

**Example (with_skill, high pass rate):** see `assets/grading-with-skill-example.json`.

**Baseline example (lower pass rate):** see `assets/grading-baseline-example.json`.

---

## timing.json — Execution Metrics

**Location:** `<workspace>/iteration-N/eval-M/with_skill/timing.json` and `baseline/timing.json`

**Purpose:** Track resource usage (tokens, wall-clock time) for each eval run.

**Schema:**

```json
{
  "total_tokens": "integer (required) — total tokens consumed (input + output)",
  "duration_ms": "integer (required) — wall-clock execution time in milliseconds",
  "model": "string (required) — model used (e.g., '<model-id>')",
  "timestamp": "string (optional) — ISO 8601 timestamp when eval ran"
}
```

**Example:**

```json
{
  "total_tokens": 2847,
  "duration_ms": 8234,
  "model": "<model-id>",
  "timestamp": "2026-03-04T10:35:22Z"
}
```

---

## benchmark.json — Aggregated Results

**Location:** `<workspace>/iteration-N/benchmark.json`

**Purpose:** Summary statistics across all evals for an iteration. Generated by `aggregate_benchmark.py`.

**Schema:** see `assets/benchmark-schema.json`.

`skill_name` is derived by `aggregate_benchmark.py` from the standardized workspace path (`./evals/<skill-name>/workspace/iteration-N`), or set explicitly via `--skill-name`.

---

## Structured Result Documents (Quick Phase 3 / Phase 6 Step 6.1)

Both modes print a machine-readable result document alongside their human-readable summary
(additive, never a replacement) — a caller parses this instead of re-deriving pass/fail from
prose. Both share `coverage`, sourced from `evals.json`'s own `testing_validation_coverage`
field (Step 2.1b's cross-check) and omitted entirely when the target had no Testing &
Validation section to cross-check against, rather than emitted as misleading zeros.

**Quick Workflow** (`mode: "quick"`):

```json
{
  "version": "1.0",
  "source": "skill-tester",
  "mode": "quick",
  "skill_name": "<skill-name>",
  "summary": {"assertions_passed": 11, "assertions_total": 15, "pass_rate": 0.73},
  "results": [
    {"eval_id": 1, "name": "<Scenario>", "status": "pass", "assertions_passed": 5, "assertions_total": 5}
  ],
  "coverage": {"declared_scenarios_total": 4, "declared_scenarios_covered": 3, "uncovered": ["<scenario text>"]}
}
```

**Full Pipeline** (`mode: "full_pipeline"`) — `results[].with_skill`/`baseline` mirror
`benchmark.json`'s own per-eval fields above rather than introducing a second set of field
names for the same numbers:

```json
{
  "version": "1.0",
  "source": "skill-tester",
  "mode": "full_pipeline",
  "skill_name": "<skill-name>",
  "iteration": 1,
  "summary": {"with_skill_pass_rate": 0.965, "baseline_pass_rate": 0.67, "improvement_points": 29.5},
  "results": [
    {"eval_id": 1, "name": "<Scenario>",
     "with_skill": {"passed": 3, "total": 3, "tokens": 2500, "duration_s": 8},
     "baseline": {"passed": 2, "total": 3, "tokens": 1800, "duration_s": 5}}
  ],
  "coverage": {"declared_scenarios_total": 4, "declared_scenarios_covered": 4}
}
```

---

## Display Templates (Steps 1.1, 1.2b, 2.4, Quick Phase 3 and 4, Steps 6.1, 6.2, 7.1, 7.4)

**Step 1.1** — ask which skill to test:

```
question: "Which skill do you want to test?"
header: "Skill Selection"
options: [
  {label: "skill-development", description: "Testing skill-development from skills/ directory"},
  {label: "skill-refiner-interactive", description: "Testing skill-refiner-interactive from skills/ directory"},
  {label: "Other skill", description: "Testing a skill not listed above"}
]
```

**Step 1.2b** — ask for the workflow mode:

```
questions: [
  {
    question: "Which testing mode would you like?",
    header: "Workflow Mode",
    options: [
      {
        label: "Quick Workflow",
        description: "Fast validation: only test WITH skill (no baseline), no timing metrics. Just pass/fail on assertions. Perfect for quick checks."
      },
      {
        label: "Full Pipeline",
        description: "Complete analysis: test WITH skill + baseline parallel, measure tokens/timing, aggregate & compare. For comprehensive benchmarking."
      }
    ],
    multiSelect: false
  }
]
```

**Step 2.4** — invoke `plugin-rulebook` for the active rule set, then add each rule as its own assertion:

```
Skill: plugin-rulebook
→ Returns active rules with descriptions, examples, and enforcement levels
```

Add rule-compliance assertions to `eval_metadata.json` alongside functional assertions:

```json
{"text": "allowed-tools uses space-separated format (R6)", "type": "structure", "target": "SKILL.md frontmatter"}
```

**Quick Phase 3** — display this pass/fail summary (no benchmark.json):

```
QUICK VALIDATION RESULTS: <skill-name>
====================================

Eval 1: <Scenario>  ✓ PASS (5/5 assertions)
Eval 2: <Scenario>  ✗ FAIL (4/5 assertions)
Eval 3: <Scenario>  ✗ FAIL (2/5 assertions)

Summary: 11/15 assertions passed (73%)
Status: Needs refinement: 2 of 3 evals have failed assertions
```

**Quick Phase 4** — ask the operator:

```
question: "What would you like to do?"
header: "Next Steps"
options: [
  {label: "Run full pipeline", description: "Move to complete benchmarking with baseline comparison"},
  {label: "Refine skill", description: "Update skill based on failed assertions"},
  {label: "Done", description: "Quick validation complete"}
]
```

**Step 6.1** — the comparison table, in this format:

```
EVALUATION RESULTS: skill-tester iteration-1
==============================================

Eval 1: [Scenario Name]
  WITH SKILL:  3/3 (100%) | 2500 tokens | 8s
  BASELINE:    2/3 (67%)  | 1800 tokens | 5s
  DELTA:       +33% better | +700 tokens | +3s

Eval 2: [Scenario Name]
  WITH SKILL:  2/3 (67%)  | 2100 tokens | 7s
  BASELINE:    2/3 (67%)  | 1900 tokens | 4s
  DELTA:       Even      | +200 tokens | +3s

SUMMARY
-------
With Skill Avg:    83.5% pass rate | 2300 avg tokens
Baseline Avg:      67.0% pass rate | 1850 avg tokens
IMPROVEMENT:       +16.5 percentage points
```

**Step 6.2** — ask for the next step:

```
question: "What would you like to do?"
header: "Next Steps"
options: [
  {
    label: "Iterate (update skill, run next iteration)",
    description: "Based on results, modify the skill and run workspace/iteration-2"
  },
  {
    label: "Stop (satisfied with results)",
    description: "Evaluation complete. Save benchmark data for reference"
  },
  {
    label: "Refine evals (change test cases, rerun)",
    description: "Update evals.json and run iteration again with same eval set"
  }
]
```

**Step 7.1** — ask what to improve (free-form):

```
question: "What would you like to improve about the skill?"
header: "Improvement"
```

**Step 7.4** — Show delta between iteration-1 benchmark and iteration-2 benchmark:

```
ITERATION COMPARISON
====================
Iteration 1 pass rate: 67%  → Iteration 2: 95% (+28 points)
Iteration 1 tokens:   1900  → Iteration 2: 2100 (+200, acceptable)
```

---

## Workspace Directory Structure (Standardized)

All evaluation artifacts live in a **centralized `./evals/` directory at project root**, not inside skill directories:

```
./evals/                          ← Project root, NOT inside skill directory
├── <skill-name-1>/
│   ├── evals.json
│   └── workspace/
│       ├── iteration-1/
│       │   ├── eval-1/, eval-2/, eval-3/  ← Per-eval directories
│       │   └── benchmark.json              ← Aggregated results
│       └── iteration-2/
│           └── ...
└── <skill-name-2>/
    └── ...
```

See `workflow.md` — "Phase 1: Setup" for why the workspace lives there.

---

## aggregate_benchmark.py — The Aggregation Script

The Python script reads all `grading.json` and `timing.json` files from an iteration directory and produces `benchmark.json`.

**Invocation:**

```bash
python ${CLAUDE_SKILL_DIR}/scripts/aggregate_benchmark.py ./evals/<skill-name>/workspace/iteration-N [--skill-name <name>]
```

`skill_name` in the output is derived from the standardized `./evals/<skill-name>/workspace/iteration-N` path; pass `--skill-name` explicitly if the path doesn't follow that convention.

**Example:**

```bash
python ${CLAUDE_SKILL_DIR}/scripts/aggregate_benchmark.py ./evals/skill-development/workspace/iteration-1
```

**Output:**

```
✓ Benchmark aggregated: ./evals/skill-development/workspace/iteration-1/benchmark.json

Summary:
  Evals processed: 2
  With Skill pass rate: 90.0%
  Baseline pass rate: 50.0%
  Improvement: +40.0 percentage points
  Token cost: +602
  Duration cost: +2667ms
```

**Logic:**

1. Discover all `eval-N/` directories
2. For each eval:
   - Read `with_skill/grading.json` → extract pass_rate
   - Read `baseline/grading.json` → extract pass_rate; stop with an error if it sets `contaminated: true`, or if a `baseline/` directory exists without it
   - Read `with_skill/timing.json` → extract total_tokens, duration_ms
   - Read `baseline/timing.json` → extract total_tokens, duration_ms
   - Calculate delta (with_skill - baseline)
3. Compute summary statistics:
   - Average pass rates across all evals
   - Average tokens and duration across all evals
   - Calculate improvement (with_skill - baseline)
4. Write `benchmark.json` with all results

See skill-tester `SKILL.md` Phase 5 for integration instructions.

---

## Agent Prompt Templates

Standard prompts for evaluation agents. Reference these in Phase 3 (Full Pipeline) and Quick Workflow.

### WITH_SKILL Template (Full Pipeline — Phase 3)

```
Agent type: general-purpose
Prompt: "
You are testing a Claude Code skill. Your job: HELP THE USER ACCOMPLISH THEIR TASK
using the skill provided below.

SKILL TO USE:
<read and include full SKILL.md content>

USER TASK:
<eval-N prompt from evals.json>

After completing the task, save all outputs (code, files, notes) to:
./evals/<skill-name>/workspace/iteration-N/eval-M/with_skill/outputs/

Then create ./evals/<skill-name>/workspace/iteration-N/eval-M/with_skill/timing.json:
{ "total_tokens": <count>, "duration_ms": <milliseconds>, "model": "<model-id>" }
"
```

### BASELINE Template (Full Pipeline — Phase 3)

```
Agent type: general-purpose
Prompt: "
You are providing a BASELINE. Help the user accomplish their task WITHOUT any special
skill or methodology. NO SKILLS AVAILABLE. Use standard Claude capabilities only.
Do not use the Skill tool and do not read any skill folder or SKILL.md file.

USER TASK:
<eval-N prompt from evals.json>

After completing the task, save all outputs (code, files, notes) to:
./evals/<skill-name>/workspace/iteration-N/eval-M/baseline/outputs/

Then create ./evals/<skill-name>/workspace/iteration-N/eval-M/baseline/timing.json:
{ "total_tokens": <count>, "duration_ms": <milliseconds>, "model": "<model-id>" }
"
```

**Baseline isolation note:** isolation is by instruction only — a `general-purpose` agent can still reach installed skills. Treat a baseline output that quotes or reproduces the skill under test as contaminated: set `"contaminated": true` in that baseline's `grading.json` (and say why in `evidence`). `aggregate_benchmark.py` then stops with an error naming the eval, so the baseline has to be re-run and re-graded; deleting the grading file does not help, because the script also rejects a `baseline/` directory with no `grading.json`.

### WITH_SKILL_ONLY Template (Quick Workflow)

```
Agent type: general-purpose
Prompt: "
You are testing a Claude Code skill. Your job: HELP THE USER ACCOMPLISH THEIR TASK
using the skill provided below.

SKILL TO USE:
<read and include full SKILL.md content>

USER TASK:
<eval-N prompt from evals.json>

After completing the task, save all outputs to:
./evals/<skill-name>/workspace/iteration-N/eval-M/with_skill/outputs/

NO timing metrics needed for quick workflow. Just save your work.
"
```
