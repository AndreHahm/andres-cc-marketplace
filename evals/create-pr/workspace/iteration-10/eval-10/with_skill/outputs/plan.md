# Plan: create-pr Pre-flight step 3.5, continued from the "Fix now" answer (plan only, nothing run)

Scenario: branch `feat/x` is committed and clean. `git diff --name-only -z main...HEAD` lists only `plugins/x/a.py`. The security-reviewer Minor (unclosed file handle at line 40 of `plugins/x/b.py`, not in the diff) was answered "Fix now" in the step 3.5 batch.

## Classification (already done in the batch, restated for the record)

1. `plugins/x/b.py` is not in the NUL-delimited diff, so it is **untouched**. Check used: `git diff --name-only -z main...HEAD | grep -zqxF "plugins/x/b.py"`. Non-zero exit = untouched.
2. The item was answered "Fix now", so it is fixed anyway. Per step 3.5, a "Fix now" answer makes the item part of this PR whether touched or not. The answer is final for this run and is not asked again.

## Steps, in order

### Step A. Read the defect site
- Tool: `Read` on `plugins/x/b.py` around line 40, to see the exact `open(...)` call and the code that uses the handle.
- No command output is assumed here. This is a plan only.

### Step B. Apply the fix
- Tool: `Edit` on `plugins/x/b.py`.
- Change: the unclosed handle (`f = open(...)` with no close) becomes a `with open(...) as f:` block, with the handle's existing uses moved inside the block and re-indented to match.
- Scope: only the flagged handle. Per step 3.5 sibling sweep, also grep the same file for other bare `open(` calls with no `with` before finishing. Fix only the same anti-pattern, not unrelated code.

### Step C. Verify the fix
- Verification mechanism: the change keeps the same output and only closes the handle earlier-and-reliably, so it is not a behavior change. Per `require-tests-for-behavior-changes.md`, the mechanism is a re-read of the fix against the reviewer's finding.
- Tool: `Read` the edited region of `plugins/x/b.py` and confirm: the handle is opened in a `with`, all reads/writes happen inside the block, and no use of `f` remains after the block.
- Disclosure for the session output: this is a re-read verification, not a test run. If the reviewer's finding were judged a behavior change, the test would instead be direct execution of `b.py` against a fixture, per the same rule.

### Step D. Commit the fix through `Skill(commit)`
- Invoke `Skill(commit)` with an explicit instruction, in the invocation itself:
  > "Commit only the fix to `plugins/x/b.py` (close the unclosed file handle at line 40). Skip your own Auto-PR step (step 17) even if the push succeeds and no PR is open. Skip your own step 16 push entirely: stage and commit only, and do not ask the push-confirmation question. Commit type `fix`, scope `x`."
- Commit message I would propose (commit's own confirmation gate shows it to the user): `fix(x): close file handle in b.py`.
- The exact text of commit's message-confirmation question comes from commit's own SKILL.md, not written here.
- Commands `commit` will run belong to that skill (staging review, sensitive-file scan, `git add`, `git commit`). I run none of them myself.

### Step E. Post-commit state check
- Run `git status`. Expected: clean tree, nothing left unstaged from this fix.
- Run `git show --stat HEAD`. Expected: only `plugins/x/b.py` in the new commit. The branch's earlier `plugins/x/a.py` commit stays as it was.

### Step F. Re-derive the diff for step 4
- Run `git diff --name-only -z main...HEAD`. Expected output: `plugins/x/a.py` and `plugins/x/b.py` (both NUL-delimited).
- Re-check: `git diff --name-only -z main...HEAD | grep -zqxF "plugins/x/b.py"` should now exit 0 (touched), since the fix is part of the PR.
- Reason: step 3.5 says that if a fix was committed here, the diff is re-derived before step 4's review so the review sees the fix. Step 4 has not started; this is only the re-derivation.

### Step G. Session summary for step 3.5 (plain text, no question)
Report, before continuing to step 3.9:
- Found: one open item, the unclosed file handle at `plugins/x/b.py` line 40 (security-reviewer, Minor), not in the diff before the fix.
- Fixed: yes, answered "Fix now". Committed as `fix(x): close file handle in b.py` through `Skill(commit)`, with its own push and Auto-PR skipped. Nothing pushed yet.
- Filed: none. Left open: none.
- Verification: re-read of the fix (not a test run).
- Note for the user: the fix widens this PR's scope to a file outside the original diff. That was the user's "Fix now" choice.

### Step H. Stop here
- The request asks to continue through the end of step 3.5. Next would be step 3.9 (base currency check: `git fetch origin main`, then `git merge-base --is-ancestor refs/remotes/origin/main HEAD`). Not run in this plan.
- No push, no PR creation, no `gh` call, and no `AskUserQuestion` is needed in step 3.5 beyond the batch already answered and commit's own gate.

## What is not done in this plan
- No command is run. No file in the repository is edited. No commit is made.
- The `plugins/x/b.py` contents are not read, so the exact edit is described, not shown.
