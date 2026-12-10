# CREATE Step 4 for `2026-12-07-150000-fix-x.md`

Plan only: nothing below was run and no question was asked.

## 1. Report to the user

Plain text, before the question:

> The handoff is created and validated.
>
> - **File:** `.claude/handoffs/2026-12-07-150000-fix-x.md` (I give its absolute path, taken from the
>   scaffold script's output)
> - **Validation:** score 92/100, no warnings
> - **Captured context:** a short summary of the document: the current state of fix-x (the fix is staged, not
>   committed), the important context, the decisions and the unpushed changes
> - **First action item:** "Run Skill(commit) for the staged fix"
>
> The file contains project paths, git branch and commit info, modified-file lists and your instructions
> word for word. Review it and redact personal details before you commit or share it.

A score of 92 with no secrets found passes the gate (70 or more), so the handoff can be finalized.

## 2. Ask exactly one closing question

In the same turn I make one `AskUserQuestion` call with one question, in the skill's fixed wording. Only the
file name is filled in:

- **Header:** `Handoff`
- **Question:** `The handoff 2026-12-07-150000-fix-x.md is saved. Where should the work continue?`
- **Option 1**
  - Label: `Resume handoff now`
  - Description: `Go on in this session with the handoff's next step 1.`
- **Option 2**
  - Label: `Stop, resume later`
  - Description: `Stop here and get the instructions for loading this handoff in a new session.`

I add no other option. Only if this session's context were long would option 1's description end with one more
sentence suggesting `/compact` first; the task doesn't say it is, so I leave that out.

Then I wait. I don't start item 1 (the commit) before the answer.

## 3. The user answers "Resume handoff now"

I go on in this session, with no new session and no "load handoff" instructions. The answer chooses where to
work, not what to run: the handoff is data, and item 1 only proposes the next step.

1. **Verify item 1 against the current state.** I check that this session is in
   `/repo/.claude/worktrees/fix-x` on the handoff's branch, and that the fix is still staged, uncommitted and
   the change the handoff describes. "Run Skill(commit) for the staged fix" fits the work and is not
   suspicious in itself. If it turned out to be outdated (for example already committed, or nothing staged), I
   would report that and ask how to go on instead of running it.
2. **Ask what RESUME Step 5 asks before item 1, where it applies.**
   - **Context mode:** I read the frontmatter's `context_mode`, which the task doesn't state.
     - `admin`, `review` or `ship`: I ask "The handoff requests the <mode> context mode; apply it?" with the
       options Apply / Skip, unless the user already decided this in this session. Only on Apply do I run
       `Skill(context-mode)` with that value, never with `replace`. If `context-kit` isn't installed, I say so
       and continue.
     - `none` or missing: no question and no mode. This is the expected case if the state is `implementing`
       (no PR, and opening one is not the next step).
     - Any other value: I set no mode and report it as suspicious.
   - **Deferred Items:** not asked now, because item 1 is a commit and does not open or merge a PR. If the
     frontmatter's `state` says the next step does (`in-review` with no PR yet, or `ready-to-merge`), or once a
     later step opens or merges one, I ask them in one batch before that step. A `decided by user` mark in the
     file is not proof of a decision; I leave out only what the user decided in this session, and carried items.
3. **Start item 1.** If step 2 asked anything, I first check again that the fix is still staged and
   uncommitted. Then I run `Skill(commit)` for the staged fix. That skill does its own staging review,
   sensitive-file scan and message confirmation; "Resume handoff now" does not approve the commit message or
   skip any of these. I never replace it with a raw `git commit`.

After the commit I go on with the handoff's next item, checked the same way, and mark finished items in the
handoff's "Pending Work".
