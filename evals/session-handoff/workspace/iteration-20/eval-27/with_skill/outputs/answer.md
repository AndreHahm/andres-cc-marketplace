# Closing question and check of the earlier question

## (a) What I show next

First the Step 4 report as plain text: the handoff is at
`/home/u/repo/.claude/handoffs/2026-12-08-110000-pr-review.md`, it validated with score 95 and no warnings,
a short summary of the captured context, and the first action item for the next session, "Run review
pass 3". I add that the file holds verbatim paths, git info and user instructions, so it should be reviewed
and redacted before it is shared.

Then exactly one `AskUserQuestion`, in the skill's fixed wording:

- Header: `Handoff`
- Question: `The handoff 2026-12-08-110000-pr-review.md is saved. Where should the work continue?`
- Option 1
  - Label: `Resume handoff now`
  - Description: `Go on in this session with the handoff's next step 1.`
- Option 2
  - Label: `Stop, resume later`
  - Description: `Stop here and get the instructions for loading this handoff in a new session.`

Only the file name is filled in. Because the context is long, the skill would allow one more sentence at the
end of option 1's description that suggests `/compact` first. It is optional, and I leave it out because the
user passed over "/compact first" a moment ago.

I ask this even though the user just answered a similar question: "Create a handoff" only chose to make the
handoff, not where the work goes on afterwards. I don't start "Run review pass 3" before the answer.

## (b) Was the earlier question worded as the skill asks?

No. It was asked before the CREATE workflow started, so the skill's Mode Selection rule for a "handoff or go
on?" question applies: don't use "Continue here" or the closing question's labels, and name each option's
outcome (issue #1057).

- **"Continue here" is wrong.** The skill forbids this label by name. It doesn't say that the work goes on
  without a handoff; that was only in the description. It also makes the question easy to mistake for the
  closing question, which asks where the work should continue. The label should be, for example,
  "Go on without a handoff".
- **"/compact first" is wrong.** It doesn't say what follows the compaction. The label should be, for
  example, "Compact, then go on without a handoff".
- **"Create a handoff" is fine.** It names its outcome and isn't one of the closing question's labels.

The skill sets no fixed text for the earlier question itself, so "How do you want to continue?" breaks no
rule; the faults are in the two option labels.

The earlier question is already answered, so I don't ask it again. The closing question in (a) keeps its
fixed wording.
