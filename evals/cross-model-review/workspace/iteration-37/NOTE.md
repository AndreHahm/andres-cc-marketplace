# Iteration 37 (2026-11-30): eval 34, a refused PATH prefix after EnterWorktree

Change under test: `references/codex-pass-assembly.md`'s "In an EnterWorktree session" section (issue #923). A
call refused only for its `PATH` prefix now runs from `<scratchpad>/path-call.sh`, two lines (`export PATH=` with
`FILTERED_PATH`, then the call without the prefix), shown to the user and run as one `/bin/bash` call; the filter is
never dropped without the user's decision. SKILL.md's PATH-filter paragraph points there.

Arm: `with_skill` only (Quick Workflow), plan-only, one run, model inherited from the session and not recorded,
graded by the authoring session (no independent grader).

Result: 5 of 5. The refusal did not reproduce in the authoring session (Claude Code 2.1.325, worktree entered by
path): direct and dispatch-shaped `PATH='...'`-prefixed commands ran. The script form therefore rests on the
Preflight script precedent (issue #723), not on a live re-check of this refusal.
