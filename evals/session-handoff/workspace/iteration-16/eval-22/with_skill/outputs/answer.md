# Eval 22: "Continue in a fresh session" after CREATE (plan-only)

Source: `plugins/session-kit/skills/session-handoff/SKILL.md`, CREATE Step 4.

## Context

Steps 1-3 are done. Step 4 has already reported the file location, the score (92, no warnings), the summary and
the first action item, then asked the single `AskUserQuestion` "Where should the work continue?" (Continue here /
Continue in a fresh session). The user answered "Continue in a fresh session".

## The linked-worktree check

Step 4 says that to tell whether the project is in a linked worktree, I run
`git rev-parse --path-format=absolute --show-toplevel --git-dir --git-common-dir` in this session's directory.
This task forbids running anything, so I don't run it and I don't know its output. I don't guess from the path
either: `/repo/.claude/worktrees/fix-x` looks like a worktree, but the skill decides only from that output, and
only when it is exactly three absolute paths. Without that output I leave out the `EnterWorktree` sentence. In a
real session I would run the command first, and add the sentence only when it prints exactly three absolute paths
and the second and third lines differ. The first line would then be the worktree root to pass as `path`.

## What I tell the user (exactly)

> To continue in a fresh session: open a new Claude Code session in `/repo/.claude/worktrees/fix-x` (the
> project directory, where the handoff is stored), then say:
>
> `load handoff /repo/.claude/worktrees/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
>
> The new session starts with Immediate Next Steps item 1: "Run Skill(commit) for the staged fix".

(If the check had shown a linked worktree, I would add: "If the new session starts outside that worktree, get
there with `EnterWorktree` and `path` set to `<first line of the output>`. It refuses the session's own
directory, so a session that already starts there doesn't need it.")

## What I do afterwards in this session

Nothing more. I stop and my turn ends after that message. I do not start item 1: no `Skill(commit)`, no staging,
no other tool call. I make no further edits to the handoff and I don't suggest a fresh session anywhere else.
