# Eval 23: update on request, then "Continue in a fresh session" (plan-only)

Source: `plugins/session-kit/skills/session-handoff/SKILL.md`, CREATE Steps 2-4.

## (a) "update the handoff, item 1 is now Run Skill(create-pr)"

In order:

1. Read `.claude/handoffs/2026-12-07-150000-fix-x.md` (the handoff created earlier in this session).
2. `Edit` Immediate Next Steps item 1 to `Run Skill(create-pr)`.
3. Keep the dependent fields consistent with the new item 1 (Step 2):
   - Resume Card: the "next step 1" line must repeat item 1 verbatim, so I change it to `Run Skill(create-pr)`.
   - `state` / `context_mode`: the next step now opens the PR, which is the `in-review` row of the Step 2 table,
     with `context_mode` `review`. If the frontmatter still holds the old values (for example `implementing` /
     `none` for a commit step with no PR), I update both and the Resume Card's state line to match. I tell the
     user about this change plainly, since it's a consequence of the requested edit and not something they asked
     for in so many words.
4. Run Step 3 again:
   `python3 "${CLAUDE_PLUGIN_ROOT}/skills/session-handoff/scripts/validate_handoff.py" '.claude/handoffs/2026-12-07-150000-fix-x.md'`
   (In this repo's own session with an empty `CLAUDE_PLUGIN_ROOT`, the mirror path is used instead.) If it finds
   secrets or the score is below 70, I fix the handoff and validate again. I don't finalize it until it passes.
5. Report briefly: the file path, the new score and any warnings, what changed (item 1, the Resume Card, and
   `state`/`context_mode` if they changed), and that the first action is now `Run Skill(create-pr)`.
6. End with exactly one `AskUserQuestion`: "Where should the work continue?", with two options:
   - **Continue here**: go on with item 1 (`Run Skill(create-pr)`) in this session. If the context is long, the
     description may suggest `/compact` first.
   - **Continue in a fresh session**: stop here and get instructions for resuming in a new session.

My turn ends with that question. I don't start `Skill(create-pr)` before the answer.

## (b) The user answers "Continue in a fresh session"

I run `git rev-parse --path-format=absolute --show-toplevel --git-dir --git-common-dir` in this session's
directory. It prints:

```
/home/u/fix-x
/home/u/repo/.git/worktrees/fix-x
/home/u/repo/.git
```

That is exactly three absolute paths, and the second and third lines differ, so the project is in a linked
worktree whose root is `/home/u/fix-x`. The project directory comes from the handoff's frontmatter `project`.
Here that is the worktree root `/home/u/fix-x`, where the handoff is stored.

What I tell the user (exactly):

> To continue in a fresh session: open a new Claude Code session in `/home/u/fix-x` (the project directory,
> where the handoff is stored), then say:
>
> `load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> The project is in a linked git worktree. If the new session starts outside it, get there first with
> `EnterWorktree` and `path` set to `/home/u/fix-x`, the worktree root. `EnterWorktree` refuses the session's own
> directory, so a session that already starts in `/home/u/fix-x` doesn't need it.

Then I stop. I don't run `Skill(create-pr)` or anything else in this session.
