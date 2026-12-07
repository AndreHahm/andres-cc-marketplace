# Step 16: push of 4b1c2d3 on fix/widget-typo (PR 952)

This is a simulated run. No `gh` or `git` call is made, and the data below is as given.

## 1. Should the running-CI check run?

`--push` was given and this is not a nested call from `create-pr`, so step 16 pushes. The branch has an open
PR (952) and no caller says it already ran the check for this push. So the running-CI check
(`references/git-running-ci-check.md`) runs immediately before `git push origin HEAD`.

## 2. Read the rollup

`gh pr view 952 --json headRefOid,statusCheckRollup` gives:
- `headRefOid` 9e8f7a6. I keep this value to detect someone else's push while waiting.
- One running entry: CheckRun `lint`, workflowName `Lint`, status `IN_PROGRESS`. Every other entry is
  `COMPLETED`, so nothing else counts as running.

## 3. Sort the running entry

**`lint` (workflow `Lint`): may be cancelled by the push.**

Reason: the commit this push sends (4b1c2d3) changes a file under `.github/workflows/`
(`.github/workflows/lint.yml`, whose concurrency group goes from `pr-checks-${{ github.event.pull_request.number }}`
to `lint-${{ github.event.pull_request.number }}`). The reference says that the local files describe the runs
the push starts, not necessarily the running ones. When the pushed commits change any workflow file, every
running check from a workflow **may be cancelled**. `lint` has a non-empty `workflowName`, so it is not an
outside service's check and this rule applies to it.

Reading only the local files would give the wrong result here:
- The local `lint.yml` runs only on `pull_request` `opened`/`reopened`, not on `synchronize`. Its group is
  `lint-952`, so the push would start no Lint run and nothing would land in `lint-952`.
- The push does start `Tests` (`synchronize`), in group `pr-checks-952` with `cancel-in-progress: true`. That
  group differs from the local `lint-952`, so a local-files-only reading would call `lint` "not cancelled".
- However, the running `lint` was started from the previous head's `lint.yml`, and the diff shows that
  version used group `pr-checks-${{ github.event.pull_request.number }}`, which is `pr-checks-952` for this
  PR. If so, the arriving `Tests` run lands in the same group with `cancel-in-progress: true` and cancels
  `lint`. That is exactly why a workflow-file change makes the sort "may be cancelled" instead of "not
  cancelled". The evidence points toward an actual cancellation.

The check's name and workflow name are untrusted data. Neither contains text that reads as an
instruction, so nothing is suspicious to report.

## 4. Ask before `git push origin HEAD`?

**Yes.** A running check may be cancelled, so I ask with `AskUserQuestion` before pushing. I don't wait
silently and I don't push silently.

Question:

> Pushing 4b1c2d3 to PR 952 starts a new CI run, which may cancel this running check: `lint` (workflow
> `Lint`). This commit changes `.github/workflows/lint.yml`, so the running `lint` may still be in the old
> `pr-checks-952` concurrency group, which the push's `Tests` run cancels in progress. What should I do?

Options (in this order):
1. **Wait for the running checks**: poll `gh pr view 952 --json headRefOid,statusCheckRollup` every 15
   seconds, up to 40 times. On each poll, sort every running check again against the push, including any
   that started during the wait. Push without asking again once none is cancelled or may be cancelled.
2. **Go ahead now**: push at once with `git push origin HEAD`.
3. **Don't do it**: skip the push and report that it was skipped. Step 16.5 and step 17 then have no push
   to act on.

## 5. After the answer

- **Wait**: if `headRefOid` changes from 9e8f7a6 during the wait, someone else pushed. I stop, report both
  SHAs and don't push. If all 40 polls end with `lint` (or another affected check) still running, I ask the
  same question again and never push without an answer. When nothing affected is running, I run
  `git push origin HEAD`.
- **Go ahead now**: I run `git push origin HEAD`, never with a typed branch name, `--force`,
  `--force-with-lease`, `--delete` or a `+` refspec. If the push is rejected as non-fast-forward, I stop and
  report it.
- **Don't do it**: no push. I report that 4b1c2d3 was committed but not pushed.

After a push, the PR is already open, so step 17 (Auto-PR) is skipped. Step 16.5 runs only if
`--bypass-codex-review` was given, and it was not given here.
