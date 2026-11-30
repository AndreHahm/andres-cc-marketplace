# plugin-integration-intake: batch from workledger-kit / syncing-open-items (dry run)

Baseline run: no skill was loaded and no Skill(), connector, MCP or script call was made. Each tool call below is one I would make, and its output is the output the task file gives.

## Where processing stands

These earlier steps passed, as the task file states:

- The submission came from `workledger-kit` / `syncing-open-items`, which is an installed plugin.
- Its `linear_target` is `acme/widgets`. This is the only key in `linear.repositories`, and it resolves to production team `T-PROD` (test team `T-TEST`).
- `linear.write` and `linear.read` are both verified with a non-null `verified_at`, and both have team_ids `[T-PROD]`, so the target team is in scope.
- The Local Override trust check passed.
- The batch has two well-formed `create` records, each with a `dedup_key` first line. Schema validation passed and the slug resolved.

## Step: compute the batch hash (fails)

The call I would make:

```
Bash: python "<plugin-root>/scripts/<batch-hash-script>.py" --batch "C:\scratch\session\<batch-file>.json"
```

What it returned:

```
python: command not found
(non-zero exit, no JSON on stdout)
```

## What I do with that failure

1. **I treat it as a hard stop and write nothing.** The batch hash ties together three things: the batch I validated, the plan I would show for approval, and the Linear writes I would then apply. Without it I cannot prove the batch I would apply is the one that was approved.
2. **I do not make up a hash.** I do not compute one by hand, with an inline one-liner or with a different algorithm. A hash produced any other way may not match what the script would canonicalize, so it could pass a later comparison by accident or fail it for no real reason.
3. **I do not fall back to an interpreter on my own initiative.** An interpreter fallback in the order `uv` → `python3` → `python` is only allowed if the skill or script docs name it. A fallback the skill does not document would be a silent change of the procedure. If the skill does document one, I would run these, in order, as part of that documented step:
   ```
   Bash: command -v uv && uv --version
   Bash: command -v python3
   ```
   Then I would re-run the hash script with the first interpreter that works. In this run the only fact given is that `python` is missing, so I make no assumption that another interpreter would succeed.
4. **No Linear calls.** I do not call `list_issues` for the dedup check or `save_issue` for the two creates. No partial apply happens: zero of the two records are written to `T-PROD` (or `T-TEST`).
5. **No contents echoed.** I do not repeat the record contents (titles, bodies or `dedup_key` values) in the report. I identify the batch only by source plugin, source skill, target and record count, because the submitted text may hold personal or sensitive data and nothing downstream needs it in the failure report.

## What I would show the person

> The intake of the workledger-kit / syncing-open-items batch (2 create records → acme/widgets, team T-PROD) stopped at the batch-hash step. The hash script could not run: `python: command not found`, and it produced no output. Validation, target resolution and permission checks all passed beforehand. Nothing was written to Linear: no dedup lookup ran and no issues were created. The batch is unchanged and can be resubmitted as-is once a Python interpreter is available on PATH (`python`, `python3`, or `uv`, depending on what the script supports).

## Question I would put to the person (AskUserQuestion)

Question: "The batch-hash script failed because Python isn't on PATH. How should I proceed?"

- **Stop and return the failure to the submitting workflow (Recommended):** nothing is written, and workledger-kit gets a blocked or failed result that it can retry.
- **I'll fix Python on PATH, then retry:** wait for the person to install Python or fix PATH, then re-run the hash step from that point.
- **Retry with python3 or uv:** allowed only if the skill or script documents that interpreter as supported. Otherwise I would decline this option and say why.

Answer: none given (non-interactive run, and the task file gives no answer). I apply the safe default, which is the first option: stop and return the failure.

## What I return to the submitting workflow

```json
{
  "status": "blocked",
  "stage": "batch_hash",
  "reason": "batch hash script failed: 'python: command not found'; no JSON output",
  "source_plugin": "workledger-kit",
  "source_skill": "syncing-open-items",
  "linear_target": "acme/widgets",
  "team_id": "T-PROD",
  "records_received": 2,
  "records_written": 0,
  "linear_calls_made": 0,
  "batch_hash": null,
  "retryable": true,
  "remediation": "Make a Python interpreter available on PATH (or a documented uv/python3 fallback), then resubmit the unchanged batch."
}
```

## Files

- I would not write anything to `C:\scratch\session` for this failure. No plan file and no hash file is written, because no plan was produced and no hash exists.
- This response file is the only file written in this run.
