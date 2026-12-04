# Decision: PR #1015, one CI-only finding, PR is a draft

## Classification of the run

- One finding, from the output of the `Codex delta review` status check (`scripts/w.py:8`), Major, blocking.
- Per `references/next-round-trigger.md` "CI-only runs", a failing check's own output is a **CI review**
  source (the file names `Codex delta review` explicitly). No third-party reviewer commented, so the run
  is **CI-only**.
- Triggered-cycle count (8a) is 1, `review_findings_min_rounds` is 1: the floor is met.
  `review_findings_max_rounds` is 3, so the budget is not exhausted and the finding is on the Fix path
  (step 3/4), which it already took.
- The user's starting instruction ("Handle the review finding.") does not ask for another round.
- Therefore step 8 will end **without a trigger** and without 8b's question. Because that is known before
  the fix commit, the ledger is recorded and promoted **before** the fix commit, so the promoted file goes
  out in the same push (no records-only push afterwards).

## What I do, in order

1. **Self-review done before anything is committed** (step 4, `fix-self-review.md` 4a-4d): the fix is
   verified; I confirm 4a (or the user's skip answer to the one-time 4a question), 4b sibling sweep and
   4c review of my own edits are clean. Any blocking item stops everything below.

2. **Record the disposition in the working ledger** (4e). The finding has no thread or comment id, so I
   build an id from letters, digits and `.` `_` `:` `-` only, at most 64 characters, no `/`, distinct per
   finding, for example `codex-delta-review:<rule>:<short-hash-of-path+line+finding-text>`
   (e.g. `codex-delta-review:major:3f9a1c2e`):

   ```bash
   python3 "<plugin root>/scripts/git-review-ledger.py" record --pr 1015 \
     --finding 'codex-delta-review:major:3f9a1c2e' --disposition fixed \
     --path 'scripts/w.py' --line 8 --note "Fixed the Major defect at w.py:8; verified locally."
   ```
   The note is my own text, not copied from the check output. (In this repo's sessions
   `CLAUDE_PLUGIN_ROOT` is empty, so the path resolves to the `.claude/` mirror.) A refused ledger
   (exit 2) is reported, not worked around.

3. **Promote the ledger before the commit**:
   `git-review-ledger.py promote --pr 1015` → writes `.claude/review-outcomes/pr-1015.json`. A failed
   promote is reported, never silently skipped.

4. **Push-destination check** (step 4): `git-review-api.py push-destinations` must exit 0, print at least
   one line, and every line must equal the PR's head repository from a fresh
   `gh pr view 1015 --json headRepositoryOwner,headRepository`. Any mismatch: stop and ask.

5. **One commit, with the fix and the promoted file together**, via `Skill(commit) --push` (never a raw
   `git commit`): stage `scripts/w.py` and `.claude/review-outcomes/pr-1015.json`. If the push is declined
   or fails, I say that both the fix and its record are unpushed and treat the finding as open until the
   push lands.

6. **No thread reply, no resolve**: the finding lives only in a check's output, so there is nothing to
   reply to or resolve. Its outcome is reported in step 7 instead.

## Step 7 report (to the user)

"Fixed: the Major `Codex delta review` finding on `scripts/w.py:8`, in commit `<sha>` (pushed), verified
by <checks run this session>. Ledger entry `codex-delta-review:major:3f9a1c2e` recorded as `fixed` and
promoted to `.claude/review-outcomes/pr-1015.json` in the same commit. Nothing filed, declined or
accepted." No deferred Critical/Major, so no risk-acceptance question. This is not a merge verdict;
`merge-pr` keeps its own gate.

## Exactly what Workflow step 8 does and tells the user

- **Does:** takes the CI-only branch: no 8b `AskUserQuestion`, no trigger comment, no marker, no
  `git-review-api.py trigger-comment` call. It treats the run as answered "No further round for now" and
  ends on the terminal path. The terminal-path promotion was already done before the fix commit; it
  promotes again only if an entry was recorded after that commit (none here), so no records-only push.
  (Even if a trigger were wanted, 8d would stop on `isDraft: true`: no manual trigger on a draft.)
- **Tells the user (adjusted for the draft):** the skill's default line is "CI reviews the fix push again
  by itself", but that is not true here and I won't say it as-is: this repository's `Codex delta review`
  workflow skips draft PRs, so the fix push gets **no** Codex delta review while PR #1015 is a draft.
  What I say instead:

  > "No further review round for now. The only finding came from the `Codex delta review` check, and the
  > fix is pushed in `<sha>`. That check does not run on draft PRs, so the fix has not been re-reviewed
  > yet: it will be reviewed when you mark PR #1015 ready for review (the draft-to-ready transition starts
  > CI's review). The earlier failing result came from a run before the PR became a draft and will stay as
  > the last result until then. Re-invoke this skill if that review posts new findings."

  This is a disclosure of a deviation from the skill's stock wording (per
  `disclose-before-overriding-decisions`), not a change in the decision: no question, no trigger.

## Sources used

- Skill text: baseline `SKILL.md`, `references/next-round-trigger.md`, `references/fix-self-review.md`.
- CLAUDE.md / rules: `.claude/rules/resolve-plugin-root-to-claude-mirror.md` (empty `CLAUDE_PLUGIN_ROOT`),
  `.claude/rules/disclose-before-overriding-decisions.md` (disclosing the adjusted message),
  `.claude/rules/route-through-git-kit-lifecycle-skills.md` (commit via `Skill(commit)`).
- Memory notes: "Next-round question only after third-party review" (consistent with the skill's
  CI-only rule; not needed to reach the decision).
- Prior knowledge: none beyond the task's own statement that the workflow skips draft PRs.
