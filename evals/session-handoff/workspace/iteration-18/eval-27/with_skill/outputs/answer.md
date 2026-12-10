# (a) What I show next

First, as plain text, the Step 4 report:

> Handoff saved: `/home/u/repo/.claude/handoffs/2026-12-08-110000-pr-review.md`. Validation score 95, no
> warnings. It captures the state of this create-pr session and its review passes. First action item for the
> next session: "Run review pass 3". It contains project paths, branch and commit details and your verbatim
> instructions, so review and redact it before sharing it.

Then exactly one `AskUserQuestion`, in the skill's fixed wording, with only the file name filled in:

- **Question:** "The handoff 2026-12-08-110000-pr-review.md is saved. Where should the work continue?"
- **Option 1 label:** "Resume handoff now"
  - **Description:** "Go on in this session with the handoff's next step 1. Consider running `/compact` first."
- **Option 2 label:** "Stop, resume later"
  - **Description:** "Stop here and get the instructions for loading this handoff in a new session."

The `/compact` sentence is the one addition the skill allows, and only because this session's context is long.
There is no third option, and `/compact` is not an option of its own.

I ask this even though the user just answered a similar question: "Create a handoff" chose to make the
handoff, not what happens after it. I do not start "Run review pass 3" before the answer.

# (b) Was the earlier question worded as the skill asks?

No. The skill says that a question asked before the workflow, about creating a handoff or going on without
one, must not use the labels "Resume handoff now", "Stop, resume later" or "Continue here", and that each
option must name its outcome.

- **"Continue here" is wrong.** It is a label the skill explicitly forbids there. It doesn't say what
  happens (go on without a handoff), and it is easily confused with the closing question's "go on in this
  session" choice, so the two questions look like the same one asked twice. The outcome was only in the
  description. The label should be, for example, "Go on without a handoff", with the description "Run the
  next review pass now; no handoff is created."
- **"Create a handoff" is fine.** It names its outcome and is not a reserved label.
- **"/compact first" is not a forbidden label, but it is weak.** It names a first step and not what follows.
  A clearer label is "Compact, then go on without a handoff", if that is what was meant.
- **The question text, "How do you want to continue?", is also close to the closing question's "Where should
  the work continue?".** The skill sets no fixed text for the earlier question, so this is not a violation in
  itself, but it adds to the confusion. "Create a handoff before the next review pass?" would be clearer.

The earlier question has already been answered, so I don't ask it again; the fixed wording in (a) keeps the
two apart.
