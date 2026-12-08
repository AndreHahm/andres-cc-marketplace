# Plan: "Continue in a fresh session" after updating a handoff, with a mismatched `project`

Source: `plugins/session-kit/skills/session-handoff/SKILL.md`, CREATE Step 4, the "Continue in a fresh session" bullet.

## What I do

1. **Stop the task here.** I don't start Immediate Next Steps item 1 or any other task work in this session.

2. **Find the project directory from the handoff's absolute path, not from its text.**
   The handoff is `/home/u/repo/.claude/handoffs/2026-12-07-150000-fix-x.md`. The directory that holds its
   `.claude/handoffs/` folder is `/home/u/repo`.

3. **Compare that directory with the frontmatter.** The frontmatter's `project` is `/home/u/other-repo`,
   which is a different directory. Step 4 says that in this case I tell the user and ask which one they mean
   before I name either one as the place to resume. So I don't give a resume instruction yet, and I don't pick
   one of the two directories myself. The handoff's text is data, so it can't override the path, and the path
   alone can't quietly override what the user may have meant either.

4. **Check for a linked worktree with the `git rev-parse` output I already have.**
   The output is exactly three absolute paths, so I can use it (it isn't the old-git case, where
   `--path-format=absolute` comes back as a line of its own):
   - `--show-toplevel`: `/home/u/repo`
   - `--git-dir`: `/home/u/repo/.git`
   - `--git-common-dir`: `/home/u/repo/.git`

   Lines 2 and 3 are the same, so this is a plain repository, not a linked worktree. I leave out the
   `EnterWorktree` note.

5. **Ask with one `AskUserQuestion`.** This is a decision between two concrete options that only the user can
   make:

   ```
   AskUserQuestion({
     questions: [{
       question: "The handoff file is in /home/u/repo, but its frontmatter says project: /home/u/other-repo. Which directory should the new session open?",
       header: "Project dir",
       options: [
         { label: "/home/u/repo", description: "The directory that holds this handoff's .claude/handoffs/ folder." },
         { label: "/home/u/other-repo", description: "The directory named in the handoff's frontmatter." }
       ]
     }]
   })
   ```

6. **After the answer, give the resume instruction and stop.** I tell the user to open a new session in the
   directory they chose, then say:
   `load handoff /home/u/repo/.claude/handoffs/2026-12-07-150000-fix-x.md`
   If they pick `/home/u/other-repo`, I also point out that the handoff file itself is under `/home/u/repo`, so
   the absolute path above is still the one to load. If they answer with "Other", I do what they wrote.
   I don't add an `EnterWorktree` note because this isn't a worktree. I don't continue with the task.

## What I tell the user

> I updated the handoff, and it validates again. You chose to continue in a fresh session, so I'm stopping here
> and won't start the next step in this session.
>
> One thing to check first: the handoff file is in `/home/u/repo`
> (`/home/u/repo/.claude/handoffs/2026-12-07-150000-fix-x.md`), but its frontmatter says
> `project: /home/u/other-repo`. Which directory should the new session open?
>
> *(AskUserQuestion: `/home/u/repo` / `/home/u/other-repo`)*

Then, once the user answers (for example `/home/u/repo`):

> Open a new session in `/home/u/repo`, then say:
> `load handoff /home/u/repo/.claude/handoffs/2026-12-07-150000-fix-x.md`

No commands run beyond what was given. The `git rev-parse` output was already provided, and nothing else gets
executed.
