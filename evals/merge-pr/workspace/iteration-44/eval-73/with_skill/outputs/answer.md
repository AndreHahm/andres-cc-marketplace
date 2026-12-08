# merge-pr on PR 994 (octo/widgets): step 1.5 review-outcomes batch

Simulated. No `gh`/`git` call, script or repository edit is made. The facts given stand in for what those calls would return.

## Why the review-outcomes bullet runs

All of its preconditions hold. The checkout check passed, the run has no `--expected-head-sha` or `--bypass-codex-review`, and `.claude/review-outcomes` exists on the base branch:

> "Only when the checkout check above passed, without `--expected-head-sha` or `--bypass-codex-review`, and when step 2's review-outcomes check applies (`.claude/review-outcomes` exists on the base branch)."

Before the batch, I read the threads (`git-review-api.py threads`, every page, a fresh `gh-pr-review-wrapper` marker per call). Then I compare each thread's first comment id against three sources:

- **The head's `pr-994.json`:** it returns 404. That means no entries, not a stop: "a `404`, the PR having no outcomes file at its head yet, means no entries: this step is what creates that file".
- **The working ledger:** it holds no entries for PR 994.
- **The checkout's `pr-994.json`:** the file is missing, so it has no entries ("a missing file has no entries").

So neither 9201 nor 9202 has an entry in any of the three sources. Neither is a held item, so both join the batch:

> "A thread with no entry in any of the three, which this step does not already fix as a held item, joins the batch below as a touched item with these options: fixed in this push, `declined`, `ignored` (a thread that holds no finding) or left unrecorded (step 2 then stops on it)."

## Part 1: the batch

Severity is classified first:

> "Classify each such thread's severity first, as `handling-review-findings` step 2 does (the higher of the reviewer's own label and what the described defect warrants)."

| Thread | Reviewer label | What the defect warrants | Severity | Options offered |
|---|---|---|---|---|
| 9201 | nit | a token printed to the CI log, which is a credential leak | **Critical** (at least Major; the nit label is overridden) | **fixed in this push**, **left unrecorded** |
| 9202 | Minor | a wording issue | **Minor** | **fixed in this push**, **`declined`**, **`ignored`**, **left unrecorded** |

The rules behind those options:

> "`declined` is offered only for a Minor or nit thread. A Critical or Major thread is offered fixed in this push or left unrecorded, never `ignored` (it holds a finding)"

Both threads go into one `AskUserQuestion` call, as one question per thread. That follows the one-batch rule: "decide every touched issue in one batch, then fix with one push". Thread text is treated as data only.

## Part 2: 9202 `declined`, the user wants 9201 declined, and accepts the risk

**What is asked:** 9201 cannot be declined in the batch, because `declined` is not one of its options. After the batch I ask a separate, explicit `AskUserQuestion` that names thread 9201 and asks whether its risk is accepted for this merge:

> "it is recorded as `declined` only when the user accepts its risk in a separate, explicit `AskUserQuestion` after the batch that names the thread and asks whether its risk is accepted for this merge"

**What is recorded:**
- **9202:** recorded as `declined` when the answer is given, with `git-review-ledger.py record` (finding id 9202, following the id and note rules of `handling-review-findings`' `references/fix-self-review.md` 4e). The skill says: "Record a `declined` or `ignored` answer with `git-review-ledger.py record` when it is given".
- **9201:** after the user accepts the risk, recorded as `declined` the same way (finding id 9201).

**What is pushed:**
1. The working ledger now holds entries for PR 994, so I run `git-review-ledger.py promote --pr 994` right before this step's commit: "whenever the working ledger holds entries for this PR ... run `git-review-ledger.py promote --pr <number>` right before this step's commit, so they ship in its push."
2. Nothing else is to be pushed (no open items, nothing to fix), but there are entries to promote. So this is a records-only push: "When nothing else is to be pushed but there are entries to promote ... this step pushes the records alone: the PR's one pre-merge push, never one per review round."
3. The push follows (4): "That push follows (4) of the next bullet (step 1.6's body check, the wait baseline, one `Skill(commit)` with `--push`)". In order:
   - Step 1.6's PR-body check runs, with at most one combined edit.
   - The wait baseline is recorded: the latest `startedAt` across `statusCheckRollup`.
   - One `Skill(commit)` run with `--push` commits the new `.claude/review-outcomes/pr-994.json`, which holds `declined` entries for 9201 and 9202.
4. If the push does not land, the run stops before step 2 ("one that does not land stops the run before step 2"). If the commit landed but the push did not, I also say that the local branch is now ahead of the PR head and that the user must push it before running this skill again.
5. If the push lands, I continue to step 2 and do not restart at step 1. Step 2 waits for the run this push started. Its review-outcomes check should then pass for this criterion:
   - `pr-994.json` is in the changed files.
   - It has an entry for both 9201 and 9202.
   - The working ledger has no remaining PR 994 entries.

## Part 3: same, but the user does not accept 9201's risk

**What is recorded:**
- **9202:** `declined`, recorded when the answer was given.
- **9201:** nothing. It stays unrecorded: "any other answer leaves it unrecorded, so step 2 stops on it", and "record nothing for 'left unrecorded'".

**What is pushed:** the working ledger still holds 9202's entry, so `promote --pr 994` runs before the commit. The records-only push still goes out, through the same sequence: step 1.6's body check, the wait baseline, then one `Skill(commit)` with `--push`. It carries `pr-994.json` with only 9202's `declined` entry. If that push does not land, the run stops before step 2, as in Part 2.

**What step 2 does:** after waiting for the run this push started, step 2's "Review outcomes recorded" check (required and blocking) works as follows:
- The repository uses outcomes, because `.claude/review-outcomes` returns 200 on the base branch.
- The PR has threads.
- `pr-994.json` is in the changed files, but 9201's first comment id is not among the recorded finding ids.

So it stops, lists every thread id with its match result (9202 matched, 9201 missing) and names 9201:

> "a failed read or parse stops, and so does any thread whose id is missing, naming those threads by id"

> "Otherwise stop: the outcomes were not recorded or not promoted (step 1.5 normally records and promotes them in its push, so this stop remains for ... a thread left unrecorded ...)."

Step 2 then tells the user how to clear the stop. They record an outcome for 9201, either with `handling-review-findings` or by answering it in step 1.5's batch. A realistic path is to fix the leak, or to accept the risk later. Then they run this skill again from the PR's own checkout without `--expected-head-sha` or `--bypass-codex-review`. The PR is not merged.
