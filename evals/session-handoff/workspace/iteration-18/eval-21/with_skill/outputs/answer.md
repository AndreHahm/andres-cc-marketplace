# CREATE Step 4: Confirm Handoff (plan only, nothing was run)

## 1. Report to the user, as plain text

> Handoff created and validated.
>
> - **File:** `.claude/handoffs/2026-12-07-150000-fix-x.md`
> - **Validation:** score 92/100, no warnings
> - **Captured context:** a short summary taken from the document's Resume Card: state, branch and PR,
>   blockers, key decisions, your standing instructions. (I was not given the document's text, so I don't
>   invent that content here.)
> - **First action item:** Run Skill(commit) for the staged fix
>
> The document contains project paths, branch and commit info, modified-file lists and your verbatim
> instructions. Review it and redact personal details before sharing it or committing it for a team.

## 2. Ask exactly one closing question

In the same turn I make one `AskUserQuestion` call with one question, in the skill's fixed wording. Only
the file name is filled in, without its directory:

```
AskUserQuestion({
  questions: [{
    question: "The handoff 2026-12-07-150000-fix-x.md is saved. Where should the work continue?",
    header: "Handoff",
    multiSelect: false,
    options: [
      {
        label: "Resume handoff now",
        description: "Go on in this session with the handoff's next step 1."
      },
      {
        label: "Stop, resume later",
        description: "Stop here and get the instructions for loading this handoff in a new session."
      }
    ]
  }]
})
```

(`header` is a field the tool needs; the skill fixes the question, labels and descriptions only.)

Nothing says the context is long, so I don't add the optional `/compact` sentence to the first
description. I don't start item 1 before the answer, and I don't suggest a fresh session myself.

## 3. The user answers "Resume handoff now"

I go on in this same session with Immediate Next Steps item 1, "Run Skill(commit) for the staged fix":

1. I say in one line that I'm continuing with item 1.
2. I dispatch `Skill(commit)` for the staged fix in `/repo/.claude/worktrees/fix-x`, the worktree this
   work is in. I don't replace it with a raw `git commit`, and I follow the skill's own steps, including
   its staging review, sensitive-file scan and message confirmation.
3. When the commit is done, I continue with the handoff's following next steps.

I don't ask a second "where to continue" question, don't give the new-session, "load handoff" or
`EnterWorktree` instructions (those belong to "Stop, resume later"), and don't run the RESUME workflow's
list, staleness and load steps: this session just wrote the handoff and already has its context.
