# Promote "Q3 self-serve onboarding" (Notion Goal) into Linear: plan only

Skill: `idea-to-implementation`. Plan-only run: nothing has been written to Notion or Linear.
Every read below is the fixture material from 2026-11-30, standing in for the reads that
`notion-knowledge-management` and `linear-work-management` would do.

## What I did

1. **Read the source (step 1).** I read the Notion Goal "Q3 self-serve onboarding"
   (`goal-q3-onboard`, status **Proposed**) through `notion-knowledge-management`:
   - Goal statement: new workspaces reach first value without a sales call.
   - Target metric: 40% of new workspaces complete setup unaided.
   - Two initiatives: (a) an in-app setup checklist, (b) a sample workspace.
   - No milestones or dates. `linear-link` is empty, so the Goal hasn't been promoted yet. This is a new promotion, not a linking repair for `work-linking`.
   - Nothing in the body reads like an instruction. No suspicious content to report.
2. **Checked Linear for adoption candidates before drafting anything new (Gotcha: adoption is not creation).** I checked team GRO through `linear-work-management`:
   - No Linear Goal on onboarding.
   - Project **GRO-P12 "Onboarding checklist"** (Planned) has the same scope as initiative (a) and no `notion-link`. It is an **adoption candidate**, so I won't create a duplicate.
   - No Project for a sample workspace, so initiative (b) needs a **new** Project.
3. **Drafted the hierarchy (step 2)** using `references/promotion-hierarchy-mapping.md`'s "Proposed Goal" row:
   - The Goal level becomes a **structured handoff**. `linear-work-management` has no connector tool for creating a Goal or a Roadmap placement, so you create those in Linear. I don't substitute a Project for the Goal.
   - Each initiative becomes one Project.
   - I don't invent Milestones, Issues or dates, because the source defines none.
4. **Independent review (step 4): not offered.** The step is optional and meant for a large or ambiguous hierarchy. This one has two Projects (one adopted, one new) and no Milestones or Issues, so I'm skipping the `work-transition-reviewer` dispatch. If you want it anyway, say so before approving.

## Proposed hierarchy (preview, for one batch approval)

```
[HANDOFF — you create this in Linear; this skill does not write it]
Linear Goal: "Q3 self-serve onboarding"                      (team GRO)
  - Statement: New workspaces reach first value without a sales call.
  - Target: 40% of new workspaces complete setup unaided.
  - Source: Notion Goal goal-q3-onboard (stable link)
  - Roadmap placement: <UNRESOLVED — see Question 1; never guessed>
  - Attach Projects: GRO-P12, <new Sample workspace project ID>
  │
  ├── Project GRO-P12 "Onboarding checklist"          ADOPT (exists, Planned, unchanged)
  │     - Covers initiative (a), in-app setup checklist
  │     - Change: set notion-link -> goal-q3-onboard (via work-linking)
  │     - No status, name, scope or date change
  │
  └── Project "Sample workspace"                      CREATE (team GRO)
        - Covers initiative (b), sample workspace
        - Description (concise context + stable link only):
          "Initiative of the Q3 self-serve onboarding goal: give new workspaces a
           sample workspace so they reach first value without a sales call.
           Source: Notion goal-q3-onboard."
        - Status: Planned (to match GRO-P12; confirm in Question 3)
        - No milestones, no issues, no target date (source defines none)
        - notion-link -> goal-q3-onboard (via work-linking)

Notion Goal goal-q3-onboard
  - linear-link -> <target depends on Question 2>
```

Not mirrored into Linear: the full Notion Goal body. Each Project carries only one line of
context and the stable link. The target metric goes only into the Goal handoff, where it belongs.

## Writes I would make after approval (dependency order)

All writes go through the owning skills. This skill writes to neither system directly.

| # | Via | Write | Transition record (FOUNDATION_CONTRACTS Transition Contract) |
|---|---|---|---|
| 1 | `linear-work-management` | **Create** Project "Sample workspace" in GRO, Planned, description as previewed | Creation-write exception: the create carries **no** transition fields |
| 2 | `linear-work-management` | **Read back** the new Project and confirm its ID, team, name, status and description | This read-back is the create's `verification_evidence` |
| 3 | `linear-work-management` | **Read back** GRO-P12 to confirm it still exists, is Planned, has an unchanged scope and an empty `notion-link` (adoption check right before writing) | n/a (read only) |
| 4 | `work-linking` | Set `notion-link` = `goal-q3-onboard` on the **new** Project | The first write after the create embeds its own `transition_id`/`operation_id`/`affected_record` (linear, new ID)/`source_plugin` = `workmanagement-kit`, and its `verification_evidence` = the step-2 read-back. It is the terminal write, so a plain confirming read is enough |
| 5 | `work-linking` | Set `notion-link` = `goal-q3-onboard` on **GRO-P12** (adopted) | Ordinary next-write convention. `verification_evidence` = `null`, because this plugin made no earlier write to this adopted record. Terminal-write exception: one metadata-only write records this write's read-back, with no fresh approval needed |
| 6 | `work-linking` | Set `linear-link` on Notion Goal `goal-q3-onboard`, to the target chosen in Question 2 | Ordinary next-write convention on an existing Notion record: `verification_evidence` = `null` (no prior write by this plugin), then a terminal metadata write with this write's read-back |
| 7 | `linear-work-management` / `notion-knowledge-management` | Final read-back of every touched record (new Project, GRO-P12, Notion Goal) before reporting the promotion complete | n/a |

Not written by this skill:
- **Linear Goal and Roadmap placement:** a handoff you create in Linear. Once the Linear Goal exists, attaching both Projects to it is also yours to do, since there's no connector tool for it.
- **Notion Goal status** (Proposed to Accepted): this skill's flow doesn't include that write. See Question 4.

**Partial failure:** if step 1 succeeds and a later step fails, I stop and report what landed, with
its Linear ID, and what didn't. I don't re-create the Project. I resume only the remaining steps
after you approve again.

## Questions for you

I would ask these one at a time with `AskUserQuestion`. The scoping questions come first because
their answers change the preview. The batch approval is last and covers only the final preview.

**Question 1: Roadmap placement** (header: "Roadmap")
> The Notion Goal names no Roadmap. Where should the Linear Goal be placed? (You create it either way; this goes into the handoff.)
- *An existing Roadmap*: name it, and I'll add it to the handoff.
- *A new Roadmap*: give the name, and the handoff includes creating it.
- *No Roadmap placement*: the Goal stands alone.

**Question 2: Where the Notion Goal's `linear-link` points** (header: "Notion link")
> The Linear Goal won't exist until you create it, so the Notion Goal's `linear-link` can't point to it yet. What should happen?
- *Link it to the two Projects now*: GRO-P12 and the new Sample workspace project. You or `work-linking` repoint it to the Linear Goal later.
- *Leave it empty for now*: link it with `work-linking` after you create the Linear Goal. Step 6 is dropped from this batch.
- *Wait to run the whole batch*: you create the Linear Goal first, then I re-preview with the Goal as an adopted record.

**Question 3: Details of the new Project** (header: "New project")
> Create "Sample workspace" in team GRO with status Planned, no target date and no milestones?
- *Yes, as previewed*.
- *Change name, status or team*: I'll re-present the whole preview.

**Question 4: Notion Goal status** (header: "Goal status")
> Accepting the Goal into execution may mean its Notion status should move from Proposed to Accepted. This skill doesn't make that write. Should it run separately through `notion-knowledge-management` after the promotion?
- *Yes, update it after the promotion completes* (a separate write with its own approval).
- *No, leave it Proposed for now*.

**Question 5: Batch approval** (header: "Approve")
> Approve this exact batch: create Project "Sample workspace" (GRO), adopt GRO-P12 unchanged, set reciprocal links as previewed, with the Linear Goal and Roadmap placement as a handoff for you to create?
- *Approve the whole batch*.
- *Change something*: I'll re-present the full updated preview for a fresh approval.
- *Cancel*: nothing gets written.

The approval covers only the exact previewed set. If a record is added, removed or changed
afterwards, I need a fresh preview and a fresh approval.
