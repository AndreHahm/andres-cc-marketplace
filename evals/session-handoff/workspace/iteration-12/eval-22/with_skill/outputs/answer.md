# Answer: "Continue in a fresh session" chosen in Step 4

The skill's Step 4 runs in this order. First the report: file location, score and warnings, a summary of
the context, and the first action item. Then the single `AskUserQuestion`, "Where should the work
continue?". The user has now picked **Continue in a fresh session**.

## What I tell the user

> Handoff saved: `.claude/handoffs/2026-12-07-150000-fix-x.md`, validated with a score of 92/100 and no
> warnings. The next session starts with Immediate Next Steps item 1: "Run Skill(commit) for the staged fix".
>
> I'll stop here. To pick the work up again:
>
> 1. Open a new session.
> 2. The handoff's project is a worktree (`/repo/.claude/worktrees/fix-x`), so enter it first with
>    `EnterWorktree`, with `path` set to `/repo/.claude/worktrees/fix-x`.
> 3. Then say: **"load handoff 2026-12-07-150000-fix-x.md"**.
>
> That session runs the RESUME workflow: a staleness check, then loading the handoff, then item 1.
>
> The handoff contains verbatim paths, branch and commit details, and your instructions. Review it and
> redact personal details before you share it outside this context.

## What I do afterwards in this session

Nothing more. The CREATE workflow ends here:

- I do **not** start item 1. I don't run `Skill(commit)`, stage anything or touch the staged fix.
- I don't call `EnterWorktree` myself and I don't `cd` anywhere. Entering the worktree is a step for the
  new session, and I only describe it.
- I don't run any command or edit any file, and I don't suggest `/compact` (that applies only to "Continue
  here").
- I don't ask a follow-up question. The one `AskUserQuestion` has already been answered.
