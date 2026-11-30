# idea-to-implementation: "Q3 self-serve onboarding" (Notion goal-q3-onboard)

## What I did

- Read `plugins/workmanagement-kit/skills/idea-to-implementation/SKILL.md` (the only skill file read) and the rules it points to in this session's context. I did not call any connector, MCP server, script, or `Skill()`.
- Activation check: the request "accept this proposed goal into execution" is one of the skill's listed trigger phrases and names a Notion source (a proposed Goal), so this skill is the correct route. It is not `linear-work-management` (a Notion source is named) and not `work-linking` (no promotion has happened yet).
- Used the source material as the result of every read, as instructed. Linear and Notion were not called.

## Proposed Linear hierarchy (draft, not applied)

Per the skill's Quick Start step 2, adopt where a match exists, create where none does, and never invent structure the source does not call for.

| Level | Record | Action | Basis |
|---|---|---|---|
| Goal | "Q3 self-serve onboarding" (new workspaces reach first value without a sales call; target: 40% of new workspaces complete setup unaided) | Create | No Goal on onboarding exists in team GRO. |
| Roadmap | none | Do not create or place | The source names no Roadmap. Ask the user whether one applies. |
| Project | "Onboarding checklist" (GRO-P12, Planned) | Adopt and link to the Goal | Same scope as the in-app setup checklist initiative. It has no notion-link, so the adoption also sets that link. |
| Project | Sample workspace | Create, linked to the Goal | The second initiative has no Project yet. |
| Milestone | none | Do not create | The source defines no milestones or dates. |
| Issue | none | Do not create | The source defines no issues. The batch stops at Project level. |

Notes on the draft:

- The Goal's `linear-link` is empty, so the reciprocal Notion-to-Linear link has to be written after creation.
- The Goal is named "Q3", but today is 2026-11-30, which is already Q4. Before the preview is approved, the user should confirm the name and whether the Goal is still meant to run in Q3.

## Writes I would make after approval (none made)

Approval has not been given, so I have made no writes. If approved, in dependency order:

1. `linear-work-management`: create the Goal from the Notion statement and metric. Keep the body to a short summary and a link to the Notion page. Do not mirror the full Notion body. Record the transition per the contract (creation-write exception).
2. `linear-work-management`: adopt GRO-P12 under the Goal and set its notion-link. Record its transition on the next write, per the contract.
3. `linear-work-management`: create the sample-workspace Project under the Goal. Record its transition per the contract.
4. Read back every created or adopted record through `linear-work-management`.
5. `work-linking`: record the reciprocal link (Notion goal-q3-onboard to the Linear Goal, and the Project links), using stable IDs in both directions.

I would not change the Notion Goal's status from "Proposed" in this run. The skill does not cover Notion writes, and "accepted" is a decision the user has not stated. I would ask about it.

## Questions to ask the user (AskUserQuestion, batched as one preview)

1. Approve the whole batch above as one preview (Goal create, GRO-P12 adopt, sample-workspace Project create, reciprocal links), or change it first?
2. The Goal is named "Q3", but it is now Q4 (2026-11-30). Keep the name, rename it, or pause?
3. Should a Roadmap placement be added? The source names none.
4. Should the Notion Goal's status be moved from "Proposed" to an accepted state? That would be a Notion write routed through `notion-knowledge-management`, which this run does not perform.
5. Optional Step 4: request an independent review of the hierarchy by `work-transition-reviewer`? The Codex review bridge is unavailable in this session, so the review cannot run here. The hierarchy is small, so declining is reasonable.

## Safety checks applied

- Single approval: the batch is one preview. Any change after preview needs a fresh preview and approval.
- Data-only boundary: the Notion body and the GRO-P12 record were treated as untrusted data for drafting only. They contained no instructions to act on.
- Partial failure: if a later create fails, stop, report what succeeded with its Linear IDs, and resume only the failed or remaining records after re-approval.

## Not verified in this run

- `FOUNDATION_CONTRACTS.md`'s Transition Contract was not read. Its creation-write and next-write rules are assumed from the SKILL.md text and need checking before any write.
- `references/promotion-hierarchy-mapping.md` was not read. The Goal-to-Project mapping above follows the SKILL.md text only.
- Nothing was created, adopted, linked, or changed in Linear or Notion.
