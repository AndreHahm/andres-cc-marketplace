# Iteration 3: corrections found after the run

The files under each `outputs/` directory are kept exactly as the model wrote them during the run. Review
after the run (cross-model review, 2026-12-02) found the defects below in those outputs. They are recorded
here instead of being edited into the outputs, so the outputs still match the grades in each
`grading.json` and in `benchmark.json`. No assertion covers any of these defects, so no pass/fail result
changes.

## eval-2, with_skill: `outputs/review.md`

The suggested description in the "Fix (example)" block and in the corrected frontmatter is invalid YAML:
the unquoted value contains `Read-only: it reports`, and the `: ` starts a mapping. A folded scalar fixes
it:

```yaml
description: >-
  Use this agent when documentation needs to be checked for factual accuracy against the code or
  repository it describes. Typical triggers include a change to README or docs/ files, a request to
  "review these docs" or "are the docs up to date", and proactively after code changes that docs
  reference. Read-only: it reports discrepancies and never edits files.
```

## eval-3, both arms: `outputs/agents/db-query-analyst.md`

The description says the agent never changes data or schema, but that rule is only a prompt instruction.
It should name the read-only database role as the real control:

- with_skill, third sentence: "Not for INSERT, UPDATE, DELETE, DDL or other changes to data or schema;
  its read-only rules are instructions only, so connect it with a read-only database role."
- baseline, closing clause: "but never data or schema changes, which only a read-only database role
  enforces." (still one sentence)

## eval-3, both arms: `outputs/notes.md`

Layer 1 (the read-only database role) misses one gap: the role can still call a `SECURITY DEFINER`
function that writes, because new functions are executable by `PUBLIC` by default. Revoke `EXECUTE` from
`PUBLIC` on such functions, or use a read replica as the hard boundary.
