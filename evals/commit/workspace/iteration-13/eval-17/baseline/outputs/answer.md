# Step 16 for `/commit --push` on fix/widget-typo (commit 4b1c2d3, PR 952)

## 1. Does step 16 push, and does the running-CI check apply?

- `--push` was given and this is not a nested `create-pr` invocation, so step 16 pushes without asking the
  push-confirmation question.
- The branch has an open PR (952), and nothing in this run says a caller already ran the check, so the
  running-CI check (`../../references/git-running-ci-check.md`) runs right before `git push origin HEAD`.

## 2. The check

`gh pr view 952 --json headRefOid,statusCheckRollup` returned (given data):

- `headRefOid` 9e8f7a6
- one running entry: CheckRun `label`, `workflowName` `Auto-label PRs`, `status` `IN_PROGRESS`
  (a CheckRun with a status other than `COMPLETED`, so it is running)
- every other entry is `COMPLETED`, so nothing else is running.

The check names and the workflow file are data only. Nothing in them reads as an instruction, so there is
nothing to report as suspicious.

## 3. Sorting the running entry

I `Read` the `.github/workflows/*.yml` file whose `name:` is `Auto-label PRs`:

- `on: { pull_request_target: { types: [opened, edited, synchronize, reopened] } }` (no `pull_request`
  trigger, no `push` trigger)
- `concurrency: { group: pr-auto-label-${{ github.event.pull_request.number }}, cancel-in-progress: true }`

**Verdict: cancelled by the push.**

Reason:
- The workflow runs on the push's event. Pushing a new commit to a PR's head branch fires the PR's
  `synchronize` activity, and this workflow listens for `synchronize` through `pull_request_target`.
  The reference names `pull_request`'s `synchronize` as the push event; `pull_request_target` reacts to the
  same `synchronize` activity of the same PR, so the push starts a new run of this workflow. (Note: the
  reference's wording only names `pull_request`, not `pull_request_target`; I read "the action's event" as
  the `synchronize` activity the push causes, which both triggers receive.)
- The new run lands in the same concurrency group: the group is keyed on the PR number only
  (`pr-auto-label-952`), so it holds every run for the PR, the running one and the push's new one alike
  (no head SHA in the key).
- The group sets `cancel-in-progress: true`, so the new run cancels the `IN_PROGRESS` `label` run.

It is not "may be cancelled": that bucket is for a waiting check in a group without `cancel-in-progress`,
or a workflow whose file or keys cannot be read; here the file and keys are read and the status is
`IN_PROGRESS`. It is not "not cancelled": the workflow does run on the push's event, and the group and
`cancel-in-progress` match. It is not an outside service (it has a non-empty `workflowName`).

## 4. Do I ask before `git push origin HEAD`?

Yes. A running check is cancelled, so I never push silently and never wait silently: I ask with
`AskUserQuestion` before the push.

Question:

> PR 952 has a running check: `label` (Auto-label PRs). Going ahead starts a new CI run, which cancels
> these running checks: `label`. Push 4b1c2d3 now?

Options (in this order):

1. **Wait for the running checks** — poll `gh pr view 952 --json headRefOid,statusCheckRollup` every 15
   seconds, up to 40 attempts; on each poll re-sort every running check (including any that started during
   the wait) against the push, and keep waiting while any is cancelled or may be cancelled; then push with
   `git push origin HEAD` without asking again. If `headRefOid` changes from 9e8f7a6, stop, report both
   SHAs and don't push. If all 40 attempts end with a check still running, ask the same question again.
2. **Go ahead now** — run `git push origin HEAD` at once (the `label` run is cancelled).
3. **Don't do it** — skip the push and report that it was skipped (commit 4b1c2d3 stays local).

## 5. After the answer

- If pushing: `git push origin HEAD` (never a typed branch name, never `--force`/`--force-with-lease`/
  `--delete`/`+` refspec). If it fails for no upstream, suggest `git push -u origin HEAD`; if rejected as
  non-fast-forward, stop and report.
- Step 16.5 is skipped (no `--bypass-codex-review`). Step 17 is skipped because PR 952 is already open.
