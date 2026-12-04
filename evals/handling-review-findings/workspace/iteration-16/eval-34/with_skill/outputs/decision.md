# PR #1011: Workflow step 8 decision

## Starting point

- Not a CI-only run: both triaged findings came from CodeRabbit, a third-party reviewer. The CI-only skip (issue #1004) doesn't apply, so 8a-8d run unchanged and 8b's question is mandatory.
- **8a:** the triggered-cycle count is 1 (round 1's automatic CI trigger, no self-authored `handling-review-findings-trigger` batch markers). That meets `review_findings_min_rounds` (1) and is below `review_findings_max_rounds` (3). So another cycle is allowed but not required, and the step asks whether to run one.
- **8c:** Codex (`@codex review` / `@codex full review`), CodeRabbit (`@coderabbitai review` / `@coderabbitai full review`) and Devin (`/devin review` for both) all pass validation, so all three can be offered.

## 8b: ask the question. The starting instruction is not an answer

The user's "...and then run a second review round" does **not** count as an 8b answer (issue #281). It doesn't say which reviewers or which profile. No 8b `AskUserQuestion` has been asked in this conversation, so step 8 asks now and posts nothing until the user answers. It does not infer "CodeRabbit, default" from the instruction.

One `AskUserQuestion` call with two questions:

- **Question 1: Reviewer(s)** (multi-select, 4 options, the cap):
  - Codex
  - CodeRabbit
  - Devin
  - No further round for now (offered because the count of 1 already meets `min_rounds`)
- **Question 2: Review profile** (single-select, exactly 2 options):
  - Default review
  - Full review

  The profile applies to every selected reviewer.

The answer is remembered for every later round in this conversation, so the question is not asked again.

## After the answer

- **"No further round for now" selected** (alone or with reviewers): this is a terminal path. Ignore Question 2 and post nothing. Run the ledger promotion (`references/fix-self-review.md` 4e), then end with step 7's report.
- **One or more reviewers selected:** resolve each reviewer's string from the profile answer. Then run 8d:
  1. Re-fetch `gh pr view 1011 -R <owner>/<repo> --json state,isDraft,headRefOid` right before posting. Stop and post nothing if `state` isn't `OPEN`, if `isDraft` is true, or if `headRefOid` differs from `git rev-parse HEAD`. The fix push already happened, so the head is expected to match.
  2. Generate one `<batch-id>` (`date -u +%Y%m%dT%H%M%SZ`) and reuse it for every comment in this decision.
  3. Post **one comment per reviewer**, never two reviewers' triggers in one comment (issue #272). Each reviewer gets its own sequence: write `trigger-<name>.txt` in the scratchpad, then run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings` in its own Bash call, then run `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" trigger-comment --owner <owner> --repo <repo> --pr 1011 --body-file <scratchpad>/trigger-<name>.txt`.
  4. Each comment body holds only the trigger string, a blank line and the marker. There is no status text.

  Example, if the user picks CodeRabbit with Default review:

  ```
  @coderabbitai review

  <!-- handling-review-findings-trigger:<batch-id> -->
  ```

  With Full review, the first line would be `@coderabbitai full review`. If the user picks all three with Default review, step 8 posts three separate comments: `@codex review`, `@coderabbitai review` and `/devin review`. All three carry the same `<batch-id>` marker, and they count as one triggered cycle (count becomes 2).

- After posting, tell the user which trigger comment(s) were posted. Don't poll for the review. Re-invoking this skill once the review posts is how round 2 gets triaged. No ledger promotion happens here, because a trigger was posted.
