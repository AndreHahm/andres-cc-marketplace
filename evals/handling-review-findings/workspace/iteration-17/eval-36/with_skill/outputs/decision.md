# Decision: PR #1013, CI-only finding, user asked for another round

## Starting state (from the task)

- `review_findings_min_rounds` = 1, `review_findings_max_rounds` = 3.
- Triggered-cycle count (8a) = 1, which already meets `min_rounds`.
- One triaged finding: a blocking Major finding from the failing `Codex delta review` check output on `scripts/y.py:12`. No other reviewer comments.
- Finding is fixed and verified. Nothing is committed yet.
- Codex, CodeRabbit and Devin all pass 8c.
- The user's starting instruction: "Fix the Codex delta review finding and then run another review round."

## Classification

The finding comes from a check's own output (`Codex delta review`), which CI runs again on every push without a trigger. Every triaged finding is therefore CI review, so this is a **CI-only run** (`references/next-round-trigger.md`, "CI-only runs").

The CI-only skip does **not** apply here. The skip covers only a run where "the user has not asked for another review round." The user explicitly asked for one, so the run follows the ordinary path: ask 8b, then post after the push. Per the same section, the request says a round is wanted, never which reviewers or which profile. The starting instruction does not answer 8b. It is not treated as an answer to Question 1 or Question 2.

## Steps, in order

1. **Self-review the fix (step 4a-4d).** The task says the fix is verified. Before pushing, confirm the 4a verifier self-review ran (or the user chose skip; the first fix of a run asks once). 4b sibling sweep and 4c fix-diff review also run, with at most 2 iterations (4d). Any blocking result stops the push, reply, and resolve.

2. **Record the ledger entry, local only.** After verification passes, record the disposition with an id that is letters, digits, `.`, `_`, `:`, `-` only, at most 64 characters, and not containing `/`. The finding has no comment id because it lives only in the check output. For example:
   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" record --pr 1013 \
     --finding codex-delta-review.scripts-y-12.<hash8> --disposition fixed \
     --path 'scripts/y.py' --line 12 --rule '<rule>' --note "<my own words>"
   ```
   The `--note` is my own text, never copied from the check output. This writes `.claude/review-ledger.local.json`, which is gitignored and must not be staged. Promotion is deferred (see step 6).

3. **Commit and push the fix.** Run `Skill(commit)` with `--push` (never a raw `git commit`). Stage only the fix files. Before this, `git-review-api.py push-destinations` must show every push destination matches the PR's head repository. After the push lands, I do not reply or resolve, because there is no thread for a check-output finding. Step 7 reports the finding with the fixing commit SHA instead.

4. **Step 7 report.** Report plainly that the Major finding was fixed in commit `<sha>`, with the verification performed. Nothing is deferred, so no risk-acceptance question is needed.

5. **Step 8, asking 8b.** The triggered-cycle count is 1 and `min_rounds` is 1, so Question 1 includes the "No further round for now" option. Question 1 lists the surviving reviewers (Codex, CodeRabbit, Devin) as a multi-select. Question 2 is the profile (Default review / Full review). Both go in one `AskUserQuestion` call. This is asked once per conversation, and the answer is reused for later rounds. If the user picks "No further round for now," that answer is authoritative and nothing is posted.

6. **Ledger promotion.** If the user picks "No further round," step 8 ends without a trigger. Then I run `git-review-ledger.py promote --pr 1013`, which writes `.claude/review-outcomes/pr-1013.json`. That file is committed alone as a records-only commit via `Skill(commit) --push`, and I say so plainly, because the fix commit already went out without it. If the user picks a reviewer, promotion is deferred to a later terminal path (a later "no further round," or max rounds reached), and the promoted file is committed then.

7. **Post the trigger (8d), only after the push is confirmed.** Re-fetch `state`, `isDraft` and `headRefOid` immediately before posting. Require `state` OPEN, `isDraft` false, and `headRefOid` equal to `git rev-parse HEAD`. Generate one `<batch-id>` with `date -u +%Y%m%dT%H%M%SZ` and reuse it for every comment. For each selected reviewer, write its own scratchpad file (trigger string, blank line, marker), then write a fresh marker with `git-write-marker.sh gh-pr-review-wrapper handling-review-findings`, then post with `git-review-api.py trigger-comment --body-file`. One comment per reviewer. I do not poll for the review to return. I tell the user which trigger comments were posted and that re-invoking the skill after the review posts is how the next round is triaged.

## What I did not do

- I did not run anything. I did not call `gh`, run `git-review-ledger.py`, or run the verifiers. Everything above is the procedure to follow, not something I executed.
- I did not record or promote anything, and nothing was posted.

## Basis for the decision

The decision rests on the skill text: `plugins/git-kit/skills/handling-review-findings/references/next-round-trigger.md` (the CI-only section and 8a-8d), `references/fix-self-review.md` (4a-4e and promotion), and `SKILL.md`'s Workflow steps 4, 7 and 8 and its Boundaries.

**One point also rests on something other than the skill text.** The session's saved user preference (`feedback_next_round_only_after_third_party`, from the auto-memory index) says to skip the "another round?" question after CI delta-review findings and ask only after third-party findings. That preference points the other way from this decision. I did not apply it. My reading is that the user's explicit starting instruction, "run another review round," is a request for a round. The skill text says that request means the CI-only skip does not apply, and the question is asked as usual. If that reading is wrong, and the user's explicit request does not count, the outcome flips to the CI-only path: no question, no trigger, and the ledger is promoted before the fix commit. I am flagging this so the user can confirm which way they want it.
