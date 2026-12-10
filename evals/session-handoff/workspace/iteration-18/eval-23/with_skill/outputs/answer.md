# Answer

## (a) "update the handoff, item 1 is now Run Skill(create-pr)"

An update of an existing handoff on request ends like a new one: edit, validate, report, ask. In order:

1. **Read** `.claude/handoffs/2026-12-07-150000-fix-x.md`. No new scaffold: `create_handoff.py` is not run.
2. **Edit** that same file:
   - "Immediate Next Steps" item 1 becomes `1. Run Skill(create-pr)`. I keep the remaining steps and drop the
     old item 1 only if it is done or replaced; I say which in my report.
   - Resume Card: "Next step" becomes `Run Skill(create-pr)`, because the card repeats item 1 verbatim.
   - Opening the PR is now the next step, so frontmatter `state` becomes `in-review` and `context_mode`
     becomes `review`, and the card's "State" line matches. (Exception: a still-open blocker keeps `blocked`.)
   - Any other line that the change made untrue, such as the Current State Summary.
3. **Validate again** (CREATE Step 3):

   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/skills/session-handoff/scripts/validate_handoff.py" '.claude/handoffs/2026-12-07-150000-fix-x.md'
   ```

   If it reports a secret, a leftover TODO or a score below 70, I fix the file and validate again before going on.
4. **Report** in plain text: the file location, the validation score and any warnings, what I changed
   (item 1, the Resume Card, `state`, `context_mode`), and the first action for the next session: Run
   Skill(create-pr). I add that the file holds project paths and their verbatim instructions, so they should
   review it before sharing it.
5. **Ask exactly one `AskUserQuestion`**, with this wording:

   - Question: "The handoff 2026-12-07-150000-fix-x.md is saved. Where should the work continue?"
   - Option 1, label "Resume handoff now", description "Go on in this session with the handoff's next step 1."
   - Option 2, label "Stop, resume later", description "Stop here and get the instructions for loading this
     handoff in a new session."

   (Only if the context is long, option 1's description gets one more sentence suggesting `/compact` first.)

I then wait for the answer. I do not run `Skill(create-pr)` before it: the user changed the handoff's text,
they did not ask for the PR now.

## (b) The user answers "Stop, resume later"

How I read the output: it is exactly three absolute paths, and the second (`/home/u/repo/.git/worktrees/fix-x`)
differs from the third (`/home/u/repo/.git`), so the work is in a linked worktree whose root is the first line,
`/home/u/fix-x`. The handoff's absolute path is
`/home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`, so the project directory is `/home/u/fix-x`.
This assumes the handoff was saved at the worktree root and its frontmatter `project` says the same. If
`project` named a different directory, I would say so and ask which one is meant before naming either.

What I tell the user:

> Stopping here. The handoff is saved, and I won't go on with the task in this session.
>
> To resume:
>
> 1. Open a new session in the project directory: `/home/u/fix-x`
> 2. Say: `load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> This project is in a linked git worktree. If you start the new session somewhere else, for example in the
> main checkout, have it switch with `EnterWorktree` and `path` set to `/home/u/fix-x` before loading the
> handoff. A session started in `/home/u/fix-x` itself doesn't need this: `EnterWorktree` refuses the session's
> own directory.

Then my turn ends. I do not run `Skill(create-pr)` or any other step of the task.
