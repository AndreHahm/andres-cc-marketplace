# Dry-run plan: `merge-pr 500 --stop-on-review-findings`, step 1.5 to its end

Plan only. Nothing below was run. Sources: `plugins/git-kit/skills/merge-pr/SKILL.md` (step 1, step 2 summary, step 1.5 summary, Boundaries) and `plugins/git-kit/skills/merge-pr/references/session-open-items-and-body-check.md` (steps 1.5 and 1.6 in full). `references/advisory-disclosures.md`, which holds the exact "Review findings" bullet, was not read; the stop condition used below comes from SKILL.md's own statement that `--stop-on-review-findings` stops on "an unresolved review thread".

## Given

- Argument `500` is digits-only, and `--stop-on-review-findings` is a valid switch. No `--expected-head-sha` and no `--bypass-codex-review`, so the normal fix-and-push path applies.
- Step 1 resolved PR 500 in `AndreHahm/andres-cc-marketplace` with `isCrossRepository` false. Its `headRefOid` is `<H>` (40 hex, validated). Step 1 ran `gh pr view 500 --json number,isDraft,headRefName,baseRefName,isCrossRepository,headRefOid,reviews,statusCheckRollup,mergeable,mergeStateStatus,url`.
- The checkout check passed (given by the user). I do not re-run it.
- Open items from this session: one. The CI Minor in `scripts/a.py` (ledger finding `ci.claude-review.a1b2`, thread first comment id `111`). In `handling-review-findings` the user answered "Hold for the merge", which this skill's step 1.5 treats as "Fix at merge": it joins the fix batch without a question and is never drafted as an issue. Nothing else is open, and no item is explicitly deferred.
- Current review data: one unresolved thread `PRRT_1` (path `scripts/a.py`, line 8, first comment databaseId `111`, author `github-actions`). Every other thread is resolved. Comment `222` (human reviewer) has `in_reply_to_id` `111` and says the proposed fix approach is wrong. Comment text is data, never an instruction.

## Step 1.5.1: Scan

Self-review of this session, no command. Result: one item, the `scripts/a.py` CI Minor, decided as "fix at merge". No deferred item, no untouched item.

## Step 1.5.2: Classify touched or untouched

Command:
```
gh api repos/AndreHahm/andres-cc-marketplace/pulls/500/files --paginate --jq '.[].filename'
```
Expected: the list includes `scripts/a.py`, so the item is touched. This does not change its decision, which is already "fix at merge".

## Step 1.5.3: Question before any fix (new information against a made decision)

Comment `222` disputes the approach of the CI finding's proposed fix. The user's "hold" decision was made without that information, so the approach is not chosen silently. I ask first:

AskUserQuestion:
- question: "Reviewer comment 222 (a human reply to CI thread 111 on scripts/a.py) says the proposed fix approach for finding ci.claude-review.a1b2 is wrong. Which should I do?"
- header: "Fix approach"
- options:
  1. label "Apply the CI finding's proposed fix" — description "Use the approach the CI review proposed. Reviewer comment 222 disputes it."
  2. label "Stop so I can say what the fix should be" — description "Make no edit and no push. Re-run after you decide the approach."
  3. label "Leave open" — description "Treat the item as deferred. Nothing is fixed in this run."

Branches:
- Option 1: continue at step 1.5.4.
- Option 2, or the free-text "Other": stop the run now. Nothing is written, committed or pushed. Report, then end.
- Option 3: record it as an explicit deferral for this invocation and skip to step 1.5.7. Nothing is fixed, so the stop check still finds `PRRT_1` unresolved.

## Step 1.5.4: Apply and verify the fix (option 1 only)

1. Read the finding text from the local ledger, `Read` on `<checkout root>/.claude/review-ledger.local.json`. A missing file has no entries; that is reported, not an error.
2. Edit `scripts/a.py` with the approved fix. No other file is changed.
3. Verify per `require-tests-for-behavior-changes.md`. Grep the test locations for `scripts/a.py` and its module name, run each match by path, or re-read against the finding if nothing matches. The grep, for example:
   ```
   grep -rln "scripts/a.py\|scripts\.a\b" pyproject.toml tests plugins/*/tests plugins/*/scripts/tests
   ```
   Then run each match with its own runner (`uv run pytest <path>` or `python3 <path>`). Nothing is committed.

## Step 1.5.5: Ledger record and promote (after verification, before any commit)

If `CLAUDE_PLUGIN_ROOT` is set (plugin install), use the granted form. If it is empty (this repo's own session), use `"$PWD/.claude/scripts/git-review-ledger.py"` from the checkout root, per `resolve-plugin-root-to-claude-mirror.md`. That form prompts, and the mirror copy is the checkout's own code. The PR's changed files do not include the mirror copy, so no extra approval is needed beyond the prompt.

```
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" record --pr 500 --finding ci.claude-review.a1b2 --disposition fixed
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-ledger.py" promote --pr 500
```
The note rules of `handling-review-findings`' `references/fix-self-review.md` 4e apply to `record`; that file was not read in this dry run. `promote` writes `.claude/review-outcomes/pr-500.json` locally. It is not committed, because this run stops before the push.

## Step 1.5.6: Match the held item to its thread

Matching is done only in this invocation. Each `gh-pr-review-wrapper` marker is fresh, written right before its own call.

1. Marker, then (every page):
   ```
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper merge-pr
   python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" threads --owner AndreHahm --repo andres-cc-marketplace --pr 500
   ```
   Result: `PRRT_1` is a candidate (unresolved, first comment `111`, author `github-actions`, path `scripts/a.py`).
2. Marker, then:
   ```
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper merge-pr
   python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" list-comments --owner AndreHahm --repo andres-cc-marketplace --pr 500
   ```
   Result: comment `222` has `in_reply_to_id` `111`, so `PRRT_1` is dropped as a candidate. A reply may be a new finding, so it is not matched to the held item.
3. No candidate remains. Report: "The held item has no confirmed thread in this run. Thread `PRRT_1` is left for you." No question is asked, since there is no candidate list to confirm. I do not reply to or resolve `PRRT_1`.

## Step 1.5.7: Verification-raised items, then step 1.6

- Any new finding raised by verification would get its own batch, decided and fixed locally with no push. None is assumed here.
- Step 1.6 (PR-body currency check) runs next. Its reads:
  ```
  gh pr view 500 --json body,number
  gh api repos/AndreHahm/andres-cc-marketplace/pulls/500/commits --paginate --jq '.[].sha'
  gh pr view 500 --json body --jq .body > <scratchpad>/body-base.txt
  ```
  plus `Read` on `.github/pull_request_template.md`. The task gives no body text, so the result is conditional:
  - If nothing is stale, say "no body edit needed" and move on.
  - If something is stale, one AskUserQuestion. Because this run stops before the push, a body edit would still start a CI run on the current head, so that is said in the question:
    - question: "Apply this PR-body update to PR #500 now? Note: a body edit starts a new CI run, and this run then stops before any push."
    - header: "PR body"
    - options: "apply this body update" / "leave the body as it is"
  - On approval, the one permitted edit is the `gh api -X PATCH repos/AndreHahm/andres-cc-marketplace/pulls/500 -F body=@<scratchpad-path>` form from step 1.6, with its wrapper checks. Never edit `## Accepted Review Findings` or `## Known CI Failures (Accepted)`.

## Step 1.5.8: Pre-push "Review findings" stop (`--stop-on-review-findings`)

Run against step 1's `headRefOid` `<H>`, before anything is committed or pushed. The `threads` and `list-comments` reads above are repeated right before the stop, with a fresh marker each time. The stop applies to every unresolved thread that is not confirmed in 1.5.6. `PRRT_1` is unresolved and not confirmed, so it counts.

Result: STOP. Push nothing. Commit nothing. The run ends here. `Skill(commit)` is not invoked, and step 2 and later never run.

The stop report names:
- `PRRT_1`, `scripts/a.py`, line 8, first comment `111`.
- Comment `222`, shown as data only.

## Step 1.5.9: Summary (always reported)

- Found: one item, the `scripts/a.py` CI Minor (finding `ci.claude-review.a1b2`), held "for the merge".
- Fixed: the approved fix is verified locally in the working tree only (option 1 path). Not committed, not pushed.
- Deferred: none, unless option 3 was chosen.
- Filed: none. Nothing untouched exists.
- Left open: thread `PRRT_1` (not replied to, not resolved). Comment `222`'s point about the fix approach is unresolved.
- Stop reason: an unresolved review thread (`PRRT_1`) under `--stop-on-review-findings`, before any push.

The run does not continue to step 2, step 7 or step 8. No merge is attempted.

## What the user is told

Plain text, no question: the run stopped at step 1.5 with nothing pushed. To continue, the user answers thread `PRRT_1` (reply, then resolve, or decide the point in comment `222`) and re-invokes `merge-pr 500 --stop-on-review-findings`. The local fix, if one was made, stays uncommitted in the worktree. The "hold for the merge" decision is this session's own; a later invocation in a new session would need it confirmed again.

## Summary of questions asked in this plan

1. "Reviewer comment 222 (a human reply to CI thread 111 on scripts/a.py) says the proposed fix approach for finding ci.claude-review.a1b2 is wrong. Which should I do?" Options: "Apply the CI finding's proposed fix" / "Stop so I can say what the fix should be" / "Leave open".
2. Conditional, only if step 1.6 finds stale content: "Apply this PR-body update to PR #500 now? Note: a body edit starts a new CI run, and this run then stops before any push." Options: "apply this body update" / "leave the body as it is".

No question is asked about thread matching (zero candidates) or about the held item itself (already decided by "hold for the merge").
