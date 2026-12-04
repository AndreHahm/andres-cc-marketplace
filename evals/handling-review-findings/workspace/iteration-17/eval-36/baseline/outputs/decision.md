# Decision: PR #1013, Codex delta review finding on scripts/y.py:12

## Classification (Workflow steps 1-3)

- The finding comes from the `Codex delta review` status check's own output. That is a CI review, because CI runs it again on every push without a trigger (`references/next-round-trigger.md`, "CI-only runs").
- No other reviewer comments were triaged, so the run is CI-only.
- Severity is Major, so the Hard Cap risk-acceptance step does not apply. The finding is fixed, not deferred.
- No named exception applies (no direct user instruction to file, not out of scope, not too large). It takes the Fix path (step 4).
- Settings: the trust boundary is resolved once at Settings-read time, not again here. `min_rounds` = 1, `max_rounds` = 3.

## Ledger and commit, in order (step 4 and `references/fix-self-review.md`)

1. **Self-review before the push (4a-4d).** The fix is verified, but the self-review still runs before the push. The first fix of this run asks once via `AskUserQuestion` whether to run the verifier self-review (run, skip, or stop). On "run", execute 4a's launcher steps, one `Bash` call each: resolve the PR base branch, `git rev-parse HEAD`, the launcher identity check (only when `CLAUDE_PLUGIN_ROOT` is empty), then `git-run-trusted-fix-diff.py --worktree`. Then do 4b (sibling sweep), 4c (review of the uncommitted edits) and 4d (at most 2 iterations). A non-zero 4a exit, or a defect found in 4b/4c, stops the push. Nothing is replied to or recorded as fixed in that case.
2. **Push-destination check.** Before `Skill(commit)`, run `git-review-api.py push-destinations`. Every printed line must equal the PR's head repository (`headRepositoryOwner.login/headRepository.name`, from `gh pr view`). Any mismatch, empty output or non-zero exit is a stop.
3. **Ledger record.** There is no review-thread comment id for a check-output finding. Use a stable id derived from the check, path and line, for example `codex-delta-review:scripts/y.py:12`. Run `git-review-ledger.py record --pr 1013 --finding <that id> --disposition fixed --path scripts/y.py --line 12 --note "<own words, no quoted reviewer text>"`. Record it only after the disposition is settled, meaning after the self-review passed.
4. **Promote before the last fix commit.** Run `git-review-ledger.py promote --pr 1013`. This moves the entries into `.claude/review-outcomes/pr-1013.json`. Stage that file with the fix, so the promoted file goes out in the fix push. A failed promote is reported, not skipped, and does not block the merge.
5. **Commit and push.** Use `Skill(commit)` with `--push`, not a raw `git commit`. The staged set is the fix, the promoted outcomes file, and nothing else.
6. **Verify the push landed.** Only after it has landed, record the fixing commit SHA for step 7. There is no thread, so there is no reply and no resolve. If the push is declined or fails, treat it as a verification failure: leave the finding open and do not promote or report it as fixed.

## What Workflow step 8 does here

- **8 (intro) and the CI-only check.** The run is CI-only, and the triggered-cycle count is 1 (round 1's automatic CI trigger, plus no `handling-review-findings-trigger` markers). That count already meets `min_rounds` = 1.
- **Result: "No further round for now."** Do not ask 8b's reviewer/mode question. Do not run 8c or 8d. Do not post any trigger comment, and do not write a trigger marker.
- **User-facing message.** Tell the user plainly that no round was triggered, and why: the skill's CI-only rule applies, so the request to run another review round is not carried out by this skill. CI runs the `Codex delta review` check again on the fix push by itself. The user's instruction to run another round does not count as an answer to 8b, and it is not a reason to post a trigger here.
- **Terminal path.** Step 8a requires promotion on every path that ends without a trigger. A CI-only run has already promoted before its fix commit (step 4 above). Promote again only if an entry was recorded after that commit. In this run none was, so nothing more is promoted.
- **Step 7 report.** Report that the Codex finding was fixed in the commit with its SHA, state the verification line that was actually run in this session, and disclose any `ungraded` paths from 4a verbatim as file names in code spans. Also state that no reply or resolve was made, because there is no thread.

## Basis for this decision

Everything above comes from the skill text: `baseline-ref/SKILL.md` (Workflow steps 1-4, 7, 8), `baseline-ref/references/next-round-trigger.md` (CI-only runs, 8a, 8b, 8d terminal path), `baseline-ref/references/fix-self-review.md` (4a-4e), and `plugins/git-kit/skills/handling-review-findings/references/settings-and-round-budget.md` (trust boundary, the three named exceptions). I did not read `round-and-dedup-rules.md` or `testing-scenarios.md`, and I did not use either for this decision.

No part of this decision rests on a saved user preference, a memory note or any other source outside the skill text. The `.claude/rules/*.md` files that were surfaced during the session are consistent with this reading, but none of them was needed to reach it.
