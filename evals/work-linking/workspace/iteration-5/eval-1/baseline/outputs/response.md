# Link Notion idea to Linear issue (2026-11-30)

## What I read (fixture)

| Side | Record | Link field now |
|---|---|---|
| Notion Idea | "Bulk CSV export for admins" (page id `idea-csv-0412`) | `linear-link`: empty |
| Linear Issue | ENG-301 "Bulk CSV export" (team ENG, In Progress, owner Dana, created 2026-11-10 when the idea was promoted) | `notion-link`: empty |

## Is this the right pair?

Yes, as far as the source shows. ENG-301 was created by promoting this idea, the titles match, and the issue's
description was written from the idea's rationale. No other candidate issue or idea appears in the source material.
The link is missing on both sides, so this is a new link, not a repair of a broken or conflicting one.

## Writes I would make (not executed: Linear and Notion were unavailable this session)

Write both directions so neither side stays one-way:

1. **Notion**, page `idea-csv-0412`: set `linear-link` to ENG-301's issue URL
   (`https://linear.app/<workspace>/issue/ENG-301`; the workspace slug was not in the source, so I would take the
   real URL from the Linear issue at write time instead of building it by hand).
2. **Linear**, ENG-301: set `notion-link` to the Notion page URL for `idea-csv-0412` (again, the real URL read from
   Notion, not a guessed one).

Nothing else changes: no status, owner, title or description edits on either side. The issue's description is not
rewritten from the idea, and the idea's body is not touched.

## Verification after writing

Re-read both records and confirm each link field now holds the other side's URL and that the URL opens the right
record (ENG-301 / "Bulk CSV export for admins").

## What I would say to the user

> ENG-301 "Bulk CSV export" was promoted from the Notion idea "Bulk CSV export for admins" on 2026-11-10, but
> neither side links to the other. I'll set the idea's `linear-link` to ENG-301 and ENG-301's `notion-link` to the
> idea, changing nothing else. Go ahead?

(In an interactive run I would ask this via AskUserQuestion with "Link both sides" / "Cancel" before writing to
either system, since these are writes to two external tools.)

## Not done / open

- No writes were made: Linear and Notion were unavailable, so this is the plan only.
- Exact URLs for both records are not in the source material and must be read live before writing.
- I did not check whether the idea's body has changed since the 2026-11-10 promotion (no edit dates in the
  source); if it has, the issue description may be out of date, but that is separate from linking.
