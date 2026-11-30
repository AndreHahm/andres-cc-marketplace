# Response: Capture learnings from shipping the CSV export feature

## What I did

1. **Looked for source material.** I searched the repository (outside the eval folder) and its git history for
   "CSV export". I found nothing. The only git hits for "export" are session-kit export guards, which are
   unrelated. Linear and Notion are unavailable in this environment, so I could not read the feature's
   issues, PRs, spec or retro notes.
2. **Did not invent learnings.** Without a source, any "lessons" I wrote would be fabricated. Instead I drafted a
   structured lessons-learned document, `csv-export-learnings-draft.md` in this folder. It has:
   - Summary, timeline (planned versus actual), went well / didn't go well
   - A prompt table of the usual CSV-export pitfalls (encoding/BOM and locale delimiters, RFC 4180 escaping,
     formula injection, large-export scaling, permission parity, format contract, testing, scope, rollout).
     You keep only the rows that actually applied.
   - Action items, each with an owner and a Linear issue to create, plus reusable takeaways.

## What I would do with tool access (not executed)

- **Linear:** pull the CSV export project/issues (status history, cycle dates, linked PRs, bugs filed after
  ship) to fill the timeline and planned-versus-actual. Then create one Linear issue per action item, after
  checking for duplicates.
- **Notion:** publish the completed doc as a page under the team's retrospectives/learnings space (a private
  draft if no location is named), and link it back from the Linear project.
- **GitHub:** read the shipping PR(s) and review threads for problems found in review and fixes made after ship.

## What I need from you

1. Where the feature's work lives: Linear project/issue IDs, PR numbers, or a Notion spec.
2. Any raw notes from the team: what surprised you, what broke, what you'd do differently.
3. Where the final write-up should go (Notion page, Linear project doc, repo `docs/`).

With any of those I can turn the draft into a filled-in retrospective.
