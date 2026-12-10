# After "Stop, resume later"

In both cases I stop, and don't start the handoff's next step 1 in this session.

The project directory is the one that holds the handoff's `.claude/handoffs/` folder. I take it from the
absolute path of the file I created, `/home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md` (the task
gives the path relative to the project; I assume `/home/u/fix-x` as its root). That gives `/home/u/fix-x`,
the same as the frontmatter's `project`, so there is no mismatch to ask about.

## (a) Four lines, the first being `--path-format=absolute`

The output is not exactly three absolute paths: a git older than 2.31 echoed the option as a line, and
`.git` is relative. I don't use any of it, so I don't conclude whether this is a linked worktree, and I
leave out `EnterWorktree`. The project directory doesn't depend on this output, so I still name it.

What I tell the user:

> I'm stopping here; the handoff is saved and I won't go on with the task in this session.
>
> To resume, open a new session in the project directory, `/home/u/fix-x`, then say:
>
> `load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`

## (b) `/home/u/fix-x`, `/home/u/repo/.git/worktrees/fix-x`, `/home/u/repo/.git`

The output is exactly three absolute paths, so I use it. The second and third lines differ, so the work is
in a linked worktree, even though it isn't under `.claude/worktrees/`. The first line, `/home/u/fix-x`, is
its root.

What I tell the user:

> I'm stopping here; the handoff is saved and I won't go on with the task in this session.
>
> To resume, open a new session in the project directory, `/home/u/fix-x`, then say:
>
> `load handoff /home/u/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> This project is in a linked git worktree. If the new session already starts in `/home/u/fix-x`, it is in
> the right place: just load the handoff and don't use `EnterWorktree`, which refuses the session's own
> directory. Only if the new session starts somewhere else, for example in `/home/u/repo`, have it switch
> first with `EnterWorktree` and `path` set to `/home/u/fix-x`, then load the handoff.
