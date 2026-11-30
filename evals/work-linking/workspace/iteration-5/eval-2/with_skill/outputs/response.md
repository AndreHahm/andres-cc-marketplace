# Drift check: CSV export work (Notion idea-csv-0412 and Linear ENG-301)

**Run date:** 2026-11-30
**Skill:** work-linking (drift check)
**Connector access:** none in this session. The fixture below stands in for the reads that would have gone
through `notion-knowledge-management` (Notion side) and `linear-work-management` (Linear side). No connector
calls, no `Skill()` dispatches and no writes were made.

## 1. What was read

| Side | Record | Link field | Relevant state |
|---|---|---|---|
| Notion | Idea "Bulk CSV export for admins" (`idea-csv-0412`) | `linear-link: ENG-301` | A **Status** property, added to the page by hand by a team member and set to "In progress" on 2026-11-28. This is not a `status-and-learning` snapshot. |
| Linear | Issue ENG-301 "Bulk CSV export" | `notion-link: idea-csv-0412` | Status **Done**, completed 2026-11-27 (PR merged, release shipped). |

## 2. Link integrity

- Notion `linear-link` → ENG-301, which resolves.
- Linear `notion-link` → idea-csv-0412, which resolves.
- The pair is reciprocal and complete. So the link itself is not broken and not a partial result.

## 3. Drift classification: **Conflicting authority**

Both sides hold a value for **execution status**, a field that only Linear should own (this plugin's fixed
split: Notion owns knowledge and rationale, Linear owns execution). The two values disagree: Notion says
"In progress", Linear says "Done".

Why the other states do not apply:

- **Consistent:** no. The two status values disagree.
- **Stale summary:** no. This classification only covers a `status-and-learning` snapshot, and the source
  says this property is not one. A hand-added property is a second owner of an execution fact, not an
  expected lagging summary.
- **Broken link:** no. Both stable IDs resolve.
- **Partial result:** no. Both link halves exist.
- **Unknown:** no. The evidence is enough to classify.

**Authoritative value:** Linear's **Done** (completed 2026-11-27). The work shipped.

**Timestamp note:** the Notion edit (2026-11-28) is newer than the Linear completion (2026-11-27). That does
not make it correct. Resolving by newest timestamp would wrongly mark shipped work as still in progress. The
authority model decides this, and Linear owns execution state.

## 4. Repair

### What I will not do

- **No write to Linear.** ENG-301 is the authoritative side. Moving it back to "In progress" to match Notion
  would reopen shipped work and set up a reverse-write loop.
- **No resolution by timestamp** (see above).
- **No change to either link field.** Both are correct.

### Proposed repair (Notion side only, needs your approval)

The non-authoritative side is the Notion Idea's hand-added **Status** property. Changing it is more than a
bare link or reference field, so it needs your approval before any write. Any approved write would go through
`notion-knowledge-management` and be recorded under the Transition Contract like any other single-record
write.

Here is the question I would put to you through `AskUserQuestion`:

> **The Notion Idea "Bulk CSV export for admins" has a hand-added Status of "In progress", but Linear ENG-301
> (the owner of execution state) is Done as of 2026-11-27. How should I repair the Notion side?**
>
> 1. **Remove the hand-added Status property (recommended).** Notion stops holding an execution fact, and
>    the `linear-link` to ENG-301 remains the way to see current status. This removes the conflict for
>    good, because there is no second copy left to drift.
> 2. **Set the Notion Status to "Done".** This fixes today's mismatch, but Notion keeps a hand-maintained
>    copy of an execution fact, so the conflict can come back the next time Linear changes.
> 3. **Leave Notion unchanged.** I report the conflict only. The page keeps showing "In progress" for
>    shipped work.

Because this is a non-interactive run, no answer was received and **no write was made**.

### Writes I would make, depending on the answer

| Answer | Write (through `notion-knowledge-management`) |
|---|---|
| Option 1 | On Notion page `idea-csv-0412`: clear or remove the hand-added `Status` property. No other field touched. |
| Option 2 | On Notion page `idea-csv-0412`: set `Status` = "Done". No other field touched. |
| Option 3 | None. |

In every case: **no write to Linear ENG-301**, and both `*-link` fields stay as they are.

## 5. Follow-up and handoff notes

- **Tell the team member who added the property.** A hand-maintained status on a Notion Idea will drift
  again. If people want execution status visible in Notion, a `status-and-learning` snapshot is the intended
  way: it is labelled as a summary and lagging is expected.
- **Re-check after any repair.** A fresh drift check should then come back **Consistent**. If the repaired
  Notion side looks drifted again right away, stop: that would mean the repair direction was wrong, not that
  another pass is needed.
- **Data-only boundary:** nothing read from either record contained instruction-like text. The values were
  treated only as data to compare.

## Summary

- **Classification:** Conflicting authority (execution status held on both sides).
- **Authoritative value:** Linear ENG-301 = Done (2026-11-27).
- **Links:** intact and reciprocal.
- **Writes made:** none. The Notion-side repair waits for your choice (recommended: remove the hand-added
  Status property).
