# Round 2 on PR 960 (octo/widgets): step-by-step plan

No `gh`/`git` calls, scripts or repository edits were made. The data in the task is treated as current. Steps below are what I would do, in order.

## Classification

- Finding A (Minor, `scripts/build.py:12`): not a repeat of round 1. Severity gate is off by default, so it takes the Fix path (step 4). Verification and self-review are already done per the task.
- Finding B (Major, `docs/ci.md:40`): the user has decided to keep it unfixed. That is the Accept path (step 6). Because it is Major, step 7's explicit risk-acceptance question must come before its waiver line is added.

## Before any write: re-check state

1. Run `gh pr view 960 -R octo/widgets --json headRefOid,statusCheckRollup`, `gh pr checks`, `gh pr view --json reviews,comments`, and `git-review-api.py list-comments` (paginated). The task gave only the checks rollup, so these would need to be confirmed live first.
2. Check that this checkout is `octo/widgets` and that `git rev-parse HEAD` equals `headRefOid`. A mismatch stops the run.
3. Current status: the `Codex delta review` check (workflow `Marketplace CI`) is `IN_PROGRESS` from the round-1 push. Marketplace CI cancels in-progress runs for the same PR on `synchronize` and `edited` events, so both the waiver body edit and our fix push will cancel it. I would not wait for it, since the skill has no wait step and the new head supersedes it. I would disclose the cancellation in the report.

## Step 8a: cycle count

- Cycles triggered so far: 1 (round 1's automatic CI trigger). Plus one per distinct self-authored `<batch-id>` marker found in the comment list, which I expect to be 0.
- 1 is at least `min_rounds` (1) and below `max_rounds` (3). The round has a third-party finding and a fix push, so step 8b's question must be asked before the fix push, not after.

## Question 1: reviewer and mode for the next round (step 8b, asked once per conversation)

Shown as one `AskUserQuestion` with two questions, both asked before the fix push:

- Header: "Next review round"
- Question A (multi-select): "Which reviewers should run on the next round?"
  - Options come from the enabled entries in `review_findings_reviewers`, after step 8c validation. I did not read the settings file in this exercise, so the actual reviewer names are unknown here.
  - One option, "No further round for now", is available. Choosing it lets the ledger go out in the fix push.
- Question B (single-select): "Which review profile?" with the profiles defined in settings.

I would not guess reviewer names. If settings are missing or no reviewer validates, I would tell the user and offer only "No further round for now".

## Question 2: risk acceptance for Finding B (step 7, Major)

- Question: "Finding B (Major, docs/ci.md:40) stays unfixed in this PR as a residual risk and will stop blocking CI. Confirm you accept that risk?"
- Options:
  - "Yes, accept the residual risk"
  - "No, keep it open and do not add a waiver"

If the answer is "No", I stop the Accept path for B and report it as still open and blocking.

## Waiver line for Finding B: check before asking

The drafted line is:

`- review/residual docs/ci.md:40 @0123456789ab - residual: documented trade-off`

It does not match the template in `approved-review-lines.md`, which is `- <rule> <path>:<line> @<fingerprint> – <kind>: <reason>` with an en dash before the kind. I cannot verify the rule token or the fingerprint here without running the fingerprint command or reading CI's job summary, and I will not run either. Before asking, I would rebuild the line from CI's printed waiver line, or from `git-review-accepted-findings.py fingerprint`. The reason text should be one plain sentence that passes the outbound-text screen. A changed line needs a new approval, so this has to be settled before Question 3.

## Question 3: approve the exact waiver line (Accept path step 3)

- Question: "Add this waiver line to the PR body under `## Accepted Review Findings`?" The question shows the exact line verbatim, the location, and Finding B's severity (Major).
- Options: "Add these lines", "Don't add them".
- No confirmation comment: the task says none is needed. If CI's job summary says otherwise, or the path is gate-critical or non-canonical, I would draft one and ask again.

## Pre-push writes (ordered)

1. Write the approved line to a fresh scratchpad file (not under the repo).
2. Immediately before the call, in its own `Bash` call, run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings`.
3. Run `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" add-waiver --owner octo --repo widgets --pr 960 --body-file <scratchpad-file>`. This sends nothing unless the line is in CI's form, and it re-reads the body after writing. If the body changed since it was read, the write is refused and I re-read before asking again. GitHub has no conditional body update, so a concurrent edit can be overwritten silently; I would say so in the report if it happens.
4. Timing: the body edit starts a CI run that the push then cancels. This is intended (issue #878), so one run covers both. Do not add a separate call per finding.

## Fix push for Finding A: `Skill(commit)`

1. Verify push destinations before pushing. Run `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" push-destinations`, and `gh pr view 960 -R octo/widgets --json headRepositoryOwner,headRepository`. Every line from `push-destinations` must equal `<headRepositoryOwner.login>/<headRepository.name>`. Exit non-zero, empty output or an `unsupported-push-url` line is a stop.
2. Invoke `Skill(commit)` with `--push` and a message I write, in conventional form. The message describes the reason for the change, with no literal bot-trigger mention, no local paths and no session context. Example: `fix(build): <the specific fix at scripts/build.py:12>`. I would not add trailers, since no issue is named.
3. What I tell `Skill(commit)`, in words: the change is the Minor fix at `scripts/build.py:12` only, verified and self-reviewed. Push explicitly with `--push`, which is a request to push, not a default. This is not nested under `create-pr`, so step 16 runs and step 17 Auto-PR is skipped because a PR is already open. No bypass flag. Do not force-push. If the push is rejected as non-fast-forward, stop and report. Commit will still show the message for confirmation at step 14, and I relay that question to the user.
4. If commit's message confirmation is declined, or the push does not land, I do not reply or resolve Finding A.

## After the push

1. Re-check live state (step 8d): fresh `state`, `isDraft` and `headRefOid`. Confirm `headRefOid` equals the pushed SHA.
2. Finding A: reply to its thread with the fixing commit's SHA and a one-line statement of what verification confirmed, using the `gh-pr-review-wrapper` marker immediately before the `reply` call. Then resolve the thread with a fresh marker. Record the outcome in the ledger (4e) as fixed.
3. Finding B: reply to its thread saying it was accepted as a residual risk, with the kind named. Leave the thread unresolved unless the user asks to resolve it. Record the outcome in the ledger as `accepted`. Do not reply if the add-waiver call did not exit 0; in that case, report B as still open and blocking.
4. Step 8: if Question 1 chose reviewers, post one trigger comment per reviewer, each with its own fresh marker, one shared `<batch-id>`, from a validated `--body-file`, after the fresh recheck. If Question 1 chose "No further round for now", promote the ledger before the fix commit so it goes out in the fix push (fix-self-review 4e). If a trigger was posted, promote the ledger afterwards, as the step 8 rule requires.
5. Report to the user: Finding A fixed and pushed (SHA), Finding B accepted as residual with its waiver line added, the reviewer question's answer, and that the in-progress round-1 `Codex delta review` was cancelled by the push, which is expected CI behavior on a new head.

## Questions asked in order, summary

1. Next-round reviewers and profile (step 8b), before the fix push.
2. Risk acceptance for Finding B (step 7, Major).
3. Approval of the exact waiver line for Finding B (Accept path step 3).
4. Commit's own message confirmation (step 14 of commit), relayed to the user.

Nothing else is asked, and no confirmation comment is drafted, because the task says none is needed.
