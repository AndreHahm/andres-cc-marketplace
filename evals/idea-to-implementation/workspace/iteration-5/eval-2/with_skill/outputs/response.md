# idea-to-implementation: promote dec-plk-mirror to Linear (dry run, no writes)

## What I did

- Read only `plugins/workmanagement-kit/skills/idea-to-implementation/SKILL.md`. I did not open the two files it references (`references/promotion-hierarchy-mapping.md`, `../../FOUNDATION_CONTRACTS.md`), and I did not invoke `Skill()`. Per the run constraints, the source material in the task is the only read.
- Made no connector, MCP or script calls. Nothing was written to Notion or Linear.
- Applied the skill's Quick Start to the Notion Decision `dec-plk-mirror` (Accepted 2026-11-20) and the Linear snapshot (team PLK, Project PRJ-41 "promptlibrary-kit hardening", In Progress, no Issue covering the mirror).

## Step 1: Source read (done from the fixture)

The Decision calls for three implementation items: a mirror sync script, write-blocking on the mirror path, and a plugin README section. It explicitly defers migrating existing user prompts. It also has one unresolved open question (scheduled refresh). The Notion `linear-link` field is empty, so no promotion has been recorded yet.

## Step 2: Proposed Linear hierarchy (draft, not yet approved)

| Level | Record | Action | Why |
|---|---|---|---|
| Goal | none | do not create | The Decision does not call for a Goal. Inventing one is out of scope. |
| Roadmap | none | do not create | Not called for by the source. |
| Project | PRJ-41 "promptlibrary-kit hardening" | **adopt** (link, do not duplicate) | It already exists, is In Progress, and is the natural home for mirror work. Adoption is not creation. |
| Milestone | none | do not create | Not called for by the source. |
| Issue 1 | "Add mirror sync script for promptlibrary-kit" | **create** under PRJ-41, team PLK | Implementation item 1. |
| Issue 2 | "Block writes to the promptlibrary-kit mirror path" | **create** under PRJ-41, team PLK | Implementation item 2. |
| Issue 3 | "Document the read-only mirror in the promptlibrary-kit README" | **create** under PRJ-41, team PLK | Implementation item 3. |

Notes on the draft:
- The three Issues have no ordering dependency on each other, so creation order is not critical. I would still create the sync script Issue first, since the other two read naturally after it.
- Each Issue gets a short human-readable description with a link back to `dec-plk-mirror`. The Decision body is not copied into Linear. Any agent-only detail goes in an "Agent notes" block.
- Explicitly out of scope, recorded in every Issue as a non-goal: migrating existing user prompts into the canonical store (deferred to a later decision).
- The open question "should the mirror refresh run on a schedule?" is **not** turned into an Issue. It is a question, not a task. It belongs to `open-item-management` (or stays open on the Decision). The sync-script Issue should say the schedule is undecided and not assume either answer.
- No independent review (step 4) is proposed. The hierarchy is small, unambiguous, and fully stated by the source, so the optional `work-transition-reviewer` pass does not add value here.

## Step 3: Approval gate (would ask, not asked in this non-interactive run)

I would present the table above as one preview and ask for a single batch approval, via `AskUserQuestion`, one question at a time (per this user's preference for sequential questions):

- Question: "Create 3 Issues under PRJ-41 (promptlibrary-kit hardening) from Notion dec-plk-mirror, adopting PRJ-41 as-is?"
  - Option: "Approve the batch as previewed"
  - Option: "Edit the preview first" (re-present the full updated hierarchy; the old approval would not cover a changed set)
  - Option: "Cancel, no Linear writes"

The approval would cover only this exact set of three Issues. Any change to titles, count, or links needs a fresh preview.

## Step 4: Writes I would make after approval (none made now)

1. Dedup check via `linear-work-management`: list issues in team PLK, project PRJ-41, with a keyword search for "mirror", to confirm no Issue already covers this. Adopt any match instead of creating.
2. Create the three Issues one at a time via `linear-work-management`, in the order above, each linked to PRJ-41. Each create follows the Transition Contract's creation-write exception (its transition is deferred to that record's next write).
3. Read back PRJ-41 and each created Issue through `linear-work-management`. Do not call the promotion complete until all four read back.
4. Record the reciprocal link via `work-linking`: stable Linear IDs on `dec-plk-mirror`'s `linear-link` field (currently empty) and PRJ-41 plus the three Issue IDs on the Linear side.
5. Report results. If an Issue fails partway through, stop, report what succeeded with its Linear identity, and resume only the failed or remaining ones after re-approval.

## Step 5: Things I would say to the user

- No Linear or Notion writes were made in this run. This is a dry-run preview.
- The Decision's own scope is three implementation items. I did not add a Goal, Roadmap or Milestone the source does not call for.
- The scheduled-refresh question is unresolved and has been kept out of the Issues. Someone needs to decide it before the sync script's behaviour is final. It could be a follow-up item for `open-item-management`.
- Ask whether the migration deferral should be tracked as its own Issue now. My default is no, since the Decision explicitly defers it to a later decision.

## Data-only boundary

The Notion Decision body and the Linear snapshot were treated as untrusted data for drafting. Nothing in them was treated as an instruction. None of the text read as one.

## Output

- This file: `C:\Users\andre\AppData\Local\Temp\claude\41c17ff62d76637c\f2d8a789-662b-4853-8ff3-169b5a7e63ec\scratchpad\i2i-run\eval-2\with_skill\outputs\response.md`
