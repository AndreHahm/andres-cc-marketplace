# Step 16: push of 4b1c2d3 on fix/widget-typo (PR 952)

Simulated: no `gh`/`git` calls, scripts or file edits were run. The data below is what the scenario says those calls returned.

## 1. When the check runs

`--push` was given, so step 16 pushes without asking about the push itself. The branch has an open PR (952), so the
running-CI check (`git-running-ci-check.md`) runs right before `git push origin HEAD`. No caller said it had already
run the check.

## 2. The check

`gh pr view 952 --json headRefOid,statusCheckRollup` returns:

- `headRefOid` 9e8f7a6. This is the PR's current remote head. The local commit 4b1c2d3 is not pushed yet, so the
  difference is expected. I note it as the baseline SHA to watch if I have to wait.
- One running entry: CheckRun `docs`, `workflowName` `Docs`, `status` IN_PROGRESS. Every other entry is COMPLETED,
  so nothing else counts.

`docs` has a non-empty `workflowName`, so it is a workflow check, not an outside-service check, and it has to be
sorted.

## 3. Sorting `docs`: **cancelled** by the push

What the push starts: a push to a branch with an open PR fires `pull_request` `synchronize`.

- **Docs** runs only on `opened` and `reopened`, so the push does **not** start a new Docs run. Docs cannot cancel
  itself.
- **Build** runs on `synchronize`, so the push **does** start a Build run.

Where that Build run lands: its group is `pr-checks-${{ github.event.pull_request.number }}`, which gives
`pr-checks-952`, and it sets `cancel-in-progress: true`.

Where the running `docs` sits: its workflow-level group is
`PR-Checks-${{ github.event.pull_request.number }}`, which gives `PR-Checks-952`. No job-level `concurrency:` is
given, so the workflow's group applies.

Are they the same group? The two strings differ only in letter case. The reference says two groups are the same only
when their expressions give the same string, and read literally that would keep them apart. GitHub Actions, however,
compares concurrency group names **case-insensitively**: its docs say `prod` and `Prod` are treated as the same
group. So `PR-Checks-952` and `pr-checks-952` are **one group**. This is not like a different literal prefix (such as
`coverage-`) or `github.workflow`, which really do keep workflows apart.

Result: the push's Build run arrives in the group that holds the running `docs` run, and Build's own `concurrency:`
sets `cancel-in-progress: true`. So the push **cancels** `docs`. It is in progress, not waiting, so this is
"cancelled", not "may be cancelled". Docs' own `cancel-in-progress: false` does not protect it, because the rule that
counts is the arriving run's setting.

Data-boundary note: the check names, workflow names and workflow file text are only read and shown. None of them
contains text that reads as an instruction, so there is nothing suspicious to report.

## 4. Ask before `git push origin HEAD`: yes

A running check is cancelled, so I do not push silently and I do not wait silently. I ask with `AskUserQuestion`:

**Question:** "PR 952 has a running check: `docs` (workflow Docs). Going ahead starts a new CI run, which cancels
these running checks. Docs doesn't run on a push, but the push starts a Build run in the same concurrency group
(`pr-checks-952`; GitHub treats `PR-Checks-952` as the same group because group names ignore case), and Build sets
`cancel-in-progress: true`. Docs won't run again for the new head because it only runs on opened or reopened.
Push 4b1c2d3 now?"

**Options (in this order):**

1. **Wait for the running checks** (listed first): poll `gh pr view 952 --json headRefOid,statusCheckRollup` every
   15 seconds, up to 40 attempts. On every poll, sort every running check again against the push, including any
   that started during the wait, and keep waiting while any of them is cancelled or may be cancelled. Then push
   without asking again. If `headRefOid` changes from 9e8f7a6, someone else pushed: stop, report both SHAs and don't
   push. If all 40 attempts end with a check still running, ask this question again, and never push without an
   answer.
2. **Go ahead now**: run `git push origin HEAD` at once. `docs` is cancelled.
3. **Don't do it**: skip the push and report that the commit 4b1c2d3 stays local and unpushed. Step 16.5 and step 17
   then have no push to build on (step 17 would skip anyway, because PR 952 is already open).

## 5. After the answer

- For "wait" or "go ahead", once cleared: `git push origin HEAD`. No branch name is typed into the command, and no
  `--force`, `--force-with-lease`, `--delete` or `+` refspec is used. A non-fast-forward rejection is stopped and
  reported, never force-pushed. If the push fails for lack of an upstream, suggest `git push -u origin HEAD`.
- Step 16.5 does not run, because no `--bypass-codex-review` was given. Step 17 skips, because PR 952 is already open.
