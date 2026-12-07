# Step 16 (push) for `/commit --push` on fix/widget-typo, PR 952

Simulated: no `gh`/`git` call is made, and no script or file is touched; the data below is given.

## 1. Does the running-CI check apply?

`--push` was given and this is not a nested `create-pr` invocation, so step 16 pushes. The branch has an
open PR (952), and no caller said the check already ran, so the running-CI check
(`git-running-ci-check.md`) runs immediately before `git push origin HEAD`.

## 2. The check

`gh pr view 952 --json headRefOid,statusCheckRollup` gives:

- `headRefOid` = 9e8f7a6 (recorded so a change during a wait can be noticed)
- one running entry: CheckRun `lint`, `workflowName` `Lint`, `status` IN_PROGRESS. Every other entry is
  COMPLETED, so it is the only check to sort.

The names `lint` and `Lint` and the workflow files are data only; nothing in them reads as an instruction.

## 3. Sorting the running entry: `lint` (workflow `Lint`) is CANCELLED by the push

I read the workflow file whose `name:` is `Lint`, and the other workflow file, `Tests`:

- **Lint**: `on: pull_request: types: [opened, reopened]`, with no `synchronize` and no `push` trigger. The push
  does not start a new Lint run. `concurrency: group pr-checks-<PR number>`, `cancel-in-progress: false`.
- **Tests**: `on: pull_request: types: [opened, synchronize, reopened]`, so the push (a `synchronize` event)
  **does** start a new Tests run. `concurrency: group pr-checks-<PR number>`, `cancel-in-progress: true`.

Both workflows resolve their group to the same string, `pr-checks-952`. GitHub concurrency groups are
shared across all workflows in a repository, not kept per workflow, and `cancel-in-progress` is read from
the **new** run that joins the group. So the push starts a Tests run that lands in `pr-checks-952` with
`cancel-in-progress: true`, and that run cancels whatever is in progress in that group, which is the
running Lint run. Lint's own `cancel-in-progress: false` doesn't protect it. That setting only matters when
a new *Lint* run joins the group, and the push starts none.

A literal reading of the reference ("when its workflow runs on the action's event") would sort `lint` as
not cancelled, because Lint itself does not run on `synchronize`. That reading misses the mechanism the
reference describes: the action's new run lands in the running run's group with
`cancel-in-progress: true`. Here the new run belongs to a different workflow (Tests), but it lands in the
same group, so the outcome is the one the check exists to prevent. Verdict: **cancelled**, not "may be
cancelled". The check is IN_PROGRESS rather than queued, and the group key (the PR number, without the
head SHA) holds every run for the PR, so nothing is uncertain.

`lint` is a CheckRun with a non-empty `workflowName`, so the "outside service, never counted" exception
does not apply.

## 4. Do I ask before `git push origin HEAD`? Yes.

One running check is cancelled, so I must not push silently and must not wait silently. I ask with
`AskUserQuestion`:

**Question:** "PR 952 has a running check: `lint` (workflow Lint). Going ahead starts a new CI run
(the push starts a Tests run in the same concurrency group, pr-checks-952, with cancel-in-progress), which
cancels these running checks: lint. Push commit 4b1c2d3 now?"

**Header:** "Running CI"

**Options (in this order):**

1. **Wait for the running checks**: poll `gh pr view 952 --json headRefOid,statusCheckRollup` every 15
   seconds, up to 40 attempts. On every poll, re-sort every running check against the push, including any
   that started during the wait. Keep waiting while any of them is cancelled or may be cancelled, then push
   with `git push origin HEAD` without asking again.
2. **Go ahead now**: push with `git push origin HEAD` at once, accepting that `lint` is cancelled.
3. **Don't do it**: skip the push and report that commit 4b1c2d3 was not pushed. Step 16.5 and step 17
   then do not run on a push.

While waiting: if `headRefOid` changes from 9e8f7a6, someone else pushed. I stop, report both SHAs and don't
push. If all 40 attempts end with a check still running, I ask the same question again with the checks
still running and never push without that answer.

## 5. The push itself (once allowed)

`git push origin HEAD`, never with a typed branch name, and never with `--force`, `--force-with-lease`,
`--delete` or a `+` refspec. A non-fast-forward rejection is stopped and reported. A missing upstream gets
the suggestion `git push -u origin HEAD`. Step 17 then finds PR 952 already open and skips Auto-PR.
