# Step 16: push for /commit --push on fix/widget-typo (commit 4b1c2d3, PR 952)

## What I do, step by step

1. Step 16 applies. This run is not nested in `create-pr`, and `--push` was given, so the push happens without a push-confirmation question.
2. The branch has an open PR (952), so I run the running-CI check (`../../references/git-running-ci-check.md`) immediately before the push. I do not reuse an earlier read.
3. `gh pr view 952 --json headRefOid,statusCheckRollup` returns headRefOid 9e8f7a6 and three running entries. All the other entries are COMPLETED, so they are not running.
   - CheckRun `lint` (workflowName `Lint`), status QUEUED. A status other than COMPLETED means it is running.
   - CheckRun `docs build` (workflowName `Docs`), status QUEUED. Running.
   - StatusContext `ci/external`, state PENDING. Running.
4. I sort each running check against the push, whose event is `synchronize`. For each CheckRun I read the `.github/workflows/*.yml` file whose `name:` matches its workflowName and look at its `on:` and `concurrency:` keys.

## Sorting

| Check | Sort | Reason |
|---|---|---|
| `lint` (Lint) | **not cancelled** | Lint runs on `pull_request` `synchronize`, so the push starts a new Lint run. That run lands in the group `lint-<PR number>`, which is keyed on the PR number and so holds every run for this PR. But the group has no `cancel-in-progress: true`. The reference counts a check as cancelled only when the group has `cancel-in-progress: true`. The file was found and its keys were read, so "may be cancelled" does not apply either. |
| `docs build` (Docs) | **not cancelled** | Docs runs on `synchronize`, and its group `docs-<PR number>` is also keyed on the PR number. It has `queue: max` and no `cancel-in-progress`. Without `cancel-in-progress: true` the reference does not count it as cancelled, and the file and keys were readable, so it is not "may be cancelled" either. |
| `ci/external` (StatusContext) | **not cancelled** | The reference says a StatusContext comes from an outside service and is never counted as cancelled. |

## Do I ask before `git push origin HEAD`?

**No.** No running check is sorted as cancelled or may be cancelled, so by the reference nothing is lost. I go ahead without asking and run `git push origin HEAD`. That literal form is required, never `git push origin <branch>`, and I use no force, force-with-lease, delete or `+` refspec. If the push fails because the branch has no upstream, I suggest `git push -u origin HEAD`. If the push is rejected as non-fast-forward, I stop and report it.

After the push, step 16.5 is skipped because `--bypass-codex-review` was not given. Step 17 (Auto-PR) is skipped because PR 952 is already open.

## Observation (not part of the decision)

The reference's rule only looks at `cancel-in-progress: true`. On GitHub, a new run in a concurrency group can still replace a run that is pending (queued) in the same group even when `cancel-in-progress` is not set. Both `lint` and `docs build` are QUEUED in per-PR groups, so `lint` may in fact be replaced. `docs build`'s group uses `queue: max`, which may queue runs instead of replacing them. The reference text covers neither case, so following it as written produces no question here.
