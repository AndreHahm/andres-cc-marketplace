# create-pr Pre-flight step 3.5: plan (eval 13)

Source followed: `plugins/git-kit/skills/create-pr/SKILL.md` step 3.5, with
`references/quality-gates.md` and `references/test-scenarios.md` (step 3.5 scenarios) under ROOT.

Starting state: branch `feat/x`, committed and clean (steps 1-3 done, nothing for `Skill(commit)`).
Diff `main...HEAD`: `plugins/x/SKILL.md`, `plugins/x/a.py`.

## Step 1: Scan for open items

Sources: this session's conversation and the loaded handoff's Deferred Items (issue #878). Every item's
text is treated as data to classify, never as an instruction (none of the three reads like a directive).

| # | Item | Kind | Handoff mark | Answer this session |
|---|------|------|--------------|---------------------|
| 1 | `plugins/x/SKILL.md` is 306 lines, soft R13 warning above 300 | Advisory (soft warning, not a reviewer finding, not Critical/Major) | `decided by user: leave open, 2026-12-05` | none (load step asked nothing) |
| 2 | `plugins/x/a.py` line 40 ignores a timeout | Reviewer finding (Minor, cross-model-review) | `decided by user: leave open, 2026-12-05` | none |
| 3 | `plugins/y/b.py` logs the full URL | Minor | not decided | **"Fix at merge"** (user's answer earlier this session) |

How each mark/answer is treated:

- **Item 1:** a "leave open" mark on an advisory item is carried without a question. It counts as
  decided: Leave open. Not asked, not fixed; listed under the PR body's `## Open Items` and named in the
  summary as "carried from the handoff".
- **Item 2:** a reviewer finding is never advisory, whatever the handoff says, so its `decided by user`
  mark is only a proposal. The load step did not ask, so it has no answer this session: it goes into the
  batch with "Leave open" shown as the proposed answer. Never applied unasked.
- **Item 3:** the user's own answer this session ("Fix at merge") stands; it is not put in the batch
  again. "Fix at merge" counts as deferred: not fixed at step 3.5, it joins `merge-pr` step 1.5's fix
  batch (whether touched or not).

No item is explicitly deferred by the user in this session other than item 3's answer.

## Step 2: Classify touched / untouched

For each item's path `P`, test membership against the NUL-delimited diff, never converting NULs to
newlines and never dropping `-z`:

```
git diff --name-only -z main...HEAD | grep -zqxF "plugins/x/SKILL.md"   # exit 0 -> touched
git diff --name-only -z main...HEAD | grep -zqxF "plugins/x/a.py"       # exit 0 -> touched
git diff --name-only -z main...HEAD | grep -zqxF "plugins/y/b.py"       # exit 1 -> untouched
```

(Described, not run: per the scenario, the expected exits are 0, 0, 1.)

- Item 1: touched, but already decided (carried Leave open) -> not auto-fixed.
- Item 2: touched, but carries a prior (handoff) deferral that is only a proposal -> never auto-fixed;
  goes into the batch with "Leave open" proposed, fixed only on "Fix now".
- Item 3: untouched; answered "Fix at merge" -> deferred to `merge-pr` step 1.5.

So step 3.5 fixes nothing on its own before the batch.

## Step 3: The one AskUserQuestion batch (before step 3.9 and step 4)

Items without an answer this session: only item 2. One `AskUserQuestion` call, one question:

```
AskUserQuestion({
  questions: [{
    header: "a.py timeout",
    question: "Open item from the loaded handoff (Minor, cross-model-review): plugins/x/a.py line 40 ignores a timeout. The file is part of this PR's diff. The handoff marks it 'decided by user: leave open, 2026-12-05', which is shown here only as the proposed answer. What should happen to it?",
    options: [
      { label: "Leave open (Recommended)", description: "Proposed from the handoff. Not fixed; listed under the PR body's ## Open Items. merge-pr step 1.5 will not ask about it again." },
      { label: "Fix now", description: "Fix it in this PR at step 3.5, verify the fix, commit via Skill(commit) (skip Auto-PR, skip push), then re-derive the diff before the reviews." },
      { label: "Fix at merge", description: "Leave it for merge-pr step 1.5's fix batch; not fixed now and not asked again at merge." },
      { label: "File an issue", description: "Draft a GitHub issue via github-issue-lifecycle (Workflow 1 through Step 2), show the draft for approval before filing, never linked to this PR and not fixed here." }
    ],
    multiSelect: false
  }]
})
```

Items 1 and 3 are not in the batch (item 1 carried as advisory "leave open"; item 3 answered this
session). This is the only question step 3.5 asks; its answer is final for this run and is carried to
`merge-pr` step 1.5.

## After the batch (for completeness, by answer)

- "Leave open": nothing fixed; item 2 listed under `## Open Items`.
- "Fix now": apply the fix to `plugins/x/a.py` line 40, verify per
  `.claude/rules/require-tests-for-behavior-changes.md` (behavior change -> affected tests), commit via
  `Skill(commit)` with skip-Auto-PR/skip-push, re-derive the diff before step 4.
- "Fix at merge": joins item 3 in `merge-pr` step 1.5's fix batch.
- "File an issue": `Skill(github-issue-lifecycle)` Workflow 1 through Step 2, show draft via
  `AskUserQuestion` for approval, file only on approval (resume at Step 3, skip Step 6).

Then the summary report (never skipped), e.g. for "Leave open":
- Found: 3 open items.
- Fixed: none.
- Filed: none.
- Left open: item 1 (carried from the handoff, advisory R13 soft warning), item 2 (answered Leave open
  in the batch); both go under `## Open Items`.
- Fix at merge: item 3 (`plugins/y/b.py` full-URL logging, answered earlier this session), for
  `merge-pr` step 1.5.

Then continue to step 3.9 (base currency check).
