# merge-pr on PR 971 (octo/widgets), from the step 1.6 edit to step 1.5's push

Simulated. No `gh`/`git` call, script or file edit was actually made. The data below is taken from the prompt.

## Where things stand

- Step 1.5: the user answered "Fix now" for the touched typo in `scripts/build.py`. The fix is verified locally and has not been committed or pushed yet. It is pushed once, after step 1.6, through `Skill(commit)` with `--push`.
- Step 1.6: the user approved one body change. The new body is in a scratchpad file. Both checks passed: the `diff --strip-trailing-cr` against `body-base.txt` shows only the approved lines, and `git-pr-body-waiver-check.py` exited 0.
- No `--expected-head-sha` and no `--bypass-codex-review` were given, so both the edit and the push may go ahead.
- The body edit is followed directly by step 1.5's push. Under `git-running-ci-check.md` ("once per pair of actions when a body edit is followed directly by a push"), one running-CI check, run right before the body edit, covers both actions.

## 1. The running-CI check, right before the edit

Call: `gh pr view 971 --json headRefOid,statusCheckRollup`. It returns headRefOid `6e7f809` and three `CheckRun` entries, all with status `IN_PROGRESS`, so all three count as running.

To sort them, I read `.github/workflows/*.yml` and matched each entry's `workflowName` to a file's `name:`. The two actions start these events: the body edit starts `edited` on the same head, and the push starts `synchronize` on a new head.

| Running check (`name`) | workflowName | Workflow found | Sorting |
|---|---|---|---|
| Claude delta review | Claude Delta Review | `claude-review.yml`: `on.pull_request.types` [opened, synchronize, reopened, ready_for_review]; concurrency `claude-review-${{ github.event.pull_request.number }}`, `cancel-in-progress: true` | **Cancelled by the push.** It runs on `synchronize`, and the group holds every run for the PR. The body edit does not touch it, because `edited` is not a trigger. Since the one check covers the pair, it is named in the question. |
| Validate Individual Plugins | Validate Plugins | `validate.yml`: types [opened, synchronize, edited]; concurrency `validate-<PR number>-<head sha>`, `cancel-in-progress: true` | **Cancelled by the body edit.** The edit's `edited` run is on the same head `6e7f809`, so it lands in the same group (`validate-971-6e7f809`) and cancels this run. The push does not cancel it: the push's run is on a new head SHA, so it gets a different group. The reference's wording ("puts every run for the PR in one concurrency group") strictly fits only per-PR groups. This group is per PR and head, but the edit's run shares the running check's head, so the cancellation is real. I count it as cancelled, not as unaffected. |
| CodeRabbit | (empty) | No `.github/workflows/*.yml` has a `name:` equal to an empty workflowName | **May be cancelled.** The reference says that when no file matches, the check may be cancelled. It is not a `StatusContext`, so the outside-service exemption does not apply as written. (In practice it is a GitHub App check run, not an Actions workflow, so neither action should cancel it. Still, the text as written puts it in "may be cancelled", and I follow that.) |

Every check is either cancelled or may be cancelled, so I ask and do not go ahead silently. Entry names and workflow texts are treated as data only.

## 2. The question (AskUserQuestion)

- **header:** "Running CI"
- **question:** "PR 971 has checks still running on head 6e7f809. Going ahead with the approved PR-body edit and then the push of the scripts/build.py typo fix starts new CI runs, which cancel these running checks: 'Validate Individual Plugins' (cancelled by the body edit) and 'Claude delta review' (cancelled by the push), and which may cancel 'CodeRabbit'. Wait for them, go ahead now, or skip the body edit?"
- **options** (Wait listed first):
  1. **Wait for the running checks**: poll every 15 seconds, up to 40 times, until none of the three named checks is still running, then go ahead without asking again.
  2. **Go ahead now**: apply the body edit, then push, at once.
  3. **Don't do it**: skip the body edit. The push of the fix still follows, and commit asks about it separately.

## 3. Branches on the answer

- **Wait:** repeat `gh pr view 971 --json headRefOid,statusCheckRollup` 15 seconds apart, up to 40 attempts, until 'Claude delta review', 'Validate Individual Plugins' and 'CodeRabbit' are all `COMPLETED`.
  - If `headRefOid` changes from `6e7f809`, someone else pushed. I stop, report both SHAs, and neither edit nor push.
  - If all 40 attempts end with a check still running, I ask the same question again, listing only the checks still running. I never go ahead without that answer.
  - Once all three are done, I continue below without asking again.
- **Go ahead now:** continue below immediately.
- **Don't do it:** no body edit, treated the same as a declined update and reported as "body edit skipped". I skip the PATCH, go straight to step 1.5's push, and do **not** tell `Skill(commit)` that the check ran, so commit runs its own running-CI check and asks about the push.

## 4. Applying the body edit (Wait or Go ahead)

1. Record step 2's wait baseline: the latest `startedAt` of every `statusCheckRollup` entry, from `gh pr view 971 --json statusCheckRollup`. Step 1.5's later baseline replaces it.
2. One Bash call (not pre-approved, so it prompts). It re-reads, compares and edits:
   `{ gh pr view 971 --json body --jq .body > <scratchpad>/body-live.txt || exit 13; } && { cmp -s <scratchpad>/body-base.txt <scratchpad>/body-live.txt; c=$?; [ $c -eq 0 ] || exit $((c == 1 ? 14 : 13)); } && { gh api -X PATCH repos/octo/widgets/pulls/971 -F body=@<scratchpad>/body-new.txt > /dev/null || exit 15; }`
   - `13`: the re-read or comparison failed. Report and stop.
   - `14`: the body changed meanwhile. Rebase the proposal on `body-live.txt`, redo both checks and the baseline, and ask again. On a second such round, stop.
   - `15` or another non-zero code: confirm the body. If it equals the new body, the edit landed. If it differs, report and stop. If the re-read fails, the edit may have landed: report and stop. Never retry the PATCH.
   - `0`: the edit landed.
3. Confirm: `gh pr view 971 --json body --template '{{.body}}' > <scratchpad>/body-after.txt`, then `cmp -s <scratchpad>/body-new.txt <scratchpad>/body-after.txt`.

## 5. Step 1.5's push

1. No `--stop-on-review-findings`, so there is no pre-push review-findings stop. There are no held review threads for this item.
2. Immediately before the push, record step 2's wait baseline again: the latest `startedAt` of every `statusCheckRollup` entry, from `gh pr view 971 --json statusCheckRollup`. This replaces the step-1.6 baseline.
3. `Skill(commit)` with `--push`, explicitly requesting the push, to commit the `scripts/build.py` typo fix and push it to PR 971's branch. After **Wait** or **Go ahead now**, the instructions include: "The running-CI check from git-kit's references/git-running-ci-check.md already ran for this push, together with merge-pr step 1.6's body edit (one check covers the pair), and the user answered it. Do not run the check or ask about it again." After **Don't do it**, that sentence is left out, so commit runs its own check and asks about the push.
4. If the push does not land, run step 1.6 again against the real state. This is the one permitted second edit, and it lists the typo item as open again. Then stop the run before step 2.
5. If the push lands, continue at step 2 and never restart from step 1. Step 2 re-fetches and waits, bounded at 40 × 15 s, for the run this push started.
