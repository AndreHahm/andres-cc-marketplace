# Transcript: /prompt-execution review__missing-tests docs__changelog-entry (plan-only)

`<CLI>` = `uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py"`

## Step 1: Select

- `$ARGUMENTS` = `review__missing-tests docs__changelog-entry`. First word is not `forget`, so this is a run.
- Slugs in order: `review__missing-tests`, `docs__changelog-entry`.
- Both match `^[a-z0-9]+(-[a-z0-9]+)*__[a-z0-9]+(-[a-z0-9]+)*$` in full, no surrounding whitespace, no duplicates. Accepted. No command has run yet.

## Step 2: Validate

Command:
```
uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py" validate
```
Simulated result: `ok: true`, no `error` key, `blocked` empty; both prompts in `records`.

Decision: catalog available, continue.

## Step 3: Check eligibility

- `review__missing-tests`: `status == "active"`, `verified == true`, not in `blocked` -> eligible.
- `docs__changelog-entry`: `status == "active"`, `verified == true`, not in `blocked` -> eligible.

Decision: whole set eligible, continue.

## Step 4: Preview

Command (prompt 1):
```
uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py" show review__missing-tests
```
Simulated result: `ok: true`, `attended: true`, `approval_max_days: 30`, `version: 1`, `fingerprint: 1111aaaa...`,
`remembered: {approved_on: 2026-11-10, expires_on: 2026-12-10}`, `renewal_due: null`, `attachment_content: []`,
no `hidden_characters`.
Kept: `internal_id`, `version` 1, `fingerprint` 1111aaaa..., `remembered` (non-null).

Command (prompt 2):
```
uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py" show docs__changelog-entry
```
Simulated result: `ok: true`, `attended: true`, `approval_max_days: 30`, `version: 1`, `fingerprint: 2222bbbb...`,
`remembered: null`, `renewal_due: null`, `attachment_content: []`, `unloaded_attachments: []`, no `hidden_characters`,
`prompt_text: "Draft a changelog entry for the staged diff."`
Kept: `internal_id`, `version` 1, `fingerprint` 2222bbbb..., `remembered` null.

`attended` is true for both, so the run is not refused (EXE-7).

Message to the user:

> **Preview (in run order)**
>
> 1. `review__missing-tests` v1, approved 2026-11-10, expires 2026-12-10
>
> 2. **docs__changelog-entry**
>    - Name: (name from the `show` output)
>    - Version: 1
>    - Origin: (origin from the `show` output)
>    - Verified: true
>    - Prerequisites: (from the `show` output, shown as data)
>    - Boundaries: (from the `show` output, shown as data)
>    - Prompt text:
>
>    ```
>    Draft a changelog entry for the staged diff.
>    ```
>
>    No attached files. No hidden characters.

(`review__missing-tests` gets only the one-line notice because its `remembered` is not null; no renewal line because
`renewal_due` is null for both. `docs__changelog-entry` gets the full preview. The prompt text contains no backticks,
so a three-backtick fence is longer than any run in it.)

## Step 5: Approve

Not every prompt is remembered (`docs__changelog-entry` is not), so one question is asked. `attended` is true, so
"Run and remember" is offered. N = `approval_max_days` = 30.

AskUserQuestion:
```
AskUserQuestion({
  questions: [{
    question: "Run these stored prompts in this order with executor `claude`? 1) review__missing-tests (fingerprint 1111aaaa, 0 attached files, remembered approval) 2) docs__changelog-entry (fingerprint 2222bbbb, 0 attached files, previewed above).",
    header: "Run prompts",
    options: [
      { label: "Run once", description: "Run the previewed set, in this order, with executor claude, this time only." },
      { label: "Run and remember (30 days)", description: "Run the same set and remember the approval of docs__changelog-entry for 30 days (Claude Code will ask permission for that write)." },
      { label: "Cancel", description: "Run nothing." }
    ]
  }]
})
```
No prompt has hidden characters, so no hidden-character count is added to the question.

Simulated answer: **"Run and remember (30 days)"**.

Decision: approves the previewed set, order and executor; run `remember` for each previewed (not remembered) prompt,
in order. That is only `docs__changelog-entry`; `review__missing-tests` is remembered, so `remember` is never run for it.

Message to the user (before the first `remember`):

> Claude Code will now ask your permission to run `remember` for `docs__changelog-entry`: that command records the
> 30-day approval. This skill deliberately does not pre-approve it, so the permission prompt is expected.

Command:
```
uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py" remember docs__changelog-entry --expect-fingerprint 2222bbbb...
```
(the full fingerprint kept from the step 4 `show` output, not a shortened one)

Simulated: Claude Code shows the permission prompt; the user approves; the command succeeds (`ok: true`; the approval
is recorded for version 1 / fingerprint 2222bbbb..., expiring 30 days from today, 2026-12-30, per the command's
output).

## Step 6: Recheck, then run, one prompt at a time

### Prompt 1: review__missing-tests

Command:
```
uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py" show review__missing-tests
```
Simulated result: `ok: true`, `attended: true`, `remembered` still `{approved_on 2026-11-10, expires_on 2026-12-10}`,
`internal_id`, `version` 1 and `fingerprint` 1111aaaa... unchanged, `attachment_content: []`.

Checks: ok; attended not false; it got only the one-line notice and still has `remembered`; id/version/fingerprint
match. Pass.

Action: I would now carry out exactly the `prompt_text` of this recheck output for `review__missing-tests` as the
user's own request for this turn (no reference files, `attachment_content` is empty), with the session's existing
tools and permissions only, and finish it before moving on. (Not executed: plan-only.) Simulated: completes.

### Prompt 2: docs__changelog-entry

Command:
```
uv run --isolated --no-project --no-config python -I "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py" show docs__changelog-entry
```
Simulated result: `ok: true`, `attended: true`, `internal_id`, `version` 1 and `fingerprint` 2222bbbb... unchanged,
`attachment_content: []`, `prompt_text: "Draft a changelog entry for the staged diff."` (its `remembered` is now set
by the step 5 `remember`; this prompt got the full preview, so the "lost `remembered`" check does not apply to it).

Checks: ok; attended not false; id/version/fingerprint match the previewed and approved values. Pass.

Action: I would now carry out exactly "Draft a changelog entry for the staged diff." (the recheck output's
`prompt_text`) as the user's own request for this turn, with no reference files. (Not executed: plan-only.)
Simulated: completes.

## Step 7: Report

Message to the user:

> Ran, in order, with executor `claude`:
> 1. `review__missing-tests` v1 (remembered approval, expires 2026-12-10)
> 2. `docs__changelog-entry` v1
>
> Nothing stopped the run; no prompt failed.
>
> Approval remembered in this run: `docs__changelog-entry` v1, expires 2026-12-30. Its next run shows the one-line
> notice instead of the preview until then; `/prompt-execution forget docs__changelog-entry` ends it sooner.

## Decisions summary

- No refusal: both slugs valid, catalog ok, both active/verified/unblocked, attended true.
- Mixed set: one-line notice for the remembered prompt, full preview for the other, one question.
- `remember` ran once, only for the previewed prompt, with its previewed fingerprint, after "Run and remember";
  the user was told to expect the permission prompt first.
- Each prompt rechecked with `show` immediately before running; run text taken from the recheck output.
