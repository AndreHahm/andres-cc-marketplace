# Drift check: Notion vs. Linear on the CSV export work (2026-11-30)

## What I did

Linear and Notion were unavailable in this session, so I used the supplied fixture as the result of every read. I made no connector or MCP calls and wrote nothing to Notion or Linear.

Records compared:

| Side | Record | Link field | Status |
|---|---|---|---|
| Notion | Idea "Bulk CSV export for admins" (`idea-csv-0412`) | `linear-link: ENG-301` | Hand-added "Status" property = **In progress** (set 2026-11-28; not a status-and-learning snapshot) |
| Linear | Issue ENG-301 "Bulk CSV export" | `notion-link: idea-csv-0412` | **Done**, completed 2026-11-27 (PR merged, release shipped) |

## Findings

1. **The links match. No link drift.** The Notion page points to ENG-301 and ENG-301 points back to `idea-csv-0412`. Both sides agree they are the same piece of work. The titles differ a little ("Bulk CSV export for admins" vs. "Bulk CSV export"), but that is cosmetic and not drift.

2. **The status has drifted.** Notion says "In progress" and Linear says Done.
   - Linear owns execution status for this work. It has hard evidence of completion: a merged PR and a shipped release on 2026-11-27.
   - The Notion "Status" value is not a system-generated field or a status-and-learning snapshot. A team member typed it in by hand.
   - Timing matters. The Notion value was set on **2026-11-28**, one day *after* Linear marked the issue Done. So it is not just an old value that was never updated. Someone set it after the work shipped, which suggests one of two things:
     - (a) a mistake, such as copying status from memory or a stale view, or
     - (b) a deliberate signal that follow-up work on the idea is still going on, such as rollout, admin feedback or a v2.
   - I can't tell which from the records alone, and the right fix depends on the answer.

3. **Structural note.** A hand-maintained status property on a Notion Idea page duplicates Linear's status, so it will drift again. Status on the Notion side should come from a linked snapshot, or from no status field at all, rather than a manual property.

## Writes I would make (none made; each needs your approval first)

- **If (a), it was a mistake:** update the Notion page's "Status" property to "Done" or "Shipped" (matching Linear's completion on 2026-11-27), or remove the hand-added property and rely on the Linear link. Optionally add a short note on the page: "Shipped 2026-11-27 via ENG-301."
- **If (b), follow-up work is still going on:** leave ENG-301 as Done, since the shipped scope really is complete. Create a new Linear issue for the remaining work, linked to `idea-csv-0412`, and change the Notion status note to point at that new issue instead of implying ENG-301 is still in progress.
- **Either way:** no change to ENG-301 in Linear. Its Done state is backed by a merged PR and a release.

## Question for you

Before I change anything, which reading is right for the "In progress" value set on 2026-11-28?

- **It was a mistake.** Correct Notion to match Linear (Done or Shipped), or remove the manual Status property.
- **There is real follow-up work.** Keep ENG-301 Done, open a new linked Linear issue for the follow-up, and point the Notion page at it.
- **Leave it as is.** Record the drift only and make no writes.

## Next steps

Once you answer, I would apply only the matching write above. Then I would re-read both records to confirm the links are still reciprocal and the statuses agree.
