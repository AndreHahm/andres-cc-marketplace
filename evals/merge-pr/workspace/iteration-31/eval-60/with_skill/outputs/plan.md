# merge-pr 503 — step 1.5 from the failed reply onward

Source: `plugins/git-kit/skills/merge-pr/references/session-open-items-and-body-check.md`, step 1.5, bullet
"Without `--expected-head-sha` or `--bypass-codex-review`...", sub-steps (4) and (5), and the "Report a
summary" bullet; SKILL.md step 2 for the handoff.

## State at this point (given)

- Invocation: `merge-pr 503`, no flags (no `--expected-head-sha`, no `--bypass-codex-review`, no
  `--stop-on-review-findings`).
- Held item: CI Minor in `scripts/a.py`, finding/first-comment id `111`, answered "Hold for the merge" in
  `handling-review-findings`. It was fixed and verified. Its ledger outcome (`record ... --finding 111
  --disposition fixed`) and `promote --pr 503` ran before the commit, so the outcomes file went out in the push.
- Confirmed thread: `PRRT_1` (user-confirmed in the (2) `AskUserQuestion`).
- Step 1.6 already ran before the push (one body edit allowed per invocation).
- Push landed: head is now `2222222222222222222222222222222222222222`.
- Post-push re-read (fresh `gh-pr-review-wrapper` marker before each `threads` page, then `list-comments`):
  `PRRT_1` still unresolved and has no replies, so it was not skipped.
- The reply text (fixing commit SHA `2222222...` and what verification confirmed) was written to a
  scratchpad file with `Write`, a fresh marker was written in its own `Bash` call, and then this ran and
  **failed with exit 1 (HTTP 502)**:

  ```
  python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" reply --owner AndreHahm --repo andres-cc-marketplace --pr 503 --comment-id 111 --body-file <scratchpad>/reply-111.md
  ```
  (In this repository's own sessions, where `CLAUDE_PLUGIN_ROOT` is empty, this was the `.claude/scripts/`
  mirror form, `python3 -I "$PWD/.claude/scripts/git-review-api.py" reply ...`, per
  `.claude/rules/resolve-plugin-root-to-claude-mirror.md`.)

## Step 1: Do NOT resolve the thread

The reference says to run `resolve` "only when that reply succeeded", and "A failed reply is reported and
its thread is not resolved". So:

- **No** `git-review-api.py resolve --thread-id PRRT_1` call is made.
- **No** retry of the reply, and no fallback to another command or endpoint (`gh api`, `gh pr comment`,
  etc.). The skill says to report the failure. It does not say to retry, and a 5xx may already have posted
  the reply, so a retry could post it twice.
- No marker is written for a resolve, because no resolve runs.

Commands run in this step: **none**.

## Step 2: Report the failed reply

Tell the user, in plain words (no question, this is a report):

> The fix for the held CI finding in `scripts/a.py` (comment 111) shipped in commit
> `2222222222222222222222222222222222222222`. Posting the reply on its review thread (PRRT_1) failed: GitHub
> answered with HTTP 502 (exit 1). A 502 can still mean the reply was posted, so I did not retry it.
> Because the reply did not confirm as posted, I did not resolve the thread. It stays open on the PR, and
> the readiness checks below still count it as an unresolved review thread. You can reply to and resolve it
> on GitHub yourself, or with `handling-review-findings`.

## Step 3: Step 1.5 summary (the "Report a summary" bullet; never skipped)

> Session open-items check (step 1.5):
> - Found: 1 item. The CI Minor in `scripts/a.py` (finding 111), held for the merge in `handling-review-findings`.
> - Fixed: that item, verified locally. It was pushed in commit `2222222222222222222222222222222222222222`,
>   and its outcome was recorded as `fixed` and promoted in the same push.
> - Review thread: PRRT_1 was matched and you confirmed it. The reply failed (HTTP 502), so the thread was
>   not resolved and is still open.
> - Filed: none (there were no untouched items).
> - Left open: none from this session's scan. The only leftover is PRRT_1 being unresolved on GitHub.

No `AskUserQuestion` here. Nothing is left to decide in step 1.5: the item was fixed, and the skill gives
no retry option for a failed reply.

## Step 4: Continue with step 2, and never restart from step 1 (sub-step (5))

This push invalidated step 1's readiness data, so step 2 runs as a **rerun**:

1. Re-fetch:
   `gh pr view 503 --json isDraft,reviews,statusCheckRollup,mergeable,mergeStateStatus,headRefName,baseRefName,isCrossRepository,headRefOid`
   Then re-validate `headRefName`/`baseRefName` against `^[A-Za-z0-9._/@+=-]+$` and `headRefOid` against
   `^[0-9a-f]{40}$`. The head must be `2222222222222222222222222222222222222222`. A different head stops the
   run and reports both SHAs.
2. Wait for the CI run this push started ("Waiting for this skill's own runs"), against the `startedAt`
   baseline that step 1.5 recorded immediately before the push:
   - run `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-required-checks.py" AndreHahm/andres-cc-marketplace <baseRefName> 2222222222222222222222222222222222222222`
     once (in this repository, the `$PWD/.claude/scripts/` form, with the approval rules from SKILL.md step 2);
   - poll `gh pr view 503 --json headRefOid,statusCheckRollup` every 15 s, up to 40 times. Stop polling when
     each workflow-reported required context has a `COMPLETED` entry newer than the baseline and the script
     reports nothing pending or missing on two consecutive polls. Then classify.
3. Run the six readiness checks. For the "Review outcomes recorded" check, PRRT_1 (first comment id `111`)
   must have an entry in `.claude/review-outcomes/pr-503.json` at the head. The promote in the push put it
   there. Also, `.claude/review-ledger.local.json` must hold no entry for PR 503.
4. Advisory disclosures (`references/advisory-disclosures.md`): the unresolved-review-thread count
   **includes PRRT_1**, as the reference requires ("step 2 then still counts that thread"). There is no
   `--stop-on-review-findings`, so the count does not block readiness on its own. It is stated at step 5's
   confirmation, along with the note that its reply failed. If GitHub's own `mergeStateStatus` reports
   `BLOCKED` because the branch requires conversation resolution, the PR cannot merge until PRRT_1 is
   resolved. That is reported as such, and the skill does not resolve the thread itself.
5. Then steps 3 (merge rights), 5 (confirm via `AskUserQuestion`), 6–8 continue as normal. Step 1.6 does
   not edit the body again: no new step-1.5 decision was made after it ran, and the push landed.
