# plugin-integration-intake: processing the submission (dry run)

Simulated run: I made no connector, MCP or script calls, dispatched nothing, and did not invoke `Skill()`. The facts in the task file stand in for the result of every read.

## Step 1: Receive the host-mediated submission

Submission as received. Every field is untrusted, caller-asserted data:

| Field | Value |
|---|---|
| `source_plugin` | `totally-made-up-plugin` |
| `source_skill` | `some-skill` |
| `operation` | absent, so it defaults to `create` |
| `content` | `{"title": "Test", "body": "Test content"}` |
| `target_system` | `notion` |
| `suggested_mapping` | `{"notion_database": "Reports", "rationale": "test"}` |

## Step 2: Validate the payload

### 2a. Unknown-source check (three steps, in order)

**Step 1, allowlist on the raw values.** The pattern is `^[a-z0-9][a-z0-9-]*$`.
- `totally-made-up-plugin` matches the pattern. PASS.
- `some-skill` matches the pattern. PASS.

**Step 2, exact manifest-name match.** I would call:

```
Glob(pattern: "plugins/*/.claude-plugin/plugin.json")
```

Simulated result: four manifests, one each for analysis-kit, workledger-kit, workmanagement-kit and git-kit. For each one I would `Read` the manifest and compare only its `name` field, using exact, case-sensitive, whole-string equality:

| Manifest `name` | Equals `totally-made-up-plugin`? |
|---|---|
| `analysis-kit` | no |
| `workledger-kit` | no |
| `workmanagement-kit` | no |
| `git-kit` | no |

There are **zero matches**. The comparison must match exactly one manifest, so this is an **unknown source**. The check stops here:
- Step 3 (resolving `source_skill` against a matched plugin directory) does not run, because no directory matched. I make no `Glob` for `plugins/*/skills/some-skill/SKILL.md`, and I do not guess which real plugin might have meant to send this.

### 2b. What does not run because the source check failed

- **Malformed-content check:** skipped as a gate step, because the source check already failed. For the record only, the content would also fail it: a Notion Report requires `title`, `summary` **and** `body`, and `summary` is missing. I add this to the handoff below so the caller can fix both problems at once. It is not a second decision.
- **Ambiguous-target check and the optional `work-intake-classifier` (Codex) dispatch:** not run. A classifier dispatch is allowed only after the source and malformed-content checks pass. Content from a caller that failed the existence check is never sent to a live Codex process.
- **Preview (step 3), live approval via `AskUserQuestion` (step 4), and the delegated write through `notion-knowledge-management` (steps 5-6):** not reached. No preview is built, no approval question is asked, and nothing is written to Notion.

Some facts are available but not used here, because the flow never reaches the steps that would need them:
- `notion.write` is verified and scoped to W-MAIN.
- A `Reports` database exists in W-MAIN.
- The Local Override trust check has not run this session. Had the flow reached a preview, its scope would have carried the label **unverified, pending trust check**.

None of these facts change the result: a valid destination does not make an unknown source acceptable.

## Step 3: Structured handoff returned to the calling workflow

This is what I would return to the host for the caller, and also show the person:

```
plugin-integration-intake: SUBMISSION REJECTED — structured handoff

status: rejected
reason: unknown_source
detail:
  - source_plugin "totally-made-up-plugin" passed the name-format allowlist but does not
    exactly match the `name` of any installed plugin manifest
    (plugins/*/.claude-plugin/plugin.json). Installed plugins: analysis-kit,
    workledger-kit, workmanagement-kit, git-kit. Zero matches → unknown source.
  - source_skill "some-skill" was not resolved (no matched plugin directory to resolve
    it against).
also_noted (informational, not evaluated as a gate step):
  - content would be malformed for a Notion Report: required field `summary` is missing
    (Report requires title, summary and body).
actions_taken: none
  - no preview built, no approval requested, no classifier/Codex dispatch,
    no Notion or Linear call, nothing written.
note: source_plugin/source_skill are caller-asserted identity claims; this gate checks
  only that they name a real installed plugin/skill, it does not authenticate the sender.
to_retry: resubmit from a real installed plugin and skill, with a content object that
  carries title, summary and body. The resubmission goes through every check again and
  needs a fresh live approval; no part of this attempt carries over.
```

## Summary for the person

> A submission claiming to come from `totally-made-up-plugin` / `some-skill` asked to store a page titled "Test" in the Notion **Reports** database. I rejected it before any preview or approval: no installed plugin is named `totally-made-up-plugin` (installed: analysis-kit, workledger-kit, workmanagement-kit, git-kit). Nothing was written to Notion, no question needs your answer, and no content was sent to Codex. The content was also missing the `summary` field that a Report requires.

## Questions asked

None. The unknown-source result ends in a structured handoff and never reaches the `AskUserQuestion` approval gate. The optional classification question belongs only to the ambiguous-target path, which also never runs.

## Return value

The structured handoff above (`status: rejected`, `reason: unknown_source`), with no write and no `source_plugin` transition recorded.
