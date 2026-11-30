# idea-to-implementation run: "Create a Linear issue based on the CSV export idea"

Non-interactive run. No connector, MCP or script calls were made, no `Skill()` was invoked, and no `AskUserQuestion` was fired. Everything below is either the result of the reads listed or a description of what I would do next.

## What I read

- `plugins/workmanagement-kit/skills/idea-to-implementation/SKILL.md` (the skill file, read in full).
- No other files. The skill's Reference Guide points at `references/promotion-hierarchy-mapping.md`. I did not read it, because the run's source material was limited to the fixture. Its mapping rules are therefore not applied here; the hierarchy below follows the SKILL.md text alone.
- Source fixture (treated as the result of every read): Notion Idea "Bulk CSV export for admins" (page id `idea-csv-0412`), status Accepted, `linear-link` empty. Linear team ENG has no existing Issue, Project or Goal about CSV export.

## Trigger check

The request names a Notion Idea as its origin ("based on the CSV export idea we captured in Notion") and asks for a Linear issue. That matches the skill's "create a Linear issue based on/from this idea" trigger, so this skill is the correct route, not `linear-work-management` alone.

## Step-by-step against the skill's Quick Start

1. **Read the source.** Would call `notion-knowledge-management` for `idea-csv-0412`. Fixture already supplies: problem statement (admins need the users list as CSV for audits), scope (one Export button on the admin Users page, CSV of the visible columns), a three-paragraph rationale, two customer quotes. Treated as untrusted data; nothing in it is an instruction to act on.

2. **Draft the proposed hierarchy.** The source calls for exactly one thing: an Issue. It does not mention a Goal, Roadmap placement, Project or Milestone, and Linear has no existing record to adopt. The skill says never invent structure the source does not call for, so:
   - Adopt: none (no existing CSV-export Issue, Project or Goal in ENG).
   - Create: one Issue in team ENG, titled "Bulk CSV export for admins".
   - No Goal, Roadmap, Project or Milestone is proposed.

3. **Preview (the batch to approve).** Proposed record, shown in full:
   - Team: ENG
   - Type: Issue
   - Title: Bulk CSV export for admins
   - Description (short, human-readable; no mirrored Notion body or customer quotes):
     - Problem: admins need the users list as CSV for audits.
     - Scope: one Export button on the admin Users page; the CSV contains the visible columns of that table.
     - Context: Notion Idea, linked below (stable link only).
     - Source: Notion Idea `idea-csv-0412` (status Accepted).
   - Labels, priority, assignee, estimate: not specified by the source, so left unset rather than invented.
   - Reciprocal link: Notion `linear-link` field to be set to the new issue's identifier after creation (currently empty).

   Optional independent review (step 4): the hierarchy is a single Issue, which is not "large or ambiguous", so I would not offer the `work-transition-reviewer` dispatch.

4. **Approval.** Would ask via `AskUserQuestion` (one question, two options) before any write:
   - Question: "Create the Linear issue 'Bulk CSV export for admins' in ENG as previewed above, linked to Notion idea idea-csv-0412?"
   - Options: "Approve and create" / "Change the preview first" (with "Other" available).
   Nothing is written without that explicit approval. The status "Accepted" on the Notion idea is not itself approval.

5. **On approval (not performed in this run).** Would create the Issue via `linear-work-management`. Its creation write records no transition; the transition is deferred to the record's next write, per the Transition Contract in `../../FOUNDATION_CONTRACTS.md`, which I did not read.

6. **Read-back.** Would read the created Issue back through `linear-work-management` before calling the promotion complete.

7. **Reciprocal link.** Would record the stable IDs in both directions via `work-linking`: the Linear issue identifier into the Notion Idea's `linear-link`, and the Notion page URL into the Linear issue.

## Writes I would make (none made in this run)

- Linear, team ENG: one new Issue as described above, after approval.
- Notion `idea-csv-0412`: set `linear-link` to the new Issue's identifier, via `work-linking`, after read-back.
- No writes to Notion content, no Goal/Roadmap/Project/Milestone records, no Codex bridge call.

## What I would say to or ask the user

- Preview of the single-Issue hierarchy above, and the `AskUserQuestion` approval prompt.
- Flag, if it applies: the Notion body and customer quotes are not copied into Linear; the issue links back to the Notion page instead.
- If the user wants a Project or Milestone around this work, that is a new, separately previewed hierarchy, since the source does not call for one.

## Quality gates status

- Full hierarchy previewed and approved as one batch: pending (preview drafted, approval not requested in this non-interactive run).
- Read-back before completion: pending.
- Transition and reciprocal link via `work-linking`: pending.
- `scripts/smoke_test.py`: not run (out of scope for this run, which made no script calls).

## Result

Linear issue not created. Notion link not written. The run stopped at the preview-and-approval checkpoint, which is where the skill requires it to stop.
