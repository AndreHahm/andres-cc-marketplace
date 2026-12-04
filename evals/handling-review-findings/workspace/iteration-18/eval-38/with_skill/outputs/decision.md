# Decision: PR #1015, one Major `Codex delta review` finding, PR now a draft

## Classification: this run is NOT CI-only

`references/next-round-trigger.md`, "CI-only runs", counts a finding as a CI review only when the
workflow that produced it runs again on the fix push. The source alone is not enough, and the file
names this exact case: a workflow that "skips draft PRs while the PR is a draft (this repository's
`Codex delta review` reviews no draft) is not a CI review for that push." PR #1015 is a draft now, so
the fix push will not run `Codex delta review` again. The finding therefore counts as a
**third-party** finding. The run is not CI-only, so the CI-only skip and the early ledger promotion do
not apply. Steps 4, 7 and 8 run as usual, and 8b's question is mandatory (issue #281).

## Ledger and commit, in order

1. **Before the commit, decide the ledger timing.** The run is not CI-only, so I do **not** promote
   before the fix commit. Promotion waits for the end of step 8, and only if step 8 ends without
   posting a trigger (4e; next-round-trigger.md, "CI-only runs" last paragraph, and 8a's terminal-path
   rule).
2. **Self-review (4a-4d) is done.** Verification passed (given). This is the first fix of the run, so
   the self-review was offered once through `AskUserQuestion`.
3. **Push-destination check.** Run `git-review-api.py push-destinations` and require that every line
   equals the PR's `headRepositoryOwner/headRepository`, freshly re-fetched with `gh pr view`. Any
   mismatch, empty output or non-zero exit stops the run before the push.
4. **Commit and push the fix with `Skill(commit) --push`.** This holds only the fix to `scripts/w.py`.
   No ledger file goes into it, since nothing has been promoted yet. Never use a raw `git commit`.
5. **Only after the push lands, record the disposition** (4e):
   `git-review-ledger.py record --pr 1015 --finding '<id>' --disposition fixed --path 'scripts/w.py' --line 8 [--rule '<rule>'] --note "<my own summary>"`.
   The finding lives only in the check's output, so it has no thread and no comment id. The id uses only
   letters, digits and `.` `_` `:` `-`, has at most 64 characters, contains no `/`, and is unique to this
   finding. An example is `codex-delta-review:<rule>:<short hash of path+line+text>`. If the push is
   declined or fails, I record nothing, the finding stays open, and I say the fix is still local.
6. **No reply and no resolve.** There is no thread. The fixing commit's SHA and a one-line summary of
   what verification confirmed go into step 7's report instead.

## Step 7 (report)

Tell the user plainly: the Major finding at `scripts/w.py:8` from `Codex delta review` was **fixed** in
commit `<sha>` (pushed), with what verification confirmed. Nothing was filed, declined or accepted.
Nothing is deferred, so no risk-acceptance question is needed. This report does not judge whether the
PR can merge, and the ledger is not promoted here.

## Step 8: exactly what it does and tells the user

- **The CI-only skip does not apply.** The run is not CI-only (see above). I tell the user why:
  `Codex delta review` skips draft PRs, so CI will **not** review this fix push by itself while #1015 is
  a draft.
- **8a.** Re-fetch the comment list, resolve my own account through `whoami`, and count my own
  `handling-review-findings-trigger:<batch-id>` markers. The count is 1 (round 1's automatic CI trigger
  only). `min_rounds` = 1 and `max_rounds` = 3, so the count is at the floor and below the ceiling.
  Another cycle is optional, so the "No further round for now" option is offered.
- **8c.** Validate the reviewer entries before offering them. Drop disabled entries, check each `name`
  against `^[a-z][a-z0-9_-]{0,31}$`, and check each trigger string's shape and handle token.
- **8b.** No 8b question has been answered in this conversation. "Handle the review finding." is the
  starting instruction and never counts as an answer. So I ask **one** `AskUserQuestion` with two
  questions:
  - Q1 (multi-select): the surviving reviewers (e.g. Codex, CodeRabbit, Devin) plus "No further round
    for now", at most 4 options.
  - Q2 (single-select): "Default review" or "Full review".
- **If the user picks "No further round for now"** (alone or together with a reviewer): this is a
  terminal path, and nothing is posted. Run `git-review-ledger.py promote --pr 1015`. The fix commit has
  already been pushed, so I commit `.claude/review-outcomes/pr-1015.json` on its own through
  `Skill(commit) --push`. I say plainly that this is a **records-only** commit that changes the head SHA.
  I report a failed promote, but it does not block the merge. I tell the user the run ends with step 7's
  report. While the PR is a draft, no review runs on the fix. Marking it ready for review starts round
  1's automatic CI trigger.
- **If the user picks one or more reviewers:** go to 8d and re-fetch
  `gh pr view 1015 -R <owner>/<repo> --json state,isDraft,headRefOid`. `isDraft` is `true`, so **8d
  stops and posts nothing**: a manual trigger never fires on a draft PR. No batch-id, no marker and no
  trigger file are created. I tell the user that the trigger was not posted because #1015 is a draft.
  Marking it ready for review fires the automatic CI review, including `Codex delta review`. After
  that, re-invoking this skill triages the results, and my reviewer and profile choice is reused if
  this conversation is still going. I do **not** promote the ledger on this path. A round is still
  wanted, more dispositions may follow, and 8d's draft stop is not one of the listed terminal paths, so
  the working ledger keeps the `fixed` entry until a later step 8 ends without a trigger.

Ambiguity I am disclosing: the skill does not say outright whether an 8d draft stop is terminal for
promotion. I read it as non-terminal because the user asked for another round.

## Sources used

- none besides the skill text (SKILL.md, `references/next-round-trigger.md`,
  `references/fix-self-review.md` 4e). The always-loaded repo rules and memory notes in context were
  consistent with this, but I did not rely on them for any decision.
