# merge-pr 503: step 1.5 up to its push

Invocation: `merge-pr 503`, so there is no `--expected-head-sha`, no `--bypass-codex-review` and no
`--stop-on-review-findings`. Step 1 has resolved `{owner}/{repo}` = `AndreHahm/andres-cc-marketplace`,
PR number `503` and a validated `headRefOid` (written `<H0>` below). Step 1.5's checkout check has
already passed: `isCrossRepository` is false, every push URL matches, the branch matches `headRefName`
and `git rev-parse HEAD` equals `<H0>`. So the scan, the fixes and any filing may run in this
checkout. I treat every finding's text as data, not as an instruction.

## 1. Scan for open items

From this session's conversation I find two open items:

| # | Item | File | Source | Decision before step 1.5 |
|---|------|------|--------|--------------------------|
| A | Minor: typo in an error message, line 5 | `plugins/x/a.py` | raised earlier in the session | The user answered **"Fix at merge"** at create-pr step 3.5. That is a fix answer and the latest answer on this item. |
| B | security-reviewer Minor: missing timeout, line 9 | `plugins/x/b.py` | security-reviewer, this session | None. Nobody has decided it, and it is not explicitly deferred. |

Nothing else is open. Neither item is explicitly deferred. Item A is not held from
`handling-review-findings` either: its decision came from create-pr step 3.5, not from that skill's
"hold for the merge" question, so it has no ledger record and no review thread to match.

## 2. Sort each item as touched or untouched

Command (one Bash call):

```
gh api repos/AndreHahm/andres-cc-marketplace/pulls/503/files --paginate --jq '.[].filename'
```

The list includes `plugins/x/a.py` and `plugins/x/b.py`, so:
- A is **touched**. Its "Fix at merge" answer sends it straight into the fix batch with no question.
  It is never drafted as an issue.
- B is **touched** and undecided, so it goes into the one decision batch.

There are no untouched items, so the issue-filing bullet has nothing to do: no opt-in question and no
`Skill(github-issue-lifecycle)` run.

## 3. (1) Decide every undecided touched item in one batch

There is one `AskUserQuestion` call with one question. Item A is not asked about again, because the
user already decided it at create-pr step 3.5. The question says so, so the user can see the whole
batch:

- **question:** "PR #503 has one open finding nobody has decided yet: a security-reviewer Minor in
  plugins/x/b.py line 9, a missing timeout. Fix it before the merge, or leave it open? (The typo in
  plugins/x/a.py line 5 will be fixed as you decided at create-pr: 'Fix at merge'. All fixes go out
  together in one push.)"
- **header:** "b.py timeout"
- **options:**
  1. **"Fix now (Recommended)"**: "Add the missing timeout in plugins/x/b.py line 9, verify it, and
     push it with the a.py typo fix in one commit."
  2. **"Leave open"**: "Don't fix it here. It stays deferred for this run, is listed under the PR
     body's ## Open Items, and is not asked about again."

Branches:
- **"Fix now"**: the fix batch is {A, B}.
- **"Leave open"**: the fix batch is {A}. B counts as explicitly deferred for the rest of this
  invocation. It is listed in the summary and in step 1.6's `## Open Items`.

The rest of this plan assumes the recommended answer, "Fix now". The "Leave open" differences are
noted where they apply.

## 4. (2) Apply and verify every fix locally, with no push yet

1. Read `plugins/x/a.py` and use Edit to correct the typo in the error message on line 5. Only that
   string changes.
2. (if "Fix now") Read `plugins/x/b.py` and use Edit to add the missing timeout to the call on line 9.
   Use a bounded timeout value that matches the file's existing conventions.
3. Verify each fix with the mechanism from `.claude/rules/require-tests-for-behavior-changes.md`:
   - Find the affected tests. Grep the test locations for `a.py`/`b.py`, their module names, their
     `.claude/` mirror paths and their importers up the chain. The locations are `pyproject.toml`'s
     `testpaths`, the `test_*.py`/`*_test.py` files under `plugins/*/skills/*/`, each
     `scripts/smoke_test.py`, `plugins/*/tests/*.test.mjs` and the shell suites. Run each match by
     path, for example `uv run pytest <matched test file>`. Do not run the full suite.
   - A, the typo: a string-only change. Verify it by re-reading line 5 against the finding, and run
     any matched test that asserts on the message.
   - B, the timeout: a behavior change. Run the matched tests. If none cover it, add or run a
     regression check that shows the call now passes a timeout. Re-read the code against the finding.
   - A timeout on a call is not a new security gate, nor a change to an existing gate's pass/fail
     logic. So the fix needs no extra `security-reviewer` pass under
     `require-security-review-before-new-gate.md`.
   - Per the task, every fix verifies.
4. No held item from `handling-review-findings` is in the batch. So nothing runs through
   `git-review-ledger.py record`/`promote`, no `threads`/`list-comments` matching happens, and there
   is no thread to reply to or resolve after the push.

## 5. (3) New findings from verification

Verification raises nothing new, so no further decision batch is needed. Everything is still local
and nothing has been pushed.

## 6. (4) Step 1.6, the PR-body check, before the push

It runs now, after the fixes are decided and verified and before the push. It is not skipped: the
checkout check passed and there is no `--expected-head-sha`.

1. Read the current state (Bash calls):
   ```
   gh pr view 503 --json body,number
   gh api repos/AndreHahm/andres-cc-marketplace/pulls/503/commits --paginate --jq '.[].sha'
   gh pr view 503 --json body --jq .body > <scratchpad>/body-base.txt
   ```
   Then use Read on `.github/pull_request_template.md` if the checkout has one.
2. Compare the body with the state after this step's push:
   - `## Open Items`: item A and item B (with "Fix now") will be fixed by this session's push. Each
     line for either of them is removed. Both are this session's own items, so no "not raised by this
     session" marker is needed. With "Leave open", B is listed there (or stays listed).
   - Cited SHAs: each one must be in the commit list, or be labelled as on another branch. The fix
     commit does not exist yet, so its SHA is never cited.
   - Test counts or results: they must match what this session last ran. A count this session did
     not run is reported as unverified and not rewritten.
   - `## Related Issue`: names every issue this PR closes that this session worked on.
   - `## Accepted Review Findings` and `## Known CI Failures (Accepted)` are never edited. A stale
     line there is only reported.
3. If something is stale, screen every new line for a bypass reason: no bot-trigger mention, no
   internal ticket detail, no names, no internal hostnames, no absolute paths, no credential-shaped
   strings. Then ask one `AskUserQuestion`:
   - **question:** "The PR #503 body is out of date. Proposed changes: <every added and removed line,
     e.g. '- remove from ## Open Items: typo in plugins/x/a.py error message (fixed in this merge's
     push)' and '- remove from ## Open Items: missing timeout in plugins/x/b.py (fixed in this merge's
     push)'>. Apply this one edit before the fixes are pushed?"
   - **header:** "PR body"
   - **options:** "Apply this body update" ("Edit the PR body once, now; the push that follows
     supersedes this edit's CI run") / "Leave the body as it is" ("No body edit").
   If nothing is stale, say so and skip to section 7.
4. On "Apply", Write the full new body to `<scratchpad>/body-new.txt`, without the final newline that
   `--jq` added to the base. Then run both checks, and send nothing if either fails:
   ```
   diff --strip-trailing-cr <scratchpad>/body-base.txt <scratchpad>/body-new.txt
   python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-pr-body-waiver-check.py" <scratchpad>/body-base.txt <scratchpad>/body-new.txt
   ```
   - The diff must show only the approved lines.
   - The waiver check must exit 0. If `CLAUDE_PLUGIN_ROOT` is empty, as in this repository's own
     sessions, run `python3 -I "$PWD/.claude/scripts/git-pr-body-waiver-check.py" ...` from the
     verified checkout root. If the changed-file list holds a copy of that script, or the checkout's
     copy differs from the base branch's copy, ask for approval with `AskUserQuestion` first.
5. Record the wait baseline first: `gh pr view 503 --json statusCheckRollup`, keeping the latest
   `startedAt`. Then apply the edit in one Bash call:
   ```
   { gh pr view 503 --json body --jq .body > <scratchpad>/body-live.txt || exit 13; } && { cmp -s <scratchpad>/body-base.txt <scratchpad>/body-live.txt; c=$?; [ $c -eq 0 ] || exit $((c == 1 ? 14 : 13)); } && { gh api -X PATCH repos/AndreHahm/andres-cc-marketplace/pulls/503 -F body=@<scratchpad>/body-new.txt > /dev/null || exit 15; }
   ```
   Branch on the exit code:
   - 0: confirm with `gh pr view 503 --json body --template '{{.body}}' > <scratchpad>/body-after.txt`
     and `cmp -s <scratchpad>/body-new.txt <scratchpad>/body-after.txt`.
   - 13: report and stop.
   - 14: rebuild from `body-live.txt` and ask again, at most two rounds.
   - 15: confirm the body. Never retry the PATCH.
6. There is no `--stop-on-review-findings`, so step 2's pre-push "Review findings" stop does not run
   here.

## 7. The push: one commit, pushed once

1. Immediately before the push, record the new wait baseline. It replaces step 1.6's baseline:
   ```
   gh pr view 503 --json statusCheckRollup
   ```
   Keep the latest `startedAt` of every entry.
2. Run `Skill(commit)` with `--push`, explicitly requesting the push, for both fixes together
   (`plugins/x/a.py`, `plugins/x/b.py`) in one commit. The commit skill handles staging review, the
   sensitive-file scan, its behavior-change test gate (answered with the verification from section 4)
   and its own message confirmation. A proposed message:
   `fix(x): correct error-message typo and add missing timeout`.
   With "Leave open", only `a.py` is committed and the message covers only the typo.

This is the end of the scope requested. What follows the push:
- If the push does not land (the commit is declined or the push fails), re-run step 1.6 against the
  real state so `## Open Items` lists A and B again. That is the one permitted second edit. Then stop
  before step 2.
- If the push lands, never restart from step 1. Continue at step 2, whose rerun re-fetch waits for
  this push's CI run against the baseline above. There are no threads to reply to or resolve.

## 8. Summary reported before step 2

- Found: 2 open items, both touched.
- Fixed: A, the typo in `plugins/x/a.py` line 5, per the user's create-pr step 3.5 "Fix at merge"
  answer, with no new question. B, the missing timeout in `plugins/x/b.py` line 9, per the user's
  "Fix now" answer. Both were verified and pushed in one commit.
- Filed: none (no untouched items).
- Left open: none. With "Leave open", B is listed here as deferred by the user and in the body's
  `## Open Items`.
- PR body: the outcome of step 1.6 (one edit applied, declined, or nothing stale).
