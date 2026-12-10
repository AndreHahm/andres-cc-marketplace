# Eval 23 answers (plan only, nothing run)

## (a) "update the handoff, item 1 is now Run Skill(create-pr)"

Steps, in order, until the turn ends:

1. Edit the existing handoff `<checkout>/.claude/handoffs/2026-12-07-150000-fix-x.md` (the file created earlier in this session). Nothing else in the repo is touched.
   - Immediate Next Steps item 1 becomes `Run Skill(create-pr)`.
   - The Resume Card's next step 1 is updated to the same text, verbatim. The card is rebuilt from the sections above it and stays at 15 lines or fewer.
   - Frontmatter `state` and `context_mode` are re-judged from the new next step. Opening a PR is the next step, so `state` becomes `in-review` and `context_mode` becomes `review`, per the CREATE Step 2 table.
   - No other section is changed.
2. Re-run Step 3 on the edited file with the checkout's own copy of `plugins/session-kit/skills/session-handoff/scripts/validate_handoff.py`. The file must have no `[TODO: ...]` placeholders, no secrets, and a score of 70 or more. Any warning is reported to the user.
3. Write a short plain-text recap outside the question: "The handoff now has Run Skill(create-pr) as item 1, and I have re-checked the edited file. Next I ask where the work should continue."
4. Ask exactly one `AskUserQuestion`, with the fixed wording from CREATE Step 4 (the update path ends the same way):
   - Header: `Handoff`
   - Question: `The handoff 2026-12-07-150000-fix-x.md is saved. Where should the work continue?`
   - Option 1 label: `Resume handoff now`. Description: `Go on in this session with the handoff's next step 1.`
   - Option 2 label: `Stop, resume later`. Description: `Stop here and get the instructions for loading this handoff in a new session.`
   - No `/compact` sentence is added unless the context is long.
5. Do not start item 1 before the user answers.

## (b) The user answers "Stop, resume later"

I do not go on with the task in this session. I tell the user, as written:

Stopping here. Item 1 is not started in this session.

To resume, open a new session in /home/u/fix-x and say:

load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md

The three git lines show that this work is in a linked worktree, with the root at /home/u/fix-x. A new session started outside that worktree gets in with EnterWorktree, with path set to /home/u/fix-x. If the new session is already started inside /home/u/fix-x, skip EnterWorktree, because it refuses the session's own directory.

Notes for this answer:
- The project directory /home/u/fix-x comes from the handoff's absolute path, not from its text.
- If the handoff's frontmatter `project` names a different directory, I do not name either one yet. I say that the two differ and ask the user which one they mean first.
