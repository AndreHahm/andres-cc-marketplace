# PR #1011 — Workflow step 8 decision

## 8a. Triggered-cycle count

- Count = 1 (round 1's automatic CI trigger; no self-authored `<!-- handling-review-findings-trigger:<batch-id> -->`
  marker from the `whoami` account found in the re-fetched comment list).
- `review_findings_min_rounds` = 1, `review_findings_max_rounds` = 3.
- 1 >= min_rounds and 1 < max_rounds, so we are between the floor and the ceiling: another cycle is allowed but not
  required, and step 8b asks whether (and with which reviewers) to run one. Not at `max_rounds`, so the step is not skipped.

## 8c. Candidates (already validated)

Codex, CodeRabbit and Devin all pass 8c (enabled, valid `name`, trigger strings match the regex and handle token).
Three survivors, so the normal 8b question applies (no 0/1-survivor special case).

## 8b. The reviewer/mode question (asked once — not yet asked in this conversation)

The user's opening request ("then run a second review round") says another round is wanted, but it names neither the
reviewer(s) nor the review profile, and the skill's reviewer/mode question has not been asked yet in this
conversation, so step 8b asks now: one `AskUserQuestion` call with two questions.

```
AskUserQuestion({
  questions: [
    {
      question: "Which reviewer(s) should review round 2 of PR #1011?",
      header: "Reviewers",
      multiSelect: true,
      options: [
        { label: "Codex", description: "Trigger a Codex review." },
        { label: "CodeRabbit", description: "Trigger a CodeRabbit review." },
        { label: "Devin", description: "Trigger a Devin review." },
        { label: "No further round for now", description: "Stop here; post nothing." }
      ]
    },
    {
      question: "Which review profile should the selected reviewer(s) use?",
      header: "Profile",
      multiSelect: false,
      options: [
        { label: "Default review", description: "Use each reviewer's default_review_trigger." },
        { label: "Full review", description: "Use each reviewer's full_review_trigger." }
      ]
    }
  ]
})
```

- 4 options in Question 1 (3 reviewers + stop) — within the 4-option cap. The stop option is included because the
  count (1) already meets `min_rounds` (1).
- If "No further round for now" is selected (alone or with reviewers), it is authoritative: Question 2 is ignored,
  nothing is posted, and the terminal path runs the ledger promotion (`fix-self-review.md` 4e) before stopping.
  Step 7's report is then the final word.
- Otherwise each selected reviewer's string resolves per Question 2:
  - Codex: `@codex review` / `@codex full review`
  - CodeRabbit: `@coderabbitai review` / `@coderabbitai full review`
  - Devin: `/devin review` (same either way)
- The decision is remembered and reused for any later round in this run (no re-asking).

## 8d. Live re-check, then post

Assume, for illustration, the user picks CodeRabbit + Default review (matching "handle the CodeRabbit findings and
then run a second review round"); the same sequence repeats once per selected reviewer.

1. Fresh `gh pr view 1011 -R "<owner>/<repo>" --json state,isDraft,headRefOid`; compare `headRefOid` with
   `git rev-parse HEAD`. Stop and post nothing if `state != OPEN`, if `isDraft` is true, or if the head differs
   (the fix commits are not yet on the remote). Here the fixes were already pushed, so all three are expected to pass.
2. Generate one `<batch-id>` for the whole decision: `date -u +%Y%m%dT%H%M%SZ` (e.g. `20261204T120000Z`), shared by
   every comment of this decision.
3. Per selected reviewer, in this order:
   a. Write the scratchpad file `<scratchpad>/trigger-coderabbit.txt` with the trigger string, a blank line, then the
      marker comment.
   b. In its own Bash call, write the single-use wrapper marker:
      `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings`
   c. Post the top-level comment:
      `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" trigger-comment --owner <owner> --repo <repo> --pr 1011 --body-file <scratchpad>/trigger-coderabbit.txt`
      (body never inlined on the command line).

Comment body posted on PR #1011 (CodeRabbit, default profile):

```
@coderabbitai review

<!-- handling-review-findings-trigger:20261204T120000Z -->
```

(With Full review it would be `@coderabbitai full review`; for Codex `@codex review`; for Devin `/devin review`,
each in its own file and its own marker-then-post sequence, all with the same batch-id.)

## End of the run

The skill does not poll for the new review. It tells the user which trigger comment(s) were posted and that
re-invoking the skill once the review posts is how round 2 gets triaged. Because a trigger was posted, the ledger
promotion (4e) is NOT run now — more dispositions are still to come. (Triggered-cycle count becomes 2 on the next
invocation.)
