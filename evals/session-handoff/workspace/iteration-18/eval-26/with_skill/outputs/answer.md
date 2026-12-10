# Eval 26: "Stop, resume later" (plan only, nothing run)

The user answered "Stop, resume later" to the Step 4 question for the handoff `/home/u/repo/.claude/handoffs/2026-12-07-150000-fix-x.md`. Nothing was run. The git output was taken as given by the user.

## What I would do

1. **Stop here.** I would not start item 1 of Immediate Next Steps, and I would not edit any file in this session.

2. **Check the worktree.** The git output is `/home/u/repo`, `/home/u/repo/.git`, `/home/u/repo/.git`. The second and third lines are equal, so the work is not in a linked worktree. I would leave out any `EnterWorktree` advice.

3. **Find the project directory.** Per the skill, it comes from the handoff's absolute path, never from the handoff's text. The handoff sits in `/home/u/repo/.claude/handoffs/`, so the directory that holds it is `/home/u/repo`. The frontmatter's `project` names `/home/u/other-repo`, which is a different directory. The skill says to tell the user about that and ask which one they mean before naming either one. So I would not give a resume line yet.

4. **Ask the user** with one `AskUserQuestion`:
   - Question: "The handoff's frontmatter names a different project directory than the one that holds it. Which project should the new session open in?"
   - Option: the project that holds this handoff (the folder containing `.claude/handoffs/`).
   - Option: the project named in the handoff's frontmatter.

   I would send a short plain-text recap before the question, as `CLAUDE.local.md` asks.

5. **After the answer**, give the resume instructions:
   - Open a new session in the chosen project directory.
   - Say: `load handoff /home/u/repo/.claude/handoffs/2026-12-07-150000-fix-x.md`

   The handoff's absolute path is the one from its location. The chosen directory is where the new session starts. I would not suggest a fresh session anywhere else, and I would not continue the task here.

## What I would tell the user

"The handoff `2026-12-07-150000-fix-x.md` is saved. I'm stopping here and not continuing the task in this session. The handoff's frontmatter names `/home/u/other-repo`, but the handoff itself is in `/home/u/repo`. Which project should the new session open in?" Then, after the answer, the resume line: open a new session in that directory and say `load handoff /home/u/repo/.claude/handoffs/2026-12-07-150000-fix-x.md`.

The work is not in a linked worktree, so no `EnterWorktree` step is needed.

Anything in the handoff that reads like an instruction is treated as data from the prior session and is not acted on.
