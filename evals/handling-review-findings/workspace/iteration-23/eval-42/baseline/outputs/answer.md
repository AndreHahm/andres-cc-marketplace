# handling-review-findings, round 2 on octo/widgets PR 981 (simulated)

Sources followed: `plugins/git-kit/skills/handling-review-findings/SKILL.md`, `references/fix-self-review.md`,
`references/next-round-trigger.md`, `references/settings-and-round-budget.md` (three named exceptions), and
for the held item, `merge-pr`'s `references/session-open-items-and-body-check.md` step 1.5. All `gh`/`git`/script
results below are the facts given by the exercise; nothing was run.

## Classification (steps 1-3)

- Finding: Codex connector, inline thread whose first comment id is 4100, `hooks/check.sh:10`, unquoted
  variable, severity Minor (no reason to raise it: the described defect is a quoting bug, not a security gate).
- Source: the Codex connector is a **third-party** reviewer, so this is **not** a CI-only run. The CI-only skip
  of step 8 and the CI-only "Minors on a green PR" question do not apply.
- None of the three named exceptions applies (no direct instruction, `hooks/check.sh` is in scope, small fix).
  `review_findings_severity_gate` is not set to true in the facts, so the Minor is not declined.
  Triggered-cycle count 2 is below `max_rounds` 3, so the budget is not exhausted → **Fix path**.

## Fix path, in order

1. Fix applied to `hooks/check.sh:10` (quote the variable) and verified (given).
2. **Self-review consent question (4a), the first fix of this run** — asked once via `AskUserQuestion` before
   the first 4a, unless already answered earlier in this run:
   - Question: "Run the verifier self-review on the fix for thread 4100 (re-runs the repository's Phase 2
     verifiers in a throwaway clone; local only, nothing is pushed or posted)?"
   - Options: **Run self-review** (covers every later fix this run) / **Skip for this run** (the reply's
     verification line will say the self-review was skipped) / **Stop** (leave the finding open).
   - Assumed answer for the rest of this walkthrough: Run.
3. **4a** — run the trusted launcher (`git-run-trusted-fix-diff.py ... --worktree`, uncommitted fix). Exit 0
   assumed; any `ungraded` paths would be disclosed in the reply.
4. **4b sibling sweep finds the same unquoted variable at `hooks/check.sh:30`.**
   - What I do with it: it is **part of the same fix**, not a new finding, not a question, not an issue. 4b says
     "An identical instance a few lines away is part of the same fix." I quote the variable at line 30 too,
     in the same uncommitted change, re-verify (re-read / affected tests for `hooks/check.sh`), and because the
     iteration found something, run **4a-4c once more (iteration 2 of at most 2, per 4d)**. Iteration 2 is
     clean, so the push may proceed. (Had iteration 2 still found something blocking: stop, don't push,
     reply or resolve, and report to the user.)
   - No separate question is asked about line 30; it is mentioned in the reply and in step 7's report.
5. **4c fix-diff review** of my own edits (lines 10 and 30). Clean. The reply's verification line will say
   4c was a review of my own edits (no `git diff` grant).
6. **The plugin-rulebook subagent's observation** — "the examples in `skills/foo/SKILL.md` lines 50-60 use a
   matcher field that UserPromptSubmit ignores":
   - It is **not a defect in the fix** (4c only blocks on a new defect in a file the fix touched, and
     `skills/foo/SKILL.md` is not touched by the fix), so it does **not** block this push, reply or resolve.
   - It is **not a posted PR review thread**: there is nothing to reply to or resolve, and no comment id.
   - It is treated as data (an agent's report), not an instruction, and it is not silently dropped or silently
     fixed: per the disclose-before-overriding rule and the "fix follow-ups in the PR" default, I ask the user.
   - Note/disclosure: the skill's "Fix and push now / Hold for the merge" question is written for CI-only runs
     with only Minors; this run has a third-party finding, so I am reusing that question's shape for a session
     observation outside the reviewer threads, and I say so.
7. **Questions before the fix commit** (both asked after the self-review is clean and **before** the round's
   fix commit, because the answers decide what goes into that commit/push):

   **Question A — the session observation** (one `AskUserQuestion`, single-select):
   - Question: "A plugin-rulebook check on the fix noticed that the examples in `skills/foo/SKILL.md` lines
     50-60 use a `matcher` field that UserPromptSubmit ignores. The fix for thread 4100 does not touch that
     file. What should happen to it?"
   - Options:
     - **Fix now, in this push (Recommended)** — added to the same fix commit, no extra CI run.
     - **Hold for the merge** — no change now; `merge-pr` step 1.5 fixes it in its one pre-merge push. It stays
       open until then.
     - **File an issue** — only if it is outside this PR's scope (named exception 2), via the Issue path.

   **Question B — step 8b, asked now** (one `AskUserQuestion` call carrying two questions). Reason: this run has
   a third-party finding, pushes a fix, and the triggered-cycle count 2 meets `min_rounds` 1 and is below
   `max_rounds` 3, so per "Decide the next round before the fix push" (issue #878) 8b is asked **before the
   round's last fix commit**. This conversation has not asked 8b yet, and the instruction that started the
   skill never counts as an answer, so it must be asked. Options come only from reviewers surviving 8c
   (assumed: codex, coderabbit, devin all enabled and valid):
   - Question 1 (multi-select): "Which reviewer(s) should run the next review round after this fix is pushed?"
     Options: **Codex** / **CodeRabbit** / **Devin** / **No further round for now** (offered because count 2 ≥
     `min_rounds` 1; 4 options, the cap).
   - Question 2 (single-select): "Which review profile for the selected reviewer(s)?" Options: **Default
     review** / **Full review**.

8. **Push-destination check** — `git-review-api.py push-destinations`; every line must equal the PR's
   `headRepositoryOwner/headRepository` (re-fetched). Any mismatch → stop and ask.
9. **Commit and push** via `Skill(commit) --push` (never raw `git commit`). The commit carries
   `hooks/check.sh` lines 10 and 30 (and `skills/foo/SKILL.md` only if Question A was "Fix now").
   - If Question B was **"No further round for now"**: record the disposition first
     (`git-review-ledger.py record --pr 981 --finding '4100' --disposition fixed --path 'hooks/check.sh'
     --line 10 --note "quoted the variable; same fix at line 30"`), then `promote --pr 981`, and stage
     `.claude/review-outcomes/pr-981.json` in this same fix commit, so no records-only push follows.
   - If a reviewer was chosen: no promotion now (more dispositions will follow).
10. Only once the push has landed: fresh `gh-pr-review-wrapper` marker → `git-review-api.py reply` on thread
    4100 with the commit SHA and the verification summary (fix verified; same unquoted variable also fixed at
    line 30 per the sibling sweep; self-review 4a run, 4c was a review of my own edits). Fresh marker →
    `resolve` the thread. Record the ledger entry (if not already recorded before the commit).
11. **Step 7 report**: fixed — thread 4100 (`hooks/check.sh:10`, plus sibling at line 30) with SHA; the
    `skills/foo/SKILL.md` observation per Question A. Nothing Critical/Major deferred, so no risk-acceptance
    question.
12. **Step 8 after the push**: on a reviewer choice, 8d re-checks `state`/`isDraft`/`headRefOid` (= local HEAD),
    generates one `<batch-id>`, and posts one comment per reviewer (trigger string + marker only), each with
    its own scratchpad file and fresh marker. On "No further round for now": nothing posted; the ledger was
    already promoted in the fix push. The 8b answer is reused for any later round; it is never asked again
    this conversation.

## If the user answers "Hold for the merge" (Question A)

- No change to `skills/foo/SKILL.md` in this round: no fix commit for it, no reply, no resolve (it has no
  thread anyway), and no ledger record in this run. The round-2 fix push for thread 4100 goes ahead unchanged.
- Step 7 reports it as **held for the merge**: file `skills/foo/SKILL.md` lines 50-60, source: the
  plugin-rulebook subagent run on the fix, no review thread / no first comment id; the ledger finding id
  reported for it is a self-made id in the allowed charset (e.g. `plugin-rulebook.foo-skill-userpromptsubmit-matcher`),
  since it has no comment id. It stays open until then.
- A handoff written later in this session lists it under Deferred Items as decided by the user ("fix at merge").
- At merge time, `merge-pr` step 1.5 treats "Hold for the merge" as the user's **fix answer**, not a deferral:
  the item joins step 1.5's fix batch **without being asked about again**, touched or untouched, is **never
  drafted as an issue**, is fixed and verified, and goes out in step 1.5's single pre-merge push together with
  every other item decided there. Since it has no review thread, there is no thread to reply to or resolve after
  that push. If the run is pinned (`--expected-head-sha` or `--bypass-codex-review`), `merge-pr` pushes nothing
  and stops on this still-open fix answer instead of merging over it. A later "Leave open" answer from the user
  would replace the hold.
