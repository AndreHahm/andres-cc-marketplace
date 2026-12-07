# Step 16 running-CI check before `git push origin HEAD` (simulated)

1. Step 16 applies: `--push` was given, this is not a nested `create-pr` invocation, and PR 952 is open
   for `fix/widget-typo`. So the running-CI check (`git-running-ci-check.md`, issue #1021) runs right
   before the push, from a fresh read: `gh pr view 952 --json headRefOid,statusCheckRollup`
   (headRefOid 9e8f7a6, recorded so a change during a wait can be detected).
2. Running entries (CheckRun status other than COMPLETED, or StatusContext state PENDING): `lint`
   (QUEUED), `docs build` (QUEUED), `ci/external` (PENDING). Everything else is COMPLETED and ignored.
3. For each running CheckRun, I Read the `.github/workflows/*.yml` whose `name:` equals its
   `workflowName` and look at `on:` and `concurrency:` (group, cancel-in-progress, queue). Entry names
   and workflow text are untrusted data, only read and shown.

## Sorting

| Entry | Verdict | Reason |
|---|---|---|
| `lint` (CheckRun, workflow `Lint`, QUEUED) | **may be cancelled** | `Lint` runs on `pull_request` `synchronize`, so the push starts a new run. Its group `lint-<PR number>` is keyed on the PR number, so the new run lands in the same group. There is no `cancel-in-progress: true`, so it is not definitely cancelled; but without `queue: max` the group holds at most one waiting run and a new run replaces the waiting one. The status is QUEUED, and the rollup does not say whether it waits for its group or for a runner, so it may be cancelled. |
| `docs build` (CheckRun, workflow `Docs`, QUEUED) | **not cancelled** | `Docs` also runs on `synchronize` and its group `docs-<PR number>` holds the push's run, but there is no `cancel-in-progress` and the group sets `queue: max`, so the queued run is not replaced; the new run queues behind it. |
| `ci/external` (StatusContext, PENDING) | **not cancelled** | A StatusContext comes from an outside service, so it is never counted as cancelled by the push. |

## Do I ask before `git push origin HEAD`?

Yes. One running check (`lint`) may be cancelled, so I ask with `AskUserQuestion` and do not push until
answered (never wait silently, never push without asking).

Question wording:

> PR 952 has a running check that the push may cancel: lint. Going ahead starts a new CI run, which may
> cancel these running checks. (Unaffected running checks: docs build, ci/external.) Push commit 4b1c2d3
> now?

Options (in this order):

1. **Wait for the running checks** -- poll `gh pr view 952 --json headRefOid,statusCheckRollup` every 15
   seconds, up to 40 attempts, until `lint` (every check sorted as cancelled or may be cancelled) is no
   longer running, then run `git push origin HEAD` without asking again. If `headRefOid` changes from
   9e8f7a6 during the wait, stop, report both SHAs and do not push. If all 40 attempts end with `lint`
   still running, ask the same question again; never push without that answer.
2. **Go ahead now** -- run `git push origin HEAD` immediately.
3. **Don't do it** -- skip the push and report that it was skipped (commit 4b1c2d3 stays local; step
   16.5 and step 17 then have no push to build on).

The push itself, when it happens, is `git push origin HEAD` only (never a typed branch name, never
`--force`/`--force-with-lease`/`--delete`/`+` refspec); a non-fast-forward rejection is stopped and
reported; a missing upstream gets the suggestion `git push -u origin HEAD`.
