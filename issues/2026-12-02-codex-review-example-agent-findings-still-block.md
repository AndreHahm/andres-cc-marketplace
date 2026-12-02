## Summary
Codex delta review: findings about an example agent's tool grants and database guidance still block, after #988

## Environment
- **Product/Service**: marketplace CI jobs `Codex delta review` and `Publish Codex policy result`; `gate_decision` in `scripts/marketplace_ci/review.py`
- **Region/Version**: branch `fix/codex-review-example-hook-eval-caps` (the #988 fix), 2026-12-02

## Reproduction Steps
1. Take PR #986's saved CI findings in `tests/marketplace_ci/fixtures/issue-988-replay/results.json`.
2. Label the two round-5 example-hook findings `example-hook` and every other finding `other`, as `test_correct_labels_clear_exactly_the_example_hook_findings` does.
3. Run each through `gate_decision`.

## Expected Behavior
To decide in this issue: should a finding about an example agent's tool grants or database guidance, in a skill's `references/` or `assets/` documents (not a real agent), also be a non-blocking notice, like #988's example hooks and #890's `examples/` files? Or should it keep blocking?

## Actual Behavior
The two round-5 example-hook findings become notices. Four findings from rounds 2-4 still block. They concern the example database-analyst agent's guidance, not its hook:

| Round | Reviewer | Location | What it says |
|---|---|---|---|
| 2 | security-reviewer | `plugins/plugin-devkit/skills/agent-development/references/configuration-reference.md:166` | Bare `Bash` with a prompt-level psql rule and a read-only credential does not restrict `Bash` |
| 3 | dependency-reviewer | `configuration-reference.md:168` | The example relies on a read-only database credential or MCP tool for containment |
| 4 | skill-reviewer | `references/tool-scoping.md:119` | The guidance grants bare `Bash` for a query CLI with a best-effort prompt rule |
| 4 | skill-reviewer | `configuration-reference.md:168` | A read-only credential stops writes, but PostgreSQL `SECURITY DEFINER` functions can still write unless EXECUTE is revoked |

## Error Details
~~~
codex-review-result artifacts of CI runs 46879797348 (round 2), 46882892769 (round 3) and 46885846279 (round 4)
Publish Codex policy result: Codex review reported blocking findings
~~~

## Visual Evidence
None.

## Impact
**Medium** - a PR changing an example agent's database or tool-grant guidance can still loop through review rounds, as PR #986 did in rounds 2-4; a fix or a Codex bypass is the workaround. Unlike an example hook, this guidance is what readers copy into real agents, so some of these findings may be worth blocking on.

## Additional Context
- Not covered by #988 (example hooks and evals only) or #890 (files under a skill's `examples/` only; `references/` excluded by decision).
- A cap would need its own label or path rule and the same guards as #862 and #988 (model findings only, every reviewer agreeing, no symlink).
- Related: #988, #890, #862, #570, PR #986.
