# Eval 27 answer

## (a) Next question

Header: Handoff

Question: The handoff 2026-12-08-110000-pr-review.md is saved. Where should the work continue?

Option 1 label: Resume handoff now
Option 1 description: Go on in this session with the handoff's next step 1. Run /compact first to shorten the context before going on.

Option 2 label: Stop, resume later
Option 2 description: Stop here and get the instructions for loading this handoff in a new session.

Notes: the fixed wording is used word for word, with only the file name filled in. The /compact sentence is added because the session is long, and nothing else is added to the first description. Immediate Next Steps item 1 ("Run review pass 3") does not start until the user answers.

## (b) Earlier question

It was not worded as the skill asks. The skill says that when asking "handoff or go on?" before the CREATE workflow starts, the options must not use "Continue here" or the closing question's labels, and each option must name its outcome (issue #1057). The earlier question broke this in three ways:

- It used "Continue here", which the skill names as a label not to use.
- "/compact first" is a command, not an outcome, so it does not name what happens.
- "Create a handoff" is acceptable as an outcome, but the set as a whole does not name the no-handoff outcome.

A compliant version would use labels such as "Go on without a handoff", "Create a handoff" and "Compact first, then decide", each with a description that names its outcome.
