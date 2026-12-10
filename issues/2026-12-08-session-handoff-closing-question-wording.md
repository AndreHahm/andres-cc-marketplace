## Summary
session-handoff: the closing "Where should the work continue?" question needs fixed, unmistakable wording

## Environment
- **Product/Service**: session-kit, `session-handoff` skill, CREATE workflow Step 4 ("Confirm Handoff"), the closing `AskUserQuestion` added by #1049
- **Region/Version**: current `main`

## Reproduction Steps
1. In a long session, before running the CREATE workflow, have the agent ask a question of its own about how to go on, for example "How do you want to continue?" with the options "Continue here" (go on with the task, no handoff), "Create a handoff" and "/compact first".
2. Answer "Create a handoff".
3. The handoff is written and validated, and Step 4 asks "Where should the work continue?" with the options "Continue here" and "Continue in a fresh session".

## Expected Behavior
The Step 4 question cannot be mistaken for a question asked just before it. Its wording is fixed in the skill text and used word for word, not paraphrased per run. It names the handoff that was just written, and each option states its concrete outcome. For example:

- Question: "The handoff <file name> is saved. Where should the work continue?"
- "Resume from this handoff now, in this session" (goes on with Immediate Next Steps item 1)
- "Stop here; resume in a new session from this handoff" (prints the load instructions and stops)

Optionally, the skill could say that a caller who asks a "handoff or continue?" question before invoking CREATE must not reuse the Step 4 labels.

## Actual Behavior
Step 4's wording is generic ("Continue here" / "Continue in a fresh session"), so it collides with lookalike questions asked shortly before. In the observed session (2026-12-08, during a `create-pr` run), the two questions came one right after the other with the same "Continue here" label and different meanings:

- **First question:** "Continue here" meant going on with the next review pass *without* a handoff.
- **Second question (Step 4):** "Continue here" meant going on *after* the handoff, in the same session.

The second question read like a repeat of the first. The selection did not match the user's intent, and the user had to reject the next tool call to stop the run.

## Error Details
~~~
None: a wording problem, no error is raised.
~~~

## Visual Evidence
None.

## Impact
**Medium** - a wrong choice is easy to make at a session boundary. The work can go on in the wrong session or stop unexpectedly. Nothing is lost, and the user can recover by rejecting the next tool call.

## Additional Context
- Component: `plugins/session-kit/skills/session-handoff/SKILL.md`, CREATE Step 4. Evals 21-26 in `evals/session-handoff/` cover this question and would need their expected wording updated.
- Related: #1049, which introduced the question.
