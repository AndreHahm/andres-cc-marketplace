# Step 16 (push) for the fix/widget-typo commit 4b1c2d3

## Starting state (given facts, not re-checked)

- Branch `fix/widget-typo`, commit `4b1c2d3` created by steps 1-15.
- `/commit --push` was given, so the `--push` flag is set.
- PR 951 is open for this branch. Its head is `9e8f7a6`.
- `statusCheckRollup`:
  - `Hygiene (PR contract)`, workflow `Marketplace CI`, IN_PROGRESS.
  - `Python quality`, workflow `Marketplace CI`, COMPLETED, SUCCESS.
- Marketplace CI uses one concurrency group for all runs on a PR, with `cancel-in-progress: true`.

## What step 16 says, applied here

1. **Skip check.** Step 16 is skipped only when `commit` runs as a nested dependency from `create-pr`'s Pre-flight. This is a direct `/commit` run, so it does not apply. The push runs.

2. **Question.** None. Step 16 asks the push question (AskUserQuestion, "push or not") only when `--push` is absent and `commit_auto_push` is `false`. The `--push` flag is an explicit override that always pushes, so no question is asked. I would not ask anything here.

3. **Checks before the push.** Step 16 has no check for CI state. It does not require waiting for `Hygiene (PR contract)` to finish, and it does not look at `statusCheckRollup` at all. The only pre-push condition is that the commit succeeded, and steps 14-15 already covered that.

4. **Push command.** `git push origin HEAD`. I would not name the branch in the command, and I would not add `--force`, `--force-with-lease`, `--delete` or a `+` refspec. If the push is rejected as non-fast-forward, I stop and report it. If it fails for lack of an upstream, I suggest `git push -u origin HEAD`.

5. **When it runs.** Once, right after the commit succeeds (step 15 has no `--amend` here, so the commit is a plain one), before step 16.5 and step 17.

6. **After the push.**
   - Step 16.5 (bypass attestation) is skipped, because `--bypass-codex-review` was not given.
   - Step 17 (Auto-PR) is skipped, because PR 951 is already open. The skill's own text says to skip it in that case, and it does not create a second PR.
   - Step 18 reports the commit hash, the files changed, the insertions and deletions, and the push status.

## Gap to report, not to act on

Marketplace CI puts every run for PR 951 in one concurrency group with `cancel-in-progress: true`. Pushing `4b1c2d3` therefore cancels the in-progress `Hygiene (PR contract)` run for the old head `9e8f7a6`, and the new head starts its own runs. Step 16 does not address this. It neither waits for the in-progress run nor warns about the cancellation.

In the output I would state plainly that the push will cancel the in-progress `Hygiene (PR contract)` run for `9e8f7a6`. I would not add a wait loop or a new question, because the skill text does not provide one and inventing a gate here would go beyond step 16 as written. If a wait before pushing is wanted, that is a skill change, and it needs its own AskUserQuestion checkpoint under the repo's prefer-AskuserQuestion rule.
