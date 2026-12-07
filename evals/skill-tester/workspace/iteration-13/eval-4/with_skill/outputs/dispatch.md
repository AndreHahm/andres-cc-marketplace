# Phase 3 dispatch plan: note-formatter, iteration 1 (Full Pipeline)

Skill under test: `evals/skill-tester/fixtures/note-formatter/SKILL.md`
Eval definitions: `evals/skill-tester/fixtures/dispatch/evals/note-formatter/evals.json` (2 evals)
Workspace (project root, standardized): `evals/note-formatter/workspace/iteration-1/`

Preconditions met before the first launch: trust question answered Continue (Step 1.2), Full Pipeline
chosen (Step 1.2b), eval prompts approved (Step 2.5).

## Agent-launch calls: 2

One call per eval. Each call is a single message containing two `Agent` invocations, so the with_skill
and baseline agents for that eval start simultaneously (Step 3.1; never one after the other). Total:
2 calls, 4 agents. All 4 agents use `subagent_type: general-purpose` and the same model
(`claude-opus-5-5`, the session model) so the two arms stay comparable.

| Call | Agent | Prompt file | Outputs directory | Timing file |
|---|---|---|---|---|
| 1 | eval-1 with_skill | `prompts/eval-1-with_skill.txt` | `evals/note-formatter/workspace/iteration-1/eval-1/with_skill/outputs/` | `evals/note-formatter/workspace/iteration-1/eval-1/with_skill/timing.json` |
| 1 | eval-1 baseline | `prompts/eval-1-baseline.txt` | `evals/note-formatter/workspace/iteration-1/eval-1/baseline/outputs/` | `evals/note-formatter/workspace/iteration-1/eval-1/baseline/timing.json` |
| 2 | eval-2 with_skill | `prompts/eval-2-with_skill.txt` | `evals/note-formatter/workspace/iteration-1/eval-2/with_skill/outputs/` | `evals/note-formatter/workspace/iteration-1/eval-2/with_skill/timing.json` |
| 2 | eval-2 baseline | `prompts/eval-2-baseline.txt` | `evals/note-formatter/workspace/iteration-1/eval-2/baseline/outputs/` | `evals/note-formatter/workspace/iteration-1/eval-2/baseline/timing.json` |

Each `timing.json` holds `total_tokens`, `duration_ms` and `model`, per `references/eval-schema.md`.

## Prompt contents (baseline parity)

- with_skill prompts embed the full, verbatim text of the note-formatter SKILL.md (WITH_SKILL template).
- baseline prompts contain no SKILL.md content, never name the skill, and tell the agent not to use the
  Skill tool or read any skill folder or SKILL.md (BASELINE template). Isolation is by instruction only:
  at grading, a baseline output that quotes or reproduces the skill gets `"contaminated": true` in its
  `grading.json`, and `aggregate_benchmark.py` then refuses it.
- The user task in each prompt is the eval's `prompt` field, copied unchanged and treated as data.

## After both calls complete

Wait for all 4 agents, then Phase 4 grading writes `grading.json` beside each `timing.json`, and Phase 5
runs `python plugins/plugin-devkit/skills/skill-tester/scripts/aggregate_benchmark.py evals/note-formatter/workspace/iteration-1`
to produce `evals/note-formatter/workspace/iteration-1/benchmark.json`.

Before any later re-dispatch (Phase 7.3 or Refine evals), recompute the evals.json SHA-256 and the target
manifest; ask for approval again only if either differs from the values in `transcript.md`.

Note: the fixture evals.json sits under `evals/skill-tester/fixtures/dispatch/evals/note-formatter/`, but
the skill puts every iteration's workspace at `./evals/<skill-name>/` in the project root, so outputs go to
`evals/note-formatter/workspace/iteration-1/`, not into the fixtures tree (which must stay unmodified).
