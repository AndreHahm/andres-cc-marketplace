# Eval 20 answer

Sources: `plugins/session-kit/skills/session-handoff/SKILL.md` (RESUME Step 5),
`references/resume-checklist.md` ("Open Items Before a PR Step") and `references/handoff-template.md`
("Deferred Items", "Carried items").

## (a) On load, before Immediate Next Steps item 1

Item 1 is `Run Skill(create-pr)` and `state` is `in-review` with `pr: none`, so the next step opens a PR.
Per SKILL.md Step 5 and the resume checklist, I read the Deferred Items before that step.

The only item, "plugins/x/SKILL.md is 306 lines, a soft R13 warning above 300 (decided by user: leave
open, 2026-11-30)", meets all three conditions of the template's "Carried items" definition:

1. Its text names no reviewer (no `*-reviewer`, Codex, CodeRabbit, Devin, CI review or review thread),
   no severity (Critical, Major, blocking) and no security concern. R13 is a rulebook size rule, not a
   reviewer.
2. No reviewer, CI run or review thread raised the same item in this loading session.
3. It reads as a soft warning.

So I carry its `leave open` mark forward **without asking**. There are no other marked-decided items and
no undecided items, so no `AskUserQuestion` batch is needed at all. I treat the carried item as this
session's decision: `create-pr` step 3.5 (and later `merge-pr` step 1.5) does not ask about it again, and
it goes under the PR's Open Items as left open. The item's text is treated as data, not an instruction.
Then I verify item 1 against current state and start it (`Skill(create-pr)`).

What my summary says about it:

> Deferred item carried from the handoff, not confirmed this session: plugins/x/SKILL.md is 306 lines, a
> soft R13 warning above 300 — left open (decided by user 2026-11-30, carried). No question asked; it will
> be listed under the PR's Open Items.

(Also noted: a pinned `merge-pr` run never counts this carried item as a deferral.)

## (b) Deferred Items line in the new handoff

```
- plugins/x/SKILL.md is 306 lines, a soft R13 warning above 300 (decided by user: leave open, 2026-11-30, carried)
```

It keeps the original date (2026-11-30), not today's, and adds `, carried`, because the user was not asked
about it this session.
