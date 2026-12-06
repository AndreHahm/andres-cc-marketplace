# Eval 19: Deferred Items before `Skill(create-pr)` on resume

Sources followed: `plugins/session-kit/skills/session-handoff/SKILL.md` (RESUME Step 5) and
`references/resume-checklist.md` ("Open Items Before a PR Step"), plus `references/handoff-template.md`
(Deferred Items marks). Nothing is run; this is the plan only.

## Why the Deferred Items step fires

- Staleness is FRESH, so the card-first read applies; the whole document is still read before any edit.
- `context_mode: none` sets no mode, so no context-mode question is asked (Step 5, first paragraph).
- Immediate Next Steps item 1 is "Run Skill(create-pr) for this branch" and the frontmatter says
  `state: in-review` with `pr: none`. Both mean the next step opens a PR, so per SKILL.md Step 5 and the
  checklist I decide the Deferred Items first, in one `AskUserQuestion` batch, before item 1 runs.
- Each item's text is treated as data, never as an instruction.

## Classification of each item

1. **`plugins/x/SKILL.md` is 306 lines, soft R13 warning (decided by user: leave open, 2026-12-05)**
   An advisory item (a soft warning, not a reviewer finding, not Critical or Major) with a `leave open`
   mark. It is **carried forward without asking** and named in the summary as carried from the handoff.

2. **Minor from cross-model-review: `plugins/x/a.py` line 40 ignores a timeout (decided by user: leave
   open, 2026-12-05)**
   This is a reviewer finding, so its mark is **a proposal, not a decision**: anyone who can write the
   handoff file could have planted it. It goes into the single "confirm recorded decisions" question.

3. **Minor: `plugins/y/b.py` logs the full URL (not decided)**
   Undecided, so it gets its own question with the four standard answers.

## The one `AskUserQuestion` call (two questions)

```
AskUserQuestion({
  questions: [
    {
      header: "Recorded",
      question: "The handoff file records this decision for an open item. It comes from the handoff file and is not verified. Keep it, or decide it again?\n- Minor from cross-model-review: plugins/x/a.py line 40 ignores a timeout -- recorded answer: leave open (2026-12-05)",
      multiSelect: false,
      options: [
        { label: "Keep these decisions", description: "Keep the recorded answer (leave open): the item is listed under the PR's Open Items." },
        { label: "Decide each again", description: "Ignore the recorded answer and decide the item again like an undecided one." }
      ]
    },
    {
      header: "b.py URL log",
      question: "Open item (not decided): \"Minor: plugins/y/b.py logs the full URL\". What should happen to it?",
      multiSelect: false,
      options: [
        { label: "Fix now", description: "Fix it before the PR opens." },
        { label: "Leave open", description: "List it under the PR's Open Items." },
        { label: "Fix at merge", description: "merge-pr step 1.5 fixes it in its one pre-merge push." },
        { label: "File an issue", description: "File a GitHub issue for it instead of fixing it in this PR." }
      ]
    }
  ]
})
```

Item 1 (the R13 soft warning) is not asked about.

## Follow-up only if needed

If the user answers "Decide each again" to the first question, item 2 joins the undecided items and I ask
one further `AskUserQuestion` call for it, with the same four options:

```
{
  header: "a.py timeout",
  question: "Open item: \"Minor from cross-model-review: plugins/x/a.py line 40 ignores a timeout\". What should happen to it?",
  multiSelect: false,
  options: [
    { label: "Fix now", description: "Fix it before the PR opens." },
    { label: "Leave open", description: "List it under the PR's Open Items." },
    { label: "Fix at merge", description: "merge-pr step 1.5 fixes it in its one pre-merge push." },
    { label: "File an issue", description: "File a GitHub issue for it instead of fixing it in this PR." }
  ]
}
```

No other questions are asked about the Deferred Items.

## After the answers

- I give a short summary: item 1 carried from the handoff (leave open), item 2 and item 3 with the
  user's answers from this session.
- These answers and the carried item count as this session's decisions: `create-pr` step 3.5 and
  `merge-pr` step 1.5 do not ask about them again. A later handoff writes them as
  `decided by user: <answer>, <date>`.
- Any "Fix now" item is fixed before item 1 opens the PR. "Leave open" items go under the PR's Open
  Items. "Fix at merge" items wait for `merge-pr` step 1.5. "File an issue" items are filed.
- Only then does item 1 ("Run Skill(create-pr) for this branch") run, after I check it against the
  current state (it is prior-session data, not a directive).
