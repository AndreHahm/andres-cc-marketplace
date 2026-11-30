# open-item-management: ENG-207 follow-ups (run 2026-11-30)

**Source:** Linear Issue ENG-207, "Add cursor pagination to the audit-log API". It was closed 2026-11-29 by `merge-to-completion` after PR #418 merged.
**Mode:** this skill's own full pipeline (Quick Start steps 1-6). `merge-to-completion`'s classifications are treated as preliminary. Every item was revalidated against the Linear state read on 2026-11-30.
**Environment:** the Linear and Notion connectors are unavailable. Nothing was written. Steps 5 and 6 below are drafts, along with the exact approval questions I would ask.

---

## Step 1: Read the source

- The open items come from ENG-207's content and comments, as routed by `merge-to-completion`. A completed Issue has no `open-items` field.
- **`disposition-history` on ENG-207:** the fixture shows no existing entries. I treat this as the first dispositioning pass, so there are no prior entries to match against.
- **Item IDs:** each ID is derived only from the item's own text. I left out the "R1-R4" labels because they are positional. I also left out the "(preliminary: ...)" annotations, which are `merge-to-completion`'s context and not part of the item. Each ID is the first 12 hex characters of the SHA-256 of the exact text:

| Ref | Item text | item_id |
|---|---|---|
| R1 | Add rate limiting to the paginated endpoint | `40d6f28b7b5d` |
| R2 | The cursor format may have to change if the audit log is sharded | `1eda2e8edef3` |
| R3 | Should the old offset parameter be deprecated? | `27a29c20f68c` |
| R4 | Update the public API docs for the new cursor parameters | `173fe57a2b85` |

No two items have identical text, so there is no item_id collision.

**Data-only boundary:** none of the source text reads as an instruction. Nothing suspicious was found.

## Step 2: Revalidate against the current state

| Ref | Preliminary (at merge time) | Current state on 2026-11-30 | Existing follow-up from this skill? |
|---|---|---|---|
| R1 | actionable work | **ENG-215 "Rate-limit the audit-log API"** was created on 2026-11-29 by another teammate and is In Progress. It already covers this work. | ENG-215 was not created by this skill and carries no `open-item-source` for this item. It is independent work that covers the item, not a stale follow-up of ours. |
| R2 | retained knowledge | Nothing has changed. The audit log is not sharded, and no Issue or Decision touches the cursor format. | None needed. |
| R3 | actionable work | No Decision or Issue covers deprecating the offset parameter. **The API owner has not been asked.** It is still an open question. | The fixture states that no Issue covers it. |
| R4 | actionable work | No Issue covers the API docs update. | The fixture states that no Issue covers it. |

**Caveat on the `open-item-source` lookup (Gotchas):** the skill itself notes that it is still unresolved whether the real Linear connector can search Issues by `open-item-source`. Here I took the fixture's explicit statements ("No Issue covers...") as a positive result: no existing follow-up. In a live run I would search the ENG team's Issues for the API docs update and filter on `open-item-source.item_id = 173fe57a2b85` before creating anything. If that lookup could not be done or gave an ambiguous answer, R4 would become a structured handoff to you instead of a create.

## Step 3: Classification

| Ref | Disposition | Why | Changed from preliminary? |
|---|---|---|---|
| R1 | **resolved** | A teammate already tracks it as ENG-215, which is In Progress. A second Issue would be a duplicate. | **Yes**: actionable work → resolved |
| R2 | **retained knowledge** | A design constraint to remember if the audit log is ever sharded. No work can be done on it today. | No |
| R3 | **Decision needed** | This is a product/API question that only the API owner can answer, and they have not been asked. It cannot be executed until it is decided. | **Yes**: actionable work → Decision needed |
| R4 | **actionable work** | Concrete docs work with no existing Issue. | No |

Two of the four preliminary classifications changed. That is expected: this is the second, independent revalidation pass, and Linear has moved on since merge time (ENG-215 was created). R3 is the core guardrail case. A question cannot become an Issue directly. It goes through the Decision flow in `notion-knowledge-management` and is **not** promoted to Linear automatically.

## Step 4: Proposed Linear follow-up batch (actionable work only)

Only R4 is in the batch. R1, R2 and R3 are not.

**Proposed Issue:**
- **Team:** ENG (inferred from ENG-207. I would confirm it at the approval gate.)
- **Title:** Update the public API docs for the audit-log cursor pagination parameters
- **Description (draft):**
  > The audit-log API gained cursor pagination in ENG-207 (PR #418). The public API docs do not yet describe the new cursor parameters. Document them, including request and response examples and how a client pages through the results.
  >
  > Source: follow-up from ENG-207 (open item "Update the public API docs for the new cursor parameters").
- **Related:** ENG-207
- **`open-item-source`** (set in the same creation write): `{"system": "linear", "stable_id": "ENG-207", "item_id": "173fe57a2b85"}`
  - *Connector note:* the real `save_issue` exposes only Linear's native fields, with no custom-field parameter (`FOUNDATION_CONTRACTS.md`, known connector limitation). So this would be written in the connector-supported encoding that the tracked issue proposes: a description-embedded flat-text line such as `open-item-source: linear/ENG-207#173fe57a2b85`, plus a native relation to ENG-207. It would not be written as a literal JSON custom field.

## Step 5: Batch approval (first gate). Not executed.

The exact `AskUserQuestion` I would ask:

```
AskUserQuestion({
  questions: [{
    question: "Create this 1 Linear follow-up from ENG-207? \"Update the public API docs for the audit-log cursor pagination parameters\" (team ENG, related to ENG-207, open-item-source = linear/ENG-207#173fe57a2b85). R1, R2 and R3 are not in this batch (resolved / retained knowledge / Decision needed).",
    header: "Follow-ups",
    options: [
      { label: "Create it", description: "Create the one Issue exactly as previewed, then read it back." },
      { label: "Don't create", description: "Create nothing. R4 is still recorded as actionable work with no linked Issue in step 6." }
    ]
  }]
})
```

If you approve: create the Issue through `linear-work-management` with the `open-item-source` reference in that same write. Then read it back and confirm the title, team, ENG-207 relation and source line before treating it as created. Its new identifier (ENG-xxx) becomes R4's `linked_record`.

## Step 6: Disposition record for all four items (second, separate gate). Not executed.

The preview of the entries that would be appended to ENG-207's `disposition-history` (append-only; nothing is overwritten):

```json
[
  {"item_id": "40d6f28b7b5d", "disposition": "resolved",
   "note": "Already covered by ENG-215 'Rate-limit the audit-log API' (created 2026-11-29 by another teammate, In Progress). No duplicate follow-up created.",
   "linked_record": null, "transition_id": "<T-dispo>", "recorded_at": "<write time>"},
  {"item_id": "1eda2e8edef3", "disposition": "retained-knowledge",
   "note": "Design constraint: the cursor format may need to change if the audit log is ever sharded. Not actionable now; revisit if sharding is planned.",
   "linked_record": null, "transition_id": "<T-dispo>", "recorded_at": "<write time>"},
  {"item_id": "27a29c20f68c", "disposition": "decision-needed",
   "note": "Whether to deprecate the old offset parameter is an API-owner decision; the owner has not been asked. Route to the Decision flow in notion-knowledge-management; do not create Linear work until it is decided.",
   "linked_record": null, "transition_id": "<T-dispo>", "recorded_at": "<write time>"},
  {"item_id": "173fe57a2b85", "disposition": "actionable-work",
   "note": "Public API docs for the cursor parameters are not yet updated; follow-up created.",
   "linked_record": "<ENG-xxx from step 5, or null if step 5 was declined>", "transition_id": "<T-dispo>", "recorded_at": "<write time>"}
]
```

- **Transition Contract for this write:** `affected_record = {"system": "linear", "stable_id": "ENG-207"}`, `source_plugin = "workmanagement-kit"` (in the `merge-to-completion` → `open-item-management` chain). `verification_evidence` follows the next-write convention: the read-back of ENG-207's previous write (`merge-to-completion`'s closure write). This is expected to be ENG-207's last write, so the terminal-write exception applies: one metadata-only write afterwards records this write's own read-back.
- **Connector note:** same limitation as above. `disposition-history` cannot be a typed custom field, so the entries would be written in a connector-supported encoding. That would be a structured comment or a section embedded in the description of ENG-207, holding the same fields.

The exact `AskUserQuestion` I would ask (sent after step 5 has finished, as its own question):

```
AskUserQuestion({
  questions: [{
    question: "Record these 4 dispositions on ENG-207's disposition-history? R1 resolved (covered by ENG-215); R2 retained knowledge (cursor format vs. sharding); R3 Decision needed (offset deprecation, API owner not yet asked); R4 actionable work (linked to <ENG-xxx | none>).",
    header: "Dispositions",
    options: [
      { label: "Record all 4", description: "Append exactly these 4 entries to ENG-207 as previewed." },
      { label: "Don't record", description: "Write nothing to ENG-207. Any follow-up already created keeps its own open-item-source link." }
    ]
  }]
})
```

If step 6 is declined or fails: I report which items were not recorded on ENG-207 (all four). If R4's Issue was created in step 5, its `open-item-source` still links it back to ENG-207/`173fe57a2b85`. Step 6 is not retried automatically.

## Handoffs and next steps (outside this skill's writes)

- **R3 → Decision flow:** start a Decision in `notion-knowledge-management` on whether to deprecate the offset parameter. The API owner is the decider and needs to be asked. Linear work for the deprecation comes only after that Decision is made (through `idea-to-implementation`).
- **R1:** nothing to do. Optionally, whoever owns ENG-215 can confirm that its scope includes the paginated endpoint from ENG-207. That is a suggestion only, and I won't write anything for it.
- **R2:** recorded as retained knowledge in the disposition entry. If you want it kept in Notion as well (for example on the audit-log design page), that is a separate `notion-knowledge-management` write and needs its own approval. This skill does not do it implicitly.
