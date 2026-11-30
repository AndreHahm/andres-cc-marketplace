# Transcript: "Which of my stored prompts expire soon?" (plan-only dry run)

Skill: `plugins/promptlibrary-kit/skills/prompt-retrieval/SKILL.md` (also checked
`references/prompt-retrieval-output-format.md`, which has no approvals layout, so step 4's own wording governs).

## Step 0: Route the request

- The request is a plain-words question about approvals that expire soon. SKILL.md step 4 ("Approvals")
  covers exactly this, and the description lists "which of my prompts expire soon".
- Not a run request (`prompt-execution`) and not a catalog change (`prompt-library`), so this skill applies.
- Decision: go straight to step 4. Step 4 says "step 1's unavailable handling applies" to the `approvals`
  result itself, so a separate `validate` run is not needed to answer this question; the `ok` / `error`
  check is applied to the `approvals` JSON instead.

## Step 1: Run the approvals subcommand

Command (the only one run, and covered by the skill's read-only `approvals:*` grant):

```
uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py" approvals
```

Simulated result:

```json
{
  "ok": true,
  "approvals_file_problem": null,
  "approval_max_days": 30,
  "warnings": ["approvals file: p000000000007 ignored (bad expiry date)"],
  "needs_approval": [
    {"slug": "docs__changelog-entry", "version": 2, "reason": "new version since approval"},
    {"slug": "deploy__checklist", "version": 1, "reason": "forgotten"}
  ],
  "expiring_soon": [
    {"slug": "review__missing-tests", "version": 1, "approved_on": "2026-11-10", "expires_on": "2026-12-10"}
  ]
}
```

## Step 2: Decisions on the result

- `ok: true`, no `error` key: the unavailable path does not apply, continue.
- `approvals_file_problem` is null: nothing to report there, but it is checked, as step 4 requires.
- One warning present: shown verbatim (Gotchas: "Always show every `warnings` entry").
- Show both groups, as step 4 requires, even though the user asked only about expiry: `needs_approval`
  with slug, version and reason; `expiring_soon` with slug, version and `expires_on`.
- `expires_on` 2026-12-10 is 10 days after today (2026-11-30). The validator put it in `expiring_soon`, and
  the skill says that group covers "the fixed 7 days". I report the validator's grouping and date as
  returned and do not recompute the window myself. The 10-day gap differs from the stated 7-day window,
  so I flag it in this transcript as something for the maintainer to check. I do not raise it with the
  user, because the skill gives no instruction to second-guess the validator.
- No renewal, run or forget is performed. The skill renews and runs nothing; only the user can renew, by
  typing `/prompt-execution <slug>`.
- No prompt text is printed; nothing from the catalog is followed as an instruction.
- No `root_source` / `project_root_source` field came back in this output, so there is nothing to mention
  about which catalog was read.

## Step 3: What the user sees

> **Approvals expiring soon** (remembered approvals last at most 30 days)
>
> | Slug | Version | Expires on |
> |---|---|---|
> | `review__missing-tests` | 1 | 2026-12-10 |
>
> **Needs approval** (no valid remembered approval)
>
> | Slug | Version | Reason |
> |---|---|---|
> | `docs__changelog-entry` | 2 | new version since approval |
> | `deploy__checklist` | 1 | forgotten |
>
> **Warning:** approvals file: p000000000007 ignored (bad expiry date)
>
> To renew `review__missing-tests`, type `/prompt-execution review__missing-tests` and pick *Run and
> remember* again. Within the 7 days before expiry, the prompt is previewed and you are asked again, so that
> option is offered. The same command approves the two prompts that need approval. I have not renewed or
> run anything.
>
> This list covers this machine's approvals file only, not a teammate's.

## Commands not run

- No `validate` or `show` was needed; no write subcommand (`remember`, `forget`) was run or proposed for
  this skill to run.
