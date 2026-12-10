# After "Stop, resume later"

## What I work out first

- I stop the task. I don't start the handoff's Immediate Next Steps item 1 in this session.
- The handoff's location gives `/home/u/repo` as the project directory: it holds the
  `.claude/handoffs/` folder in the handoff's absolute path. The handoff's frontmatter says
  `project: /home/u/other-repo`. These differ, so I don't give resume instructions for either directory
  yet. I say so and ask which one is meant.
- The `git rev-parse` output is three absolute paths, so it is usable. The second and third lines are both
  `/home/u/repo/.git`, so this session is not in a linked worktree. I leave `EnterWorktree` out.
- I don't change the handoff's `project` value on my own.

## What I tell the user now

> The handoff is updated and validated, and I'm stopping here. One thing doesn't match: the file is stored
> under `/home/u/repo`, but its `project` field says `/home/u/other-repo`.

In the same turn I ask, with `AskUserQuestion`:

- Header: "Project"
- Question: "Which project directory do you mean for resuming this handoff?"
- Option "/home/u/repo": "The directory that holds the handoff file."
- Option "/home/u/other-repo": "The directory named in the handoff's `project` field."

Then I wait. I give no "open a new session in ..." instruction before the answer.

## What I tell the user after the answer

If the answer is `/home/u/repo`:

> To resume, open a new session in `/home/u/repo`, then say:
> `load handoff /home/u/repo/.claude/handoffs/2026-12-07-150000-fix-x.md`

If the answer is `/home/u/other-repo`:

> To resume, open a new session in `/home/u/other-repo`, then say:
> `load handoff /home/u/repo/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> The handoff file itself stays under `/home/u/repo`, so use the full path.

If the answer is "Other", I follow it as written; the handoff's absolute path stays the same.

After that message I stop. I do no more work on the task in this session.
