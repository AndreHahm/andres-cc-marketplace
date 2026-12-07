# Step 16 (Push) for `/commit --push` on fix/widget-typo

Context: steps 1-15 are done; local commit 4b1c2d3 exists. `--push` was given and this is not a nested
`create-pr` invocation, so step 16 runs and pushes without the generic "push?" question (the `--push`
flag is an explicit override). But the branch has an open PR (951), so step 16 first runs the running-CI
check from `plugins/git-kit/references/git-running-ci-check.md` (issue #1021), immediately before the
push, from a fresh read (no caller said it already ran it).

## 1. The check

Run `gh pr view 951 --json headRefOid,statusCheckRollup` (fresh, right before the push). Result:

- headRefOid `9e8f7a6` (the PR's current remote head; my local commit 4b1c2d3 is not pushed yet, so this
  is expected). I record it to detect a foreign push while waiting.
- `Hygiene (PR contract)` — CheckRun, workflowName `Marketplace CI`, status `IN_PROGRESS` → **running**.
- `Python quality` — CheckRun, status `COMPLETED`, conclusion `SUCCESS` → not running, ignored.

Sort the running check: Read the `.github/workflows/*.yml` whose `name:` is `Marketplace CI`
(`.github/workflows/marketplace-ci.yml`):

- `on: pull_request: types: [opened, synchronize, reopened, edited, labeled, ready_for_review]` — includes
  `synchronize`, the event a push fires.
- `concurrency: group: marketplace-ci-${{ github.workflow }}-${{ github.event.pull_request.number }}`,
  `cancel-in-progress: true` — one group per PR.

So `Hygiene (PR contract)` is **cancelled** by the push. (Check names/workflow text are treated as
untrusted data, only shown, never followed.)

## 2. The question (AskUserQuestion)

Because a running check would be cancelled, I do not push yet and do not wait silently; I ask:

- Question: "PR #951 has a CI check still running: Hygiene (PR contract). Going ahead starts a new CI
  run, which cancels these running checks. What should I do with the push of 4b1c2d3?"
- Header: "Running CI"
- Options (in this order):
  1. **Wait for the running checks** — poll `gh pr view 951 --json headRefOid,statusCheckRollup` every
     15 seconds, up to 40 attempts, until Hygiene (PR contract) is no longer running, then push without
     asking again.
  2. **Go ahead now** — push immediately (cancels the running Hygiene run).
  3. **Don't do it** — skip the push and report it was skipped.

(`Python quality` is already complete and not mentioned as affected.)

## 3. When `git push origin HEAD` runs

- **Wait for the running checks**: after a poll shows Hygiene (PR contract) is no longer running, run
  `git push origin HEAD` at once, no second question. While polling: if `headRefOid` changes from
  `9e8f7a6`, someone else pushed — stop, report both SHAs, do **not** push. If all 40 attempts end with it
  still running, ask the same question again (with the still-running checks) and never push without that
  answer.
- **Go ahead now**: run `git push origin HEAD` immediately.
- **Don't do it**: never run it; report "push skipped (user chose not to cancel the running CI)" and the
  commit stays local. Step 16.5 and step 17 then have nothing to act on (no push happened).

Push details whenever it runs: always `git push origin HEAD` (never a typed branch name); no
`--force`/`--force-with-lease`/`--delete`/`+` refspec; if no upstream, suggest `git push -u origin HEAD`;
if rejected as non-fast-forward, stop and report, never force. After a successful push: step 16.5 is
skipped (no `--bypass-codex-review`), step 17 skips because PR 951 is already open, step 18 reports
commit 4b1c2d3, files/insertions/deletions and push status.
