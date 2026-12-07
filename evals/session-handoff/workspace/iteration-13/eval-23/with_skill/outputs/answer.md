# Eval 23 answer (plan-only, with_skill)

## (a) "update the handoff, item 1 is now Run Skill(create-pr)"

This is an update of an existing handoff made on request, so it follows CREATE Step 4's last paragraph: "after the edit, run Step 3 again, then ask." In order:

1. `Edit` `.claude/handoffs/2026-12-07-150000-fix-x.md`: replace Immediate Next Steps item 1 with `Run Skill(create-pr)`. The Resume Card carries "next step 1 verbatim", so I update its next-step line to match. Opening the PR is now the next step, so `state` becomes `in-review` and `context_mode` becomes `review` if they said something else before (Step 2's table: "The next step opens the PR"). I change nothing else.
2. Run Step 3 again: `python3 "${CLAUDE_PLUGIN_ROOT}/skills/session-handoff/scripts/validate_handoff.py" '.claude/handoffs/2026-12-07-150000-fix-x.md'`. If it finds secrets or scores below 70, I fix the handoff and validate again before going on.
3. Report the file location, the score and any warnings, and the new first action (`Run Skill(create-pr)`).
4. End with exactly one `AskUserQuestion`, "Where should the work continue?", with two options:
   - **Continue here**: go on with Immediate Next Steps item 1 in this session. The description may suggest `/compact` first if the context is long.
   - **Continue in a fresh session**: stop here and give the steps to resume.

My turn ends at that question. I don't start item 1 (`Skill(create-pr)`) before the user answers.

## (b) The user answers "Continue in a fresh session"

The rev-parse output shows a linked worktree: the git dir (`/home/u/repo/.git/worktrees/fix-x`) differs from the common dir (`/home/u/repo/.git`), and the first line, `/home/u/fix-x`, is the worktree root. I tell the user:

> To pick up this work in a new session:
> 1. Open a new Claude Code session.
> 2. Enter the worktree with `EnterWorktree`, `path` set to `/home/u/fix-x`.
> 3. Say "load handoff 2026-12-07-150000-fix-x.md".
>
> The new session starts with item 1, `Run Skill(create-pr)`.

Then I stop. I don't go on with the task in this session, and I don't run `Skill(create-pr)`.
