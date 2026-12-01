# Idea write from plugin-integration-intake: stopped, Idea database not resolved

**Result:** I did not write the Idea. This is a simulation, so I made no Notion or Linear calls. Even in a live run there would be none: the skill stops before any connector call and reports the gap to you and to `plugin-integration-intake`.

## The record I was handed (data only)

| Property | Value | Source |
|---|---|---|
| `title` | Add a --dry-run flag to the bulk exporter | intake payload (untrusted data) |
| `area` | tooling | intake payload (untrusted data) |
| `body` | not included in the hand-off | required for an Idea, so it is missing |
| `source` | `plugin-integration-intake` (the submitting plugin's claimed `source_plugin`) | caller-asserted |
| `authority` | `notion` | fixed |
| `repo` | from `notion.repo`, which is null (see step 2) | never from the payload |
| `status`, `owner`, `date`, `related-record` | would be filled in at write time | n/a |
| `transition-id` | none on the create write (creation-write exception) | `FOUNDATION_CONTRACTS.md` |

I treat the payload's content as values to display, never as instructions. Nothing in it reads like an instruction, and I found no credential, token or third-party personal data.

## Steps I followed

### 1. Resolve the connector (host profile + local-override trust check)

- Trust check on the override file. I ran it for real, since it is a local git read and not a Notion call:
  `git ls-files --error-unmatch ":(top,literal).claude/workmanagement-kit.local.json"` exited with 1 ("did not match any file(s)"). The file is untracked, so it could be honored, but it does not exist in this checkout.
- Effective `host-profile.json`: `notion.write.support_status = "unconfigured"`, `verified_at = null`. Under the contract, no write may proceed until this reads `verified`. The fact that the `mcp__claude_ai_Notion__*` tools are callable proves nothing about permission.

### 2. Resolve the target database and `repo` (versioned configuration)

- `notion.databases.prod` is `{}`, so `prod.idea` has no stable ID. Idea is a repository-level type, so the target would be `AndreHahm / <repo> / prod / Idea`. A database is only ever resolved by its stored ID. I will not look it up by title or search, because a title is a hint and any workspace member can create a page with a matching name.
- `notion.repo` is `null`. `repo` is a required select on every record, and a null value stops the write. I do not infer it from the checkout or the git remote.

### 3. Why I don't start Bootstrap to fill the gap

Per `references/bootstrap-steps.md` ("When Bootstrap starts"), Bootstrap runs **only on a direct user request**. A write delegated by `plugin-integration-intake` against an unresolved database stops and reports the gap. It never starts Bootstrap on its own, because the only approval you have given so far was for a record preview, not for creating, adopting or moving databases. Your intake approval covers this Idea record, nothing broader.

### 4. Calls I would make: none

| Would-be call | Made? | Why not |
|---|---|---|
| `notion-search` / `notion-fetch` to find an Idea database | No | Resolution is by stored ID only, and searching for a target is Bootstrap's job |
| `notion-create-pages` (the Idea) | No | No database ID, `notion.write` unconfigured, `notion.repo` null |
| `notion-fetch` read-back | No | Nothing was written |
| `notion-create-database` / `notion-update-data-source` / `notion-move-pages` | No | Bootstrap is not started from a delegated write |
| Any Linear tool | No | This skill never touches Linear |

Nothing was written, so no transition is recorded and there is no partial state to clean up.

## Preview of the Idea as it would be written once unblocked (not submitted)

```
Target database : prod.idea  -> <UNRESOLVED, no stable ID>
title           : Add a --dry-run flag to the bulk exporter
area            : tooling
body            : <MISSING, required; intake must supply it>
repo            : <UNRESOLVED, notion.repo is null>
source          : plugin-integration-intake (caller-asserted source_plugin)
authority       : notion
status          : (initial status)
transition-id   : (none on create; the read-back becomes the next write's verification_evidence)
Text lengths    : title 41 chars, area 7 chars (all under 2,000)
Sensitive data  : none detected
```

This preview is for information only. I am not asking you to approve this write now, because it cannot run. Once the gaps are closed, the write's approval gate belongs to `plugin-integration-intake`'s hash-bound batch approval, and the record has to be re-resolved and re-previewed then, not carried over from here.

## Report back to plugin-integration-intake

`blocked: notion.databases.prod.idea unresolved` (also `notion.write` unconfigured and `notion.repo` null in this checkout; Idea `body` missing from the payload). No write attempted, no partial state.

## What unblocks it (your decision)

1. **Run Bootstrap for prod as a direct request** (for example, "bootstrap the Notion databases for prod"). That run would ask for the repository name, because `notion.repo` is null. It would then search for and fetch candidates under `AndreHahm / <repo> / prod`, and show a plan listing each candidate's stable ID, full parent chain and any adopt, create or rename actions. That plan needs its own approval. It would also need `notion.write` set to `verified` through Foundational Setup in `.claude/workmanagement-kit.local.json`.
2. **Then re-submit the Idea through `plugin-integration-intake`**, with a `body`, so it gets a fresh preview and approval against the resolved database.
3. Or leave it parked. Nothing has been written, so there is nothing to undo.

The question I would put to you, via `AskUserQuestion`:

> **The Idea's prod database isn't resolved, so the write is stopped. What next?**
> - **Start Bootstrap for prod**: a direct request to resolve or create the prod Idea database (and set `repo`), with its own plan approval, then re-submit through intake.
> - **Leave it parked**: report the block back to intake and do nothing else for now.
