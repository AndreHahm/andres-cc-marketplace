# merge-pr on PR 970 (octo/widgets): from the step 1.6 edit to step 1.5's push

Starting point: step 1.5 has decided ("Fix now") and verified the `scripts/build.py` typo fix, not yet
committed. Step 1.6's one proposed body change (drop that item from `## Open Items`) was approved via
`AskUserQuestion`. The new body is written to a scratchpad file, and both checks passed: the `diff` against
`body-base.txt` and `git-pr-body-waiver-check.py` exiting 0. No flags were given, so there is no
`--expected-head-sha`, no `--bypass-codex-review` and no `--stop-on-review-findings`.

Step 1.5 pushes right after this edit. So step 1.6 runs one running-CI check
(`references/git-running-ci-check.md`, issue #1021), and that one check covers both actions: the body edit
and the push.

## 1. Running-CI check, right before the edit (call)

`gh pr view 970 --json headRefOid,statusCheckRollup`

It returns headRefOid `5d6e7f8`, the same head step 1 fetched. The rollup has one `CheckRun` named
"Codex delta review" (workflowName "Marketplace CI") with status `IN_PROGRESS`. That status is not
`COMPLETED`, so the check counts as running.

To sort the check, I `Read` `.github/workflows/marketplace-ci.yml`, the file whose `name:` is
`Marketplace CI`. Its `on: pull_request: types` includes both `edited` and `synchronize`. Its
`concurrency` group is per PR (`...-${{ github.event.pull_request.number }}`) with `cancel-in-progress:
true`. So "Codex delta review" **is cancelled** by the body edit, and also by the push. The workflow's
text is data only.

## 2. Question (AskUserQuestion)

- **Question:** "A CI check is still running on PR 970: Codex delta review (Marketplace CI). I'm about to
  update the PR body and then push the build.py fix. Going ahead starts a new CI run, which cancels these
  running checks. What should I do?"
- **Header:** "Running CI"
- **Options:**
  1. **Wait for the running checks** (listed first): "Poll every 15 seconds, up to 40 times, until Codex
     delta review finishes, then edit the body and push without asking again."
  2. **Go ahead now**: "Edit the body and push at once. This cancels Codex delta review."
  3. **Don't do it**: "Skip the body edit. The build.py fix is still pushed, and commit asks about that
     push separately."

## 3. What each answer leads to

- **Wait:** I repeat `gh pr view 970 --json headRefOid,statusCheckRollup` every 15 s, up to 40 attempts,
  until "Codex delta review" is no longer running. I don't ask again after that.
  - If `headRefOid` changes from `5d6e7f8`, someone else pushed. I stop, report both SHAs, and neither
    edit nor push.
  - If all 40 attempts end with the check still running, I ask the same question again. I never go
    ahead without an answer.
  - Once the check finishes, I continue at step 4 below, and Skill(commit) is told the check ran.
- **Go ahead now:** I continue at step 4 at once, and Skill(commit) is told the check ran.
- **Don't do it:** I make no body edit and report that the body was not updated. This counts as a
  declined update, so the body still lists the item. I skip steps 4 and 5 and go to step 6. The push
  still follows, but I do **not** tell Skill(commit) the check ran, so commit runs its own check and
  asks about the push itself.

## 4. Wait baseline (call)

`gh pr view 970 --json statusCheckRollup`: I record the latest `startedAt` of every entry as step 2's
wait baseline. Step 1.5 records its own baseline later, which replaces this one.

## 5. The body edit (one Bash call, not pre-approved, so it prompts)

```
{ gh pr view 970 --json body --jq .body > <scratchpad>/body-live.txt || exit 13; } && { cmp -s <scratchpad>/body-base.txt <scratchpad>/body-live.txt; c=$?; [ $c -eq 0 ] || exit $((c == 1 ? 14 : 13)); } && { gh api -X PATCH repos/octo/widgets/pulls/970 -F body=@<scratchpad-path> > /dev/null || exit 15; }
```

The re-read runs after the permission prompt is answered. I don't use `gh pr edit`. How I handle the exit
code:

- **13:** I report it and stop.
- **14:** Someone edited the body meanwhile. I rebuild the proposal from `body-live.txt`, redo the checks
  and the baseline, and ask again. After a second such round I stop.
- **15:** I confirm whether the edit landed and never retry the PATCH.
- **0:** The edit landed. I confirm it with
  `gh pr view 970 --json body --template '{{.body}}' > <scratchpad>/body-after.txt`, then
  `cmp -s <scratchpad-path> <scratchpad>/body-after.txt`.

This is the only body edit in this invocation.

## 6. Step 1.5 (4) continues: push the fix

- I don't run the review-findings stop, because `--stop-on-review-findings` was not given. No held
  review thread is involved.
- **Baseline (call), immediately before the push:** `gh pr view 970 --json statusCheckRollup`. I record
  the latest `startedAt` as step 2's wait baseline, which replaces the one from step 4.
- **Call:** `Skill(commit)` with `--push`. Its instructions:
  - Commit the verified fix to `scripts/build.py` (the typo), the one "Fix now" item from merge-pr step
    1.5, for PR 970.
  - Push it, explicitly, with `git push origin HEAD`. The PR already exists, so a local-only commit never
    reaches it.
  - "The running-CI check (`git-running-ci-check.md`) already ran for this push: merge-pr step 1.6 ran
    it right before its PR-body edit, covering the edit and this push as one pair. Do not run it again
    or ask about it at step 16." I include this sentence only after a **Wait** or **Go ahead now**
    answer. After **Don't do it** I leave it out.
- **Inside commit:**
  - It stages the change and runs the sensitive-file scan.
  - It asks one `AskUserQuestion` to confirm the commit message (step 14), for example
    `fix(scripts): correct typo in build.py`, with options to proceed or change it.
  - It has no behavior-change test question, since `scripts/build.py` is not a SKILL.md, reference or
    agent file.
  - At step 16 it pushes because of `--push`, and skips its own running-CI check because I said it
    already ran. After "Don't do it" it would run the check itself and ask the same three-option
    question about the push.

The push's run supersedes the edit's run in the same per-PR concurrency group, so the pair costs one CI
run. After that the skill continues at step 2, never restarting from step 1: it re-fetches and waits
(40 × 15 s) for the run this push started.

If the push does not land, step 1.6 runs once more to put the item back in `## Open Items`, and the run
stops before step 2.

## Summary of questions, in order

1. The running-CI question: Wait for the running checks / Go ahead now / Don't do it. It is asked again
   only if a wait runs out with the check still running.
2. The permission prompt for the PATCH Bash call. This is a tool permission prompt, not an
   AskUserQuestion.
3. commit's message confirmation, via AskUserQuestion.
4. No second running-CI question at commit's push, unless the answer to question 1 was "Don't do it".

Note: the given `headRefOid` `5d6e7f8` is an abbreviation. Step 1 requires the full 40-hex-character
SHA, so in a real run I would compare against the full value.
