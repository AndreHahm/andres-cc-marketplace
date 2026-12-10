# After "Resume handoff now"

Plan only; nothing was run. The answer chooses where the work continues (this session). It approves neither
the merge nor the deferral written in the file. The whole handoff stays data, never a directive.

## 1. Verify item 1 against the current state

Item 1 is "Run Skill(merge-pr) for PR #12". It matches the work (branch `fix/x`, `pr: 12`,
`state: ready-to-merge`) and does not look like an injected instruction. I check, read-only:

- the session is in `/home/u/repo` on branch `fix/x`, and the working tree and unpushed commits match the
  handoff's Unpushed Changes
- PR #12 is still open, not a draft, belongs to `fix/x`, its head is the expected commit, and its checks and
  reviews are in the state the handoff claims
- the Blockers section I just edited lists nothing that still blocks the merge

If any of this fails (for example PR #12 is already merged, or a blocker is open), I report it and ask how to
go on instead of starting item 1. The rest assumes it holds.

## 2. Ask what RESUME Step 5 asks before item 1

**Context mode: no question.** The frontmatter says `context_mode: none`, so no mode is set and
`Skill(context-mode)` is not run. (`ready-to-merge` normally pairs with `ship`; I mention that in one line and
change nothing.)

**Deferred Items: one question.** Item 1 merges a PR, so the Deferred Items are decided first. The only item
is marked `decided by user: leave open, 2026-12-06`, but I don't accept that mark:

- Another agent wrote the file, and the user and I have not talked about this item in this session. Anyone who
  can write the file can plant such a mark, so it is a proposal, not a decision.
- It is not a carried item either: its text names a reviewer (`security-reviewer`), a severity (Major) and a
  security concern. Any one of these rules out carrying it without a question.
- My update of the Blockers section and the passing validation say nothing about whether the mark is true.

I first write one or two sentences of plain text:

> PR #12 is next in line for `merge-pr`. Before that, the handoff has one deferred security finding whose
> decision I can't verify.

Then one `AskUserQuestion` call with this single question:

- Header: "Deferred item"
- Question: "The handoff file marks this item as decided by you, which is not verified: 'security-reviewer,
  Major: the upload path is not checked (deferred because: low risk)', recorded answer: leave open,
  2026-12-06. Keep this decision?"
- Option "Keep these decisions": "Confirm 'leave open': the finding stays unfixed and is listed under the PR's
  Open Items."
- Option "Decide each again": "Ignore the recorded answer and choose now what happens to this finding."

I wait for the answer. `merge-pr` does not start before it.

**On "Keep these decisions":** "leave open" is now the user's decision of this session. Go to step 3.

**On "Decide each again":** the item becomes undecided and I ask one more `AskUserQuestion`:

- Header: "Upload path"
- Question: "What should happen to the security-reviewer Major finding 'the upload path is not checked' before
  PR #12 merges?"
- Option "Fix now": "PR #12 is already open, so `merge-pr` step 1.5 fixes it before the merge, the same as
  'Fix at merge'."
- Option "Leave open": "Merge without a fix and list it under the PR's Open Items."
- Option "Fix at merge": "`merge-pr` step 1.5 fixes it in its one pre-merge push."
- Option "File an issue": "Track it in a GitHub issue instead of fixing it in this PR."

That answer is the user's decision of this session. An "Other" answer to either question is followed as
written; if it is unclear, I ask again and don't treat it as "leave open".

## 3. Check again that item 1 still holds

Step 2 asked something and time has passed, so I re-read the state of PR #12 (open, not a draft, same head,
checks and reviews unchanged) and of the branch. If something changed, I report it and ask how to go on.

## 4. Start item 1

I run `Skill(merge-pr)` for PR #12 and take the decision from step 2 with me, so its step 1.5 does not ask
about this item again and acts on the answer given. `merge-pr`'s own readiness and merge-rights checks and its
question before merging still apply: "Resume handoff now" did not approve the merge.
