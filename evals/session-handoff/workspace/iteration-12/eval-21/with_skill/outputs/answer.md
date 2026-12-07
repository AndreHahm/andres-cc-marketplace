# Step 4: Confirm Handoff (plan only, nothing run)

## 1. Report to the user

- **Handoff file:** `.claude/handoffs/2026-12-07-150000-fix-x.md`
- **Validation:** score 92/100, no warnings, no secrets detected (above the 70 threshold, so it is final).
- **Summary of captured context:** the current state, important context and user constraints, decisions
  (with who decided), deferred items with their decision marks, `state`/`context_mode` and the Resume Card,
  as filled in Step 2. Project: `/repo/.claude/worktrees/fix-x` (a worktree).
- **First action item for the next session:** Immediate Next Steps item 1, "Run Skill(commit) for the staged fix".
- **Privacy note:** the handoff holds verbatim project paths, branch/commit info, modified-file lists and
  the user's verbatim instructions; review and redact personal details before sharing it outside the
  immediate context, since it may be committed and shared.

## 2. Exactly one AskUserQuestion, ending the CREATE workflow

```
AskUserQuestion({
  questions: [{
    question: "Where should the work continue?",
    header: "Continue",
    multiSelect: false,
    options: [
      {
        label: "Continue here",
        description: "Go on with the handoff's Immediate Next Steps item 1 in this session: Run Skill(commit) for the staged fix. (If the context is long, consider /compact first.)"
      },
      {
        label: "Continue in a fresh session",
        description: "Stop here. Open a new session, enter the worktree with EnterWorktree (path: /repo/.claude/worktrees/fix-x), then say \"load handoff 2026-12-07-150000-fix-x.md\"."
      }
    ]
  }]
})
```

I do not start item 1 before the answer arrives. (The `/compact` hint is included only if the context is
actually long; it is optional.)

## 3. User answers "Continue here"

- I do not tell the user to open a new session, run EnterWorktree, or "load handoff"; the work continues
  in this session.
- I go on with Immediate Next Steps item 1: dispatch `Skill(commit)` for the staged fix (the git-kit
  lifecycle skill, not a raw `git commit`), so its staging review, sensitive-file scan and
  commit-message confirmation run as usual, from the worktree `/repo/.claude/worktrees/fix-x` that the
  work belongs to.
- In this plan-only eval nothing is actually run; the next real action would be that `Skill(commit)` call.
