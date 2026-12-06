# Plan: PR #504, from the 8b answer "No further round for now" to the end of the run

## Starting state

- PR #504 in `AndreHahm/andres-cc-marketplace`. Owner `AndreHahm`, repo `andres-cc-marketplace`, both
  resolved from the PR `url` in step 1.
- Triggered-cycle count (8a) = 1. `min_rounds` = 1, `max_rounds` = 3, so the count meets `min_rounds` and
  is below `max_rounds`.
- One third-party finding: Codex, Major, `plugins/x/a.py` line 7, an off-by-one. The user chose to fix it.
  The fix is applied and verified locally, 4a passed, and nothing is committed yet.
- Under "Decide the next round before the fix push" (`references/next-round-trigger.md`, issue #878), 8b
  was asked before the fix commit. The user answered **"No further round for now"**. That answer was given
  at or above `min_rounds`, so it is authoritative: Question 2 (the review profile) is ignored and no
  trigger will be posted. The round's fix commit and push still run first.

Path note: in this repository's own sessions `CLAUDE_PLUGIN_ROOT` is empty. Every
`"${CLAUDE_PLUGIN_ROOT}/scripts/..."` below therefore runs as `"$PWD/.claude/scripts/..."` from the worktree
root (`.claude/rules/resolve-plugin-root-to-claude-mirror.md`). I confirm that each mirrored file exists
before I run it, and I stop and report if one is missing.

## Step 1: Finish the fix self-review (4b, 4c) if it is not already done

The task says 4a passed. 4b and 4c are also part of the self-review that must pass before any push, reply
or resolve.

- **4b, sibling sweep:** Grep `plugins/x/a.py` and the rest of its component for the same off-by-one
  pattern, for example the same range or index expression. Any identical instance becomes part of this
  fix, and I re-verify after fixing it.
- **4c, fix-diff review:** The fix is not committed, so I review my own edits (old text and new text) and
  `Read` `plugins/x/a.py`. To list new files I run `git ls-files --others --exclude-standard`, and to list
  removed files I run `git ls-files --deleted`. I check whether the fix creates a new edge case next to the
  one it closes, such as the opposite boundary or an empty input.
- If 4b or 4c finds a blocking problem, I fix it and run 4a-4c a second time. A blocking problem after
  that second pass means I stop: no push, no reply and no resolve (4d).

Below I assume both pass.

## Step 2: Re-fetch the live state before any side effect

The recheck-state rule applies here, so I don't reuse earlier results:

```bash
gh pr checks 504 -R "AndreHahm/andres-cc-marketplace"
```
```bash
gh pr view 504 -R "AndreHahm/andres-cc-marketplace" --json reviews,comments
```
```bash
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" list-comments --owner AndreHahm --repo andres-cc-marketplace --pr 504
```

I check for any new review finding that arrived while I was fixing this one. A new finding is triaged
first: the 8b answer is reused, never asked again, but a new finding may need its own disposition before
the commit. I also check that the PR is still open. Below I assume nothing new arrived.

## Step 3: Check the push destinations (step 4, before `Skill(commit) --push`)

```bash
gh pr view 504 -R "AndreHahm/andres-cc-marketplace" --json headRepositoryOwner,headRepository
```
```bash
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" push-destinations
```

The second command must exit 0 and print at least one line, and every line must equal
`<headRepositoryOwner.login>/<headRepository.name>`, expected `AndreHahm/andres-cc-marketplace`. A non-zero
exit, empty output, an `unsupported-push-url` line or a mismatched line means I stop before pushing and ask
the user how to proceed. Below I assume it passes.

## Step 4: Record the disposition and promote the ledger before the fix commit (4e)

The run answered 8b with "No further round for now" before its fix push. Step 8 will therefore end without
a trigger, so I record and promote now. The ledger file then goes out in the fix push, and no records-only
push follows.

Record the settled disposition. The finding id is the Codex review comment's id, which I take from the
re-fetched `list-comments` output (shown here as `<codex-comment-id>`). Reviewer-derived values go in single
quotes, and I write the note myself:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" record --pr 504 --finding '<codex-comment-id>' --disposition fixed --path 'plugins/x/a.py' --line 7 --note "Off-by-one at line 7 fixed; verified locally and by the fix self-review."
```

Promote:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" promote --pr 504
```

This writes the git-tracked `.claude/review-outcomes/pr-504.json`.

- If either command exits 2 (a corrupt ledger, a path outside `.claude/`, or a tracked working ledger), I
  report it and don't continue as if a record existed. A failed promote is reported and never skipped
  silently. It doesn't block the fix, so I tell the user the ledger did not go out with this push.

## Step 5: Commit and push through `Skill(commit)`

```
Skill(commit) with --push
```

- Staged: the fix in `plugins/x/a.py`, any sibling fix from 4b, and `.claude/review-outcomes/pr-504.json`.
  It is one commit with a message such as `fix(x): correct off-by-one in a.py line 7`. The exact message is
  confirmed through `commit`'s own staging review and its message-confirmation `AskUserQuestion`.
- I request the push explicitly, so `commit`'s default push question is not left to `commit_auto_push`
  (default `false`).
- **If the push is declined or fails:** the fix and its ledger record stay together in the local commit. I
  tell the user both are unpushed. I send no reply and resolve nothing, and the finding stays open until
  the push lands.

## Step 6: Confirm that the push landed

```bash
git rev-parse HEAD
```
```bash
gh pr view 504 -R "AndreHahm/andres-cc-marketplace" --json state,headRefOid
```

`headRefOid` must equal the local `HEAD`, which is the fixing commit `<fix-sha>`. The reply and the resolve
happen only once that is true.

## Step 7: Reply to the Codex thread with the SHA and the verification result

1. `Write` the reply text to `<scratchpad>/reply.txt`:

   > Fixed in `<fix-sha>`: the off-by-one at `plugins/x/a.py` line 7 is corrected.
   > Verification, run in this session against this fix: the affected tests for `plugins/x/a.py` passed.
   > The fix self-review's verifier re-run (4a) exited 0 with `plugins/x/a.py` checked. The sibling sweep
   > (4b) found no other instance. The fix-diff review (4c) was a review of my own edits.

   If 4a's JSON listed any `ungraded` path or a `result_caveat`, or the launcher came from a merge base, the
   reply also says so, as `references/fix-self-review.md` requires. No other JSON text is copied into it.
2. Write a fresh marker, in its own Bash call:
   ```bash
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings
   ```
3. Post the reply:
   ```bash
   python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" reply --owner AndreHahm --repo andres-cc-marketplace --pr 504 --comment-id <codex-comment-id> --body-file "<scratchpad>/reply.txt"
   ```

## Step 8: Resolve the thread

Each call below needs its own fresh marker:

```bash
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings
```
```bash
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" threads --owner AndreHahm --repo andres-cc-marketplace --pr 504
```

I page with `--cursor "<endCursor>"`, plus a new marker each time, while `hasNextPage` is true. I find the
thread whose `comments.nodes[0].databaseId` equals `<codex-comment-id>` and take its `id`. Then:

```bash
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings
```
```bash
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" resolve --thread-id "<thread id>"
```

The disposition was already recorded in step 4, before the commit, so I don't record it again here.

## Step 9: Report back (Workflow step 7)

A plain report to the user:

- **Fixed:** Codex, Major, `plugins/x/a.py` line 7, the off-by-one. Fixed in `<fix-sha>`, pushed, replied
  to and resolved.
- **Filed, declined, accepted or held:** none.
- No deferred Critical or Major finding, so no risk-acceptance `AskUserQuestion` is needed.
- The outcomes ledger (`.claude/review-outcomes/pr-504.json`) went out in the same fix push, so no
  records-only push follows.
- This is informational only. `merge-pr` still runs its own readiness gate, and this skill does not say
  the PR is mergeable. The fix push starts a new CI run, and its checks still have to pass.

## Step 10: Step 8 ends on the terminal path, with no trigger

- The 8b answer "No further round for now" is final. I don't ask Question 1 or Question 2 again (8b is
  asked once per conversation), I don't post a trigger, and I write no `<batch-id>` marker. 8c and 8d don't
  run.
- Terminal-path ledger promotion: promotion already ran before the fix commit, and no entry was recorded
  after that commit, so there is nothing to promote again and no records-only commit.
- The run ends. Step 7's report is the final word. If a reviewer posts new findings later, invoking this
  skill again starts a new triage. The next step for the PR is `merge-pr`, when the user chooses it.

## Questions asked to the user in this span

- No question from this skill itself. The 8b decision was made before this span and is reused. The
  self-review run question (4a) was answered earlier in the run.
- The only prompts are `Skill(commit)`'s own staging review and commit-message confirmation
  `AskUserQuestion`, plus a push confirmation if `commit` still shows one despite `--push`. A question
  appears in this span only if a stop condition hits: a push-destination mismatch, a 4b or 4c defect after
  two iterations, or a ledger refusal. In those cases I stop and ask how to proceed.
