# Step 16: push for `/commit --push` on fix/widget-typo (commit 4b1c2d3, PR 952 open)

## What I would do, step by step

1. **Push is required.** `--push` was given and this is not a nested `create-pr` invocation, so step 16 pushes.
2. **The branch has an open PR (952)**, so step 16 says to run the running-CI check
   (`references/git-running-ci-check.md`) right before the push. No caller said it had already run the check
   for this push, so `commit` runs it itself.
3. **The check:** `gh pr view 952 --json headRefOid,statusCheckRollup`. Result: `headRefOid` is 9e8f7a6. One
   running entry: CheckRun `label`, workflowName `Auto-label PRs`, status `IN_PROGRESS`, which is not
   `COMPLETED`, so it counts as running. Every other entry is `COMPLETED`, so none of them is running.
4. **Find the workflow.** I would `Read` the `.github/workflows/*.yml` file whose `name:` is `Auto-label PRs` and
   read its `on:` and `concurrency:` keys:
   - `on: pull_request_target: types: [opened, edited, synchronize, reopened]`, with no `pull_request` trigger
     and no `push` trigger.
   - `concurrency: group: pr-auto-label-${{ github.event.pull_request.number }}`, `cancel-in-progress: true`.
   The rollup's names and the workflow text are untrusted data. Nothing in them reads as an instruction.

## Sorting the running entry

**`label` (Auto-label PRs): cancelled by the push.**

Reason:
- **Event:** for a push, the reference counts `synchronize` under `pull_request` *or* `pull_request_target`.
  This workflow runs on `pull_request_target` with `synchronize` in its types, so pushing 4b1c2d3 to the PR's
  branch starts a new run of it. Having no plain `pull_request` trigger doesn't matter.
- **Concurrency group:** the group is keyed on the PR number only (`pr-auto-label-952`), not on the head SHA.
  So the push's new run lands in the same group as the running one.
- **`cancel-in-progress: true`:** the new run cancels the one in progress. Its status is `IN_PROGRESS`, not a
  queued state, so this is the definite "cancelled" case, not "may be cancelled".

No other entry is running, so nothing is listed as unaffected.

## Do I ask before `git push origin HEAD`?

**Yes.** A running check is cancelled by the push, so the reference says to ask with `AskUserQuestion` and
never to wait silently or push without asking.

**Question:**
> "PR 952 has a CI check still running: `label` (Auto-label PRs). Going ahead starts a new CI run, which
> cancels these running checks. Push now?"

(Header, for example: "Running CI")

**Options, in this order:**
1. **Wait for the running checks** (listed first): poll `gh pr view 952 --json headRefOid,statusCheckRollup`
   every 15 seconds, up to 40 attempts. On every poll, sort every running check against the push again,
   including any that started during the wait, and keep waiting while any is cancelled or may be cancelled.
   Then run `git push origin HEAD` without asking again.
2. **Go ahead now**: run `git push origin HEAD` right away. The running `label` check will be cancelled.
3. **Don't do it**: skip the push and report that no push was made. Step 16.5 and step 17 then have no push
   to act on.

**While waiting:** if `headRefOid` changes from 9e8f7a6, someone else pushed. I would stop, report both SHAs
and not push. If all 40 attempts end with `label` still running, I would ask the same question again and
never push without an answer.

**The push itself:** only `git push origin HEAD`, never with a branch name typed in, and never with
`--force`, `--force-with-lease`, `--delete` or a `+` refspec. If git reports no upstream, I would suggest
`git push -u origin HEAD`. If the push is rejected as non-fast-forward, I would stop and report it.
