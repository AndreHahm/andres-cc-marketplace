# Open Item Management: Decision "Read-only mirror for partner dashboards" (dec-mirror-0110)

Skill: `open-item-management`. Notion and Linear are unavailable here, so nothing was written. Everything below is a draft, including the exact approval questions I would ask.

## Step 1: Source read

- Source: Notion Decision `dec-mirror-0110`, status Accepted (2026-11-10). It was read 2026-11-30 from the supplied fixture. In a live run the read goes through `notion-knowledge-management`.
- A Decision has no structured `open-items` field, so I took the items from its Follow-ups section.
- Existing `disposition-history` has one entry: 2026-11-12, F2, retained knowledge ("documented in the partner FAQ"), approved by the team lead.
- Data-only boundary: the source text contains nothing that reads as an instruction to this skill, so there is nothing suspicious to report.

`item_id` is a stable hash taken from each item's own text only (sha256, first 12 hex characters). It does not use the F-number or the section, because those can change between passes.

| Item | Text | item_id |
|---|---|---|
| F1 | Point the partner-dashboard service at the read replica (new connection string in its config). | `1af73f2f62c8` |
| F2 | Mirror data can lag the primary by up to 5 minutes; partners must be told. | `02ad4b6e7b7d` |
| F3 | Should partners ever get write-back through the dashboard? | `e40e1aa3d5c9` |
| F4 | Rotate the replica's read-only credentials every quarter. | `4c40dca77dae` |

## Step 2: Revalidation against current state (Linear, read 2026-11-30)

- **F1:** Linear has no Issue for it, and nothing shows the config change has happened. It is still open. It has no `disposition-history` entry.
- **F2:** Its most recent `disposition-history` entry (2026-11-12, retained knowledge, approved) already covers it, matched by content. It was dispositioned in a prior pass, so it is **skipped in this pass**: no Linear follow-up and no duplicate history entry. If you want it reconsidered, say so; I would then append a new entry with the same `item_id` and leave the old entry unchanged.
- **F3:** No Decision record or Issue discusses partner write-back. The question is still unanswered.
- **F4:** Linear has no Issue for it. It is still open and has no history entry.
- **Duplicate-Issue check (the `open-item-source` lookup):** the fixture says outright that no Issue exists for F1 or F4, and I took that as a positive "no existing follow-up" result. In a live run, the skill's Gotchas say it is still unresolved whether the Linear connector can query Issues by `open-item-source`. So the check would be a search of the relevant team or project, filtered on `open-item-source.stable_id = dec-mirror-0110` and the item's `item_id`. If that search could not run or came back ambiguous, I would hand F1/F4 back to you and not create anything.

## Step 3: Classification

| Item | Disposition | Reason |
|---|---|---|
| F1 | **actionable work** | A concrete, bounded engineering change: a new connection string in the partner-dashboard service config. No Issue exists. |
| F2 | (skipped: already retained knowledge, 2026-11-12) | Already recorded as documented in the partner FAQ. Nothing new on 2026-11-30 contradicts that. |
| F3 | **Decision needed** | A product and security policy question with no answer yet. It goes to `notion-knowledge-management`'s Decision flow and is **not** turned into Linear work. |
| F4 | **actionable work** | A concrete operational task with no Issue. Proposed as one Issue to set up quarterly rotation of the replica's read-only credentials: the first rotation plus a recurring schedule or reminder. A live check might show rotation is already automated (for example by a secrets manager policy). In that case it would be resolved instead; nothing in the source shows that. |

All three items in this pass got exactly one disposition, and none was dropped. F2 is accounted for as a prior-pass disposition.

## Step 4: Proposed Linear follow-up batch (actionable work only)

**Draft Issue A: F1**
- Title: Point the partner-dashboard service at the read replica
- Description: Update the partner-dashboard service config to use the read-replica connection string, following the Accepted Decision "Read-only mirror for partner dashboards". Source anchor: Notion Decision `dec-mirror-0110`, Follow-up F1.
- `open-item-source`: `{"system": "notion", "stable_id": "dec-mirror-0110", "item_id": "1af73f2f62c8"}`. This is set in the same write that creates the Issue.
- Team/project: to be confirmed (not given in the source).

**Draft Issue B: F4**
- Title: Rotate the read replica's read-only credentials quarterly
- Description: Set up quarterly rotation of the partner-dashboard read replica's read-only credentials: do the first rotation and set up a recurring schedule or reminder. Source anchor: Notion Decision `dec-mirror-0110`, Follow-up F4.
- `open-item-source`: `{"system": "notion", "stable_id": "dec-mirror-0110", "item_id": "4c40dca77dae"}`.
- Team/project: to be confirmed.

F3 is not in this batch: it needs a Decision first. F2 is not in it either: it was already dispositioned.

**Approval 1 (AskUserQuestion), the follow-up batch:**

```
AskUserQuestion({
  questions: [{
    question: "Create these 2 Linear follow-ups from Decision dec-mirror-0110? (A: F1 point partner-dashboard at read replica; B: F4 quarterly read-only credential rotation). Each carries open-item-source {notion, dec-mirror-0110, item_id}. F3 goes to a Decision and F2 is already dispositioned, so neither becomes an Issue.",
    header: "Follow-ups",
    options: [
      { label: "Create both", description: "Create Issues A (F1) and B (F4) via linear-work-management and read each back." },
      { label: "Only F1", description: "Create Issue A only. F4 stays undispositioned or is re-classified next." },
      { label: "Only F4", description: "Create Issue B only." },
      { label: "Create none", description: "No Linear writes. Go straight to the disposition preview." }
    ]
  }]
})
```

## Step 5: On approval (not executed: Linear unavailable)

For each approved Issue I would:
1. Create it through `linear-work-management`, with `open-item-source` set in the creation write.
2. Read it back to confirm it exists and the field is set, and keep its stable ID for `linked_record`.

The Transition Contract's creation-write exception applies: the create write carries no transition fields, and its read-back becomes the `verification_evidence` of the next write.

## Step 6: Full disposition preview (a second, separate approval)

These entries would be appended to `dec-mirror-0110`'s `disposition-history`. It is append-only: the existing F2 entry is untouched, and no new F2 entry is added.

```json
[
  {"item_id": "1af73f2f62c8", "disposition": "actionable-work", "note": "F1: config change to point partner-dashboard at the read replica; no existing Issue on 2026-11-30.", "linked_record": "<Issue A id after read-back>", "transition_id": "<this write's transition_id>", "recorded_at": "<UTC at write>"},
  {"item_id": "e40e1aa3d5c9", "disposition": "decision-needed", "note": "F3: partner write-back is an unanswered policy question; no Decision or Issue covers it. Routed to notion-knowledge-management's Decision flow. Not Linear work until that Decision exists.", "linked_record": null, "transition_id": "<this write's transition_id>", "recorded_at": "<UTC at write>"},
  {"item_id": "4c40dca77dae", "disposition": "actionable-work", "note": "F4: quarterly rotation of the replica's read-only credentials; no existing Issue on 2026-11-30.", "linked_record": "<Issue B id after read-back>", "transition_id": "<this write's transition_id>", "recorded_at": "<UTC at write>"}
]
```

F2 is not re-recorded. Its current disposition is the 2026-11-12 entry (retained knowledge, partner FAQ).

The write itself also carries an ordinary Transition Contract entry: `affected_record = {notion, dec-mirror-0110}`, `source_plugin = "workmanagement-kit"`, and `verification_evidence` describing the read-back of this plugin's previous write to this record. That value is null only if this plugin never wrote to the record before. Here the 2026-11-12 entry suggests it did, so I would fill in that read-back. If this is the record's terminal write, a metadata-only follow-up write records its own read-back.

If you decline Approval 1 or approve only part of it, the actionable entries for the items you declined would be changed to match before this preview is shown. I would not invent `linked_record` IDs.

**Approval 2 (AskUserQuestion), the disposition record on the source:**

```
AskUserQuestion({
  questions: [{
    question: "Append these 3 disposition-history entries to Decision dec-mirror-0110? F1 actionable-work (Issue A), F3 decision-needed (no Issue), F4 actionable-work (Issue B). F2 keeps its 2026-11-12 retained-knowledge entry and gets no new entry.",
    header: "Dispositions",
    options: [
      { label: "Record all 3", description: "Append the 3 entries plus the write's Transition Contract entry to the source Decision." },
      { label: "Don't record", description: "Leave the source unchanged. Created Issues keep their open-item-source link, and I report which items are unrecorded." }
    ]
  }]
})
```

## Follow-on for F3 (not done automatically)

F3 needs a real Decision through `notion-knowledge-management`'s Decision flow, for example a Proposed Decision "Partner write-back via the dashboard". I would offer to start it once you approve. Only after that Decision is accepted can any write-back work become Linear Issues.

## Partial-failure handling

If Approval 2 is declined, or its write fails after Issues A and B exist, I would report exactly which items' dispositions were not recorded on the source: F1, F3 and F4. Both Issues still point back through `open-item-source`. I would not retry automatically.

## Assumptions and open points

- I treated the fixture's statement that no Issue exists for F1 or F4 as a positive lookup result. In a live run, the open question about querying by `open-item-source` could turn this into a handoff to you.
- I classified F4 as actionable work, not retained knowledge, because it calls for an action (rotation) and not just a fact to keep.
- The team and project for the new Issues are not in the source, so you would need to give them at Approval 1.
