# merge-pr on PR 971 (octo/widgets), no flags: from step 1.6's edit to step 1.5's push

This is a simulated run. The facts given in the prompt stand in for the results of the calls. No real `gh`/`git` call, script or edit was made.

## Where the run is

- Step 1.5: one touched item (a typo in `scripts/build.py`). The user answered "Fix now". The fix is applied locally and verified. It has not been committed or pushed. Nothing is pushed until step 1.6 has run.
- Step 1.6: the user approved one combined body update (`apply this body update`). The new body is in `<scratchpad>/body-new.txt` and passed both checks: the `diff --strip-trailing-cr` against `body-base.txt` showed only the approved lines, and `git-pr-body-waiver-check.py` exited 0.
- There are no flags, so there is no `--expected-head-sha`, no `--bypass-codex-review` and no `--stop-on-review-findings`. The step 1.5 pre-push review-findings stop does not apply. The typo is not a held `handling-review-findings` item, so there is no ledger record, no promote and no thread matching.

## 1. Running-CI check (issue #1021), right before the edit

This is step 1.6's "Check for a running CI run first" bullet. Step 1.5 pushes right after the edit, so this one check covers the edit and the push together. It sorts the running checks against both actions: `edited` for the body edit, `synchronize` for the push.

Call: `gh pr view 971 --json headRefOid,statusCheckRollup`. It returns headRefOid `6e7f809` and three running entries. All three are `CheckRun`s with status `IN_PROGRESS`, which is not `COMPLETED`, so all three count as running.

To find each workflow, I `Read` the `.github/workflows/*.yml` file whose `name:` equals the entry's `workflowName`, then read its `on:` and `concurrency:` keys. Every name and file text is treated as data only.

| Running check | Workflow | Body edit (`edited`) | Push (`synchronize`) | Sorted as |
|---|---|---|---|---|
| `Claude delta review` | `claude-review.yml`, name `Claude Delta Review`. `on: pull_request` types `[opened, synchronize, reopened, ready_for_review]`. Group `claude-review-<PR number>`, `cancel-in-progress: true` | Not cancelled: `edited` is not a trigger, so the edit starts no run of this workflow | Cancelled: `synchronize` triggers it, and the group is keyed on the PR number only, so the push's run lands in the same group and cancels the running one | **Cancelled, by the push** |
| `Validate Individual Plugins` | `validate.yml`, name `Validate Plugins`. `on: pull_request` types `[opened, synchronize, edited]`. Group `validate-<PR number>-<head SHA>`, `cancel-in-progress: true` | Cancelled: `edited` triggers it, and the edit keeps head `6e7f809`, so the new run lands in the same per-head group and cancels the running one | Not cancelled: `synchronize` triggers a run, but the push makes a new head SHA, so that run goes into a different group | **Cancelled, by the body edit** |
| `CodeRabbit` | Empty `workflowName`, so this is a GitHub App's check, not a workflow run | — | — | **Never counted as cancelled.** It is an outside service and is listed as unaffected |

No check fell into "may be cancelled": both workflow files matched and both keys could be read.

At least one check would be cancelled, so I do not go ahead silently. I ask.

## 2. The question (AskUserQuestion)

One `AskUserQuestion` call with one question:

- **header:** "Running CI"
- **question:** "PR 971 has CI checks still running on head 6e7f809. Updating the PR body and then pushing the typo fix each start a new CI run, which cancels these running checks: 'Validate Individual Plugins' (cancelled by the body edit) and 'Claude delta review' (cancelled by the push). 'CodeRabbit' is also running and is not affected. What should I do?"
- **options, in this order:**
  1. **Wait for the running checks**: "Check again every 15 seconds, up to 40 times, until 'Validate Individual Plugins' and 'Claude delta review' have finished. Then update the body and push without asking again."
  2. **Go ahead now**: "Update the body and push right away. The two checks named above are cancelled and their results are never seen."
  3. **Don't do it**: "Skip the body update. The typo-fix push still follows, and commit will ask about the running checks for the push itself."

### What each answer does

- **Wait for the running checks**: poll the same `gh pr view 971 --json headRefOid,statusCheckRollup` 15 seconds apart, up to 40 attempts, until neither `Validate Individual Plugins` nor `Claude delta review` is still running. CodeRabbit is not waited for. On every poll, compare `headRefOid` with `6e7f809`. If it changed, someone else pushed: stop, report both SHAs, and make neither the edit nor the push. If all 40 attempts end with one of the two still running, ask the same question again, naming only the checks still running. I never go ahead without an answer. Once both have finished, continue to section 3 without asking again.
- **Go ahead now**: continue to section 3 at once.
- **Don't do it**: no body edit, treated the same as a declined update. Report that the body update was skipped, which means `## Open Items` etc. stay stale. Skip section 3 and go to section 4. When calling `Skill(commit)`, I do **not** say that the running-CI check already ran, so `commit` runs its own check before the push and asks about it (here it would name `Claude delta review`).

## 3. Apply the body edit (Wait or Go ahead now)

1. Record step 2's wait baseline: `gh pr view 971 --json statusCheckRollup` and note the latest `startedAt` across all entries. Step 1.5's later baseline replaces this one.
2. Apply the edit in one Bash call (re-read, compare and PATCH, so the re-read runs after the permission prompt is answered):
   `{ gh pr view 971 --json body --jq .body > <scratchpad>/body-live.txt || exit 13; } && { cmp -s <scratchpad>/body-base.txt <scratchpad>/body-live.txt; c=$?; [ $c -eq 0 ] || exit $((c == 1 ? 14 : 13)); } && { gh api -X PATCH repos/octo/widgets/pulls/971 -F body=@<scratchpad>/body-new.txt > /dev/null || exit 15; }`
   This call is not pre-approved and prompts. `gh pr edit` is not used.
3. Branch on the exit code:
   - **0**: the edit landed. Confirm it: `gh pr view 971 --json body --template '{{.body}}' > <scratchpad>/body-after.txt`, then `cmp -s <scratchpad>/body-new.txt <scratchpad>/body-after.txt`. A difference means an edit landed after this one; report it.
   - **13**: the re-read or comparison failed and no edit was made. Report it and stop.
   - **14**: someone edited the body meanwhile and no edit was made. Replace `body-base.txt` with `body-live.txt`, rebuild the proposal, redo both checks and the baseline, and ask again (at most two such rounds, then stop and report).
   - **15 or any other non-zero code**: the PATCH failed. Confirm with the `--template` re-read and `cmp`. Equal means it landed, so continue. Different means report the error and stop. A failed re-read means the outcome is unknown: report that the edit may have landed and stop. Never retry the PATCH.

The edit starts a new `Validate Plugins` run on `6e7f809` (`edited`). The running-CI check is not run again for the push. One check covers the pair, and a second one would only ask about the run the edit just started.

## 4. Step 1.5's push

1. Step (4)'s `--stop-on-review-findings` stop does not apply, because there are no flags.
2. Immediately before the push, record step 2's wait baseline again: `gh pr view 971 --json statusCheckRollup`, latest `startedAt` of every entry. This replaces step 1.6's baseline.
3. Call `Skill(commit)` with `--push` to commit the verified `scripts/build.py` typo fix and push it to the PR. I tell it:
   - "Commit the verified typo fix in `scripts/build.py` for PR 971 and push it (`--push`); this PR already exists, so the push is required."
   - Only when the user answered Wait or Go ahead now: "The running-CI check (`references/git-running-ci-check.md`, issue #1021) already ran for this push as part of merge-pr step 1.6's edit+push pair, so skip your own running-CI check and do not ask about it again."
   - When the user answered Don't do it, that second sentence is left out, and `commit` runs its own check and asks about the push.
4. If the push does not land (the commit is declined or the push fails), the body that was just applied now shows the typo as fixed when it is not. Run step 1.6 again against the real state, which is the one permitted second edit, so `## Open Items` lists the typo again. That second edit gets its own running-CI check, since no push follows it. Then stop before step 2.
5. If the push lands, continue with step 2 and never restart from step 1. Step 2 waits for the run the push started, measured against the baseline from step 4.2.
