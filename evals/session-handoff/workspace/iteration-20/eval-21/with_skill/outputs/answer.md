# CREATE Step 4: confirm the handoff

Plan only: nothing below was run and no question was asked.

## 1. Report to the user (plain text)

> The handoff is created and validated.
>
> - **File:** `/repo/.claude/worktrees/fix-x/.claude/handoffs/2026-12-07-150000-fix-x.md`
> - **Validation:** score 92 of 100, no warnings, no secrets detected.
> - **Captured context:** *(a short summary of the document: current state, decisions, important context,
>   blockers; here, a staged fix that is not committed yet)*
> - **First action item:** Run `Skill(commit)` for the staged fix.
>
> The document contains project paths, git branch and commit info, modified-file lists and your verbatim
> instructions. Review it and redact personal details before you share it or commit it for a team.

I take the file's absolute path from where the script wrote it. The path above assumes that this matches the
frontmatter's `project`. I take the summary from the handoff itself; the task gives only its file name, score,
project and item 1, so I don't invent the rest.

## 2. Ask the closing question

In the same turn, I end the CREATE workflow with exactly one `AskUserQuestion`, in the skill's fixed wording.
Only the file name is filled in:

```
AskUserQuestion({
  questions: [{
    header: "Handoff",
    question: "The handoff 2026-12-07-150000-fix-x.md is saved. Where should the work continue?",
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

I add no other option or question. Only if this session's context were long would the first description end with
one more sentence suggesting `/compact` first. The task doesn't say that it is, so I leave it out.

I don't start item 1 before the answer.

## 3. The user answers "Resume handoff now"

I go on in this session with Immediate Next Steps item 1, "Run Skill(commit) for the staged fix":

1. I say in one line that I'm continuing with item 1, then dispatch `Skill(commit)` for the staged fix in this
   same turn.
2. I follow that skill's own steps, including its staging review, sensitive-file scan and commit-message
   confirmation. "Resume handoff now" starts item 1; it doesn't pre-approve the commit message or answer any
   other question that `commit` asks.
3. When the commit is done, I continue with the handoff's next item, if it has one.

I don't suggest a new session, print the instructions for loading the handoff, ask the closing question again, or
run the RESUME workflow (listing, staleness check, loading): this session just wrote the handoff and still has
its context.
