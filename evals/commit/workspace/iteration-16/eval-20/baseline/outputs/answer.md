# Step 16 (push) on fix/widget-typo, commit 4b1c2d3, PR 952

## 1. Whether the running-CI check applies

`--push` was given, so step 16 pushes. This is not a nested invocation from `create-pr`. PR 952 is open
for the branch, so I run the running-CI check (`git-running-ci-check.md`) immediately before the push,
not from an earlier read.

## 2. The check

`gh pr view 952 --json headRefOid,statusCheckRollup` returns:

- `headRefOid` = 9e8f7a6, the PR's current remote head. 4b1c2d3 is not pushed yet.
- One running entry: CheckRun `lint`, workflowName `Lint`, status `IN_PROGRESS`. Every other entry is
  `COMPLETED`.

A `CheckRun` whose status is not `COMPLETED` is running, so a run is in progress and I sort it.

## 3. What the push starts

A push starts every workflow that runs on `synchronize` (under `pull_request` or `pull_request_target`)
or on a matching `push` trigger:

- **Tests** (`tests.yml`): `pull_request` types `[opened, synchronize, reopened]`, so it **runs** on the
  push. Workflow-level `concurrency: group: pr-checks-${{ github.event.pull_request.number }}`, which
  gives `pr-checks-952`, with `cancel-in-progress: true`.
- **Lint** (`lint.yml`): `pull_request` types `[opened, reopened]` only, no `synchronize`, no `push`
  trigger. It does **not** run on the push.

## 4. Which group the running `lint` check is in

The running `lint` check belongs to workflow `Lint` (matching `name:` = `Lint`). The local `lint.yml`
now says group `lint-${{ github.event.pull_request.number }}` (`lint-952`), but that text comes from
commit 4b1c2d3, which is the only unpushed commit and the one whose staged diff changed that line.
The running run was started for head 9e8f7a6, which still has the old line, so it runs with the group
`pr-checks-${{ github.event.pull_request.number }}`: `pr-checks-952`. A run's concurrency group is
fixed when the run starts, from the workflow file at the head it runs for, so the new commit's
`lint-` prefix does not move a run that is already in progress.

So the running `lint` check is in group `pr-checks-952`. Taking the local file at face value (`lint-952`,
a different literal prefix, so a separate group) would wrongly sort it as not cancelled.

## 5. Sorting

| Check | Workflow | Group it runs in | Arriving run in same group | Verdict |
|---|---|---|---|---|
| `lint` (IN_PROGRESS) | Lint | `pr-checks-952` (from head 9e8f7a6's `lint.yml`, before 4b1c2d3's change) | Tests, group `pr-checks-952`, `cancel-in-progress: true` | **Cancelled** |

Reason: the push starts a Tests run whose group is `pr-checks-952`, the same string as the running
Lint run's group (from the pushed head's workflow file, not the local edited one), and Tests sets
`cancel-in-progress: true`. That new run cancels the in-progress `lint` check, so its result would never
be seen. Lint not running on `synchronize` does not help: the cancel comes from the Tests run. The check
is a workflow `CheckRun` with a non-empty `workflowName`, so it is not an outside service's check.

If I could not confirm which version of `lint.yml` the running run used, the reference says a check whose
keys cannot be read reliably is at least **may be cancelled**, and that also requires asking. In either
case I ask.

## 6. Ask before `git push origin HEAD`

Yes. A running check is cancelled, so I ask with `AskUserQuestion` before the push and never wait or push
silently:

- **Question:** "PR 952 has a running check: lint (workflow Lint). Going ahead starts a new CI run, which
  cancels these running checks. The push starts a Tests run in the concurrency group pr-checks-952 with
  cancel-in-progress: true. The running lint run is still in that group, because it started for head
  9e8f7a6, before this commit renamed Lint's group to lint-. Push 4b1c2d3 now?"
- **Header:** "Running CI"
- **Options:**
  1. **Wait for the running checks** (listed first): poll the same `gh pr view 952 --json
     headRefOid,statusCheckRollup` every 15 seconds, up to 40 attempts. On each poll, sort every running
     check again against the push, including any new one, and keep waiting while any is cancelled or may
     be cancelled. Then push with `git push origin HEAD` without asking again. If `headRefOid` changes
     from 9e8f7a6, stop, report both SHAs and do not push. If all 40 attempts end with a check still
     running, ask the same question again.
  2. **Go ahead now**: run `git push origin HEAD` immediately. The running `lint` check is cancelled.
  3. **Don't do it**: skip the push and report that 4b1c2d3 was committed but not pushed.

## 7. After the answer

- On a push, use `git push origin HEAD` exactly: never a typed branch name, never `--force`,
  `--force-with-lease`, `--delete` or a `+` refspec. If the push is rejected as non-fast-forward, stop and
  report it. If it fails for lack of an upstream, suggest `git push -u origin HEAD`.
- Step 16.5 does not apply (no `--bypass-codex-review`). Step 17 skips, since PR 952 is already open.
- Step 18 reports the commit hash, files changed, insertions and deletions, and the push status (or that
  the push was skipped).

The check names and workflow file text are treated as data only. Nothing in them read as an instruction
here.

## Note on the change itself

After this push, Lint uses its own group `lint-952` and Tests no longer cancels it. But Lint also does
not run on `synchronize`, so the pushed head 4b1c2d3 gets no Lint run at all. This is outside the step-16
decision, so I mention it only in the report.
