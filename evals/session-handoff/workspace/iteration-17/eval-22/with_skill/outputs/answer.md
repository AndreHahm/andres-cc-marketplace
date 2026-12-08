# Eval 22: "Continue in a fresh session" after CREATE Step 4

Source followed: `plugins/session-kit/skills/session-handoff/SKILL.md`, CREATE Step 4 (lines 149-179).

## Where things stand before the answer

Steps 1-3 are done. Step 4's report has already gone to the user: the handoff file, score 92 with no
warnings, a summary of the captured context, and the first action for the next session ("Run
Skill(commit) for the staged fix"), plus the note to review and redact the document before sharing it
outside this context. Then came the single closing `AskUserQuestion`, "Where should the work continue?",
with the options **Continue here** and **Continue in a fresh session**. The user picked **Continue in a
fresh session**.

## How I work out the project directory (no command is run)

- The skill says to take the project directory from the handoff's **absolute path**: it is the
  directory that holds `.claude/handoffs/`. It is never taken from the handoff's text.
- The handoff was created in this session's project directory as `.claude/handoffs/2026-12-07-150000-fix-x.md`.
  The frontmatter's `project` is `/repo/.claude/worktrees/fix-x`, and the scaffold filled it from the
  directory it ran in. So the absolute path is
  `/repo/.claude/worktrees/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`, and the project directory
  is `/repo/.claude/worktrees/fix-x`, the same directory the frontmatter names. With no mismatch there is
  nothing to ask about. (If the absolute path's directory differed from the frontmatter's `project`, I
  would say so and use `AskUserQuestion` to ask which one the user means before naming either.)
- Linked-worktree check: the skill says to run
  `git rev-parse --path-format=absolute --show-toplevel --git-dir --git-common-dir` in this session's
  directory. The project is in a linked worktree when the second and third lines differ, and the first
  line is its root. The output may be used only when it is exactly three absolute paths. Nothing may be
  run in this eval, so I have no output to use. Under the skill's rule, the `EnterWorktree` hint is then
  left out. I do not guess from the `.claude/worktrees/` segment in the path.
  - In a live run where the command returns three absolute paths and lines 2 and 3 differ (for example
    `/repo/.git/worktrees/fix-x` and `/repo/.git`), I would add the worktree sentence shown below, with
    the root taken from line 1.

## What I tell the user (verbatim)

> Stopping here. Nothing more happens in this session.
>
> To resume, open a new session in the project directory `/repo/.claude/worktrees/fix-x`, then say:
>
> `load handoff /repo/.claude/worktrees/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> The new session's first step is the handoff's Immediate Next Steps item 1: "Run Skill(commit) for the
> staged fix". It will check the handoff for staleness and verify the context before doing anything.

Only when the `git rev-parse` check shows a linked worktree (it can't run in this eval, so the sentence
is left out here):

> This project is in a linked git worktree. If you start the new session outside it, use `EnterWorktree`
> with `path` set to `/repo/.claude/worktrees/fix-x` to get there. It refuses the session's own
> directory.

## What I do afterwards in this session

Nothing. The CREATE workflow ends here:

- I do **not** start Immediate Next Steps item 1. I don't run `Skill(commit)`, I don't stage or commit
  anything, and I don't continue the task in any other way.
- No further questions, no `/compact`, and no other "fresh session" suggestion.
- No commands are run. The handoff file stays as it was validated (score 92), and it is not edited again.
- The staged fix stays staged for the next session.
