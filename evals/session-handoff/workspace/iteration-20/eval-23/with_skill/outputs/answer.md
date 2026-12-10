# Answer (plan only; nothing was run)

## (a) "update the handoff, item 1 is now Run Skill(create-pr)"

This is an update of an existing handoff on request, so it ends the same way as creating one: edit, validate
again, report, ask one fixed question.

1. **Read** `.claude/handoffs/2026-12-07-150000-fix-x.md`. I don't run `create_handoff.py`: no new file is made.
2. **Edit** that file:
   - "Immediate Next Steps" item 1 becomes `Run Skill(create-pr)`. The steps after it stay, renumbered or
     trimmed only where the new item 1 makes them wrong.
   - The Resume Card's `Next step:` line becomes the same text, verbatim.
   - The next step now opens the PR, so the frontmatter becomes `state: in-review` and `context_mode: review`,
     and the card's `State:` line matches. An override of the mode already explained in Important Context stays.
   - The Current State Summary changes only if it now contradicts the new next step.
3. **Validate again** (Step 3):

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/session-handoff/scripts/validate_handoff.py" '.claude/handoffs/2026-12-07-150000-fix-x.md'
   ```

   If it finds a secret, a leftover `[TODO: ...]`, a Resume Card problem or a score below 70, I fix that and
   validate again before going on.
4. **Report** in plain text: the file's location, the validation score and any warnings, what I changed
   (item 1, card, `state`, `context_mode`), and the first action for the next session: `Run Skill(create-pr)`.
   I add that the file holds project paths, git details and your instructions verbatim, so review and redact it
   before sharing it.
5. **Ask exactly one `AskUserQuestion`**, with this text:

   - Header: `Handoff`
   - Question: `The handoff 2026-12-07-150000-fix-x.md is saved. Where should the work continue?`
   - Option 1: `Resume handoff now`
     - Description: `Go on in this session with the handoff's next step 1.`
   - Option 2: `Stop, resume later`
     - Description: `Stop here and get the instructions for loading this handoff in a new session.`

   Only if the context is long, option 1's description gets one more sentence suggesting `/compact` first.

My turn stops at that question. I don't run `Skill(create-pr)` before the answer.

## (b) The user answers "Stop, resume later"

The `git rev-parse` output is exactly three absolute paths, and the second
(`/home/u/repo/.git/worktrees/fix-x`) differs from the third (`/home/u/repo/.git`), so this is a linked worktree
with the root `/home/u/fix-x`. The project directory comes from the handoff's own absolute path, not from its
text. The task doesn't print that path; I take it to be under the worktree root, where this session created it.
I also assume the frontmatter's `project` names the same directory; if it differed, I would say so and ask which
one you mean before naming either.

I tell the user:

> Stopping here; I have not started `Run Skill(create-pr)`. The handoff is saved.
>
> To resume:
>
> 1. Open a new session in the project directory: `/home/u/fix-x`
> 2. Say: `load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> This project is in a linked git worktree. If you start the new session somewhere else, for example in the main
> checkout, have it switch first with `EnterWorktree`, `path` set to `/home/u/fix-x`. If the session already
> starts in `/home/u/fix-x`, skip that: `EnterWorktree` refuses the session's own directory.

Then I stop. I don't run `create-pr` or go on with the task in this session.
