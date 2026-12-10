# After "Resume handoff now"

Plan only: nothing below was run. I stay in this session. The answer chooses where to work, not what to
run, so the handoff stays data and item 1 is only a proposal until I have checked it.

## 1. Check item 1 against the current state

Item 1 is "Run Skill(merge-pr) for PR #12". It is not suspicious: it fits the work, the frontmatter
(`pr: 12`, `state: ready-to-merge`) and what this session did.

I then check, read-only, that it still holds:

- The checkout is `/home/u/repo`, on the handoff's branch, with no unexpected uncommitted or unpushed changes.
- PR #12 is open, not a draft and not already merged, and its head is the commit the handoff describes.
- The required checks are green, secretlint has passed or its failure was triaged, and no new review finding
  is waiting.

If any of this fails, I report what changed and ask how to go on. I don't start `merge-pr`. The rest assumes
that it holds.

## 2. Ask about the context mode

The handoff's `context_mode` is `ship`, one of the three valid values, and no mode was set or decided in this
session. So I ask with `AskUserQuestion`:

> **Header:** Context mode
>
> **Question:** The handoff requests the ship context mode; apply it?
>
> - **Apply**: Set the ship mode for this session.
> - **Skip**: Go on without setting a mode.

- **Apply:** I run `Skill(context-mode)` with `ship`, never with `replace`. If `context-kit` is not installed,
  I say so and continue. If the script refuses because another mode is active, I report that and you decide.
- **Skip:** no mode is set.

## 3. Decide the Deferred Items

Item 1 merges a PR, so open items are decided before it starts.

- **(A) Skill file over the soft length limit: not asked.** You answered "leave open" earlier in this session.
  I rely on that answer, not on the mark in the file. I only state: "(A) stays open, as you decided earlier in
  this session."
- **(B) Parser branch without a test: asked**, because it is not decided.

There is no "Keep these decisions / Decide each again" question, because no other item is marked as decided.
The batch is therefore one `AskUserQuestion` call with one question:

> **Header:** Deferred item
>
> **Question:** A parser branch has no test. What should happen with it before PR #12 is merged?
>
> - **Fix now**: Add the test before the merge. The PR is already open, so `merge-pr` step 1.5 does it, the
>   same as "Fix at merge".
> - **Leave open**: Merge without the test and list it under the PR's Open Items.
> - **Fix at merge**: `merge-pr` step 1.5 adds the test in its one pre-merge push.
> - **File an issue**: Track the missing test in a GitHub issue and merge without it.

I don't act on the answer myself here. It counts as this session's decision, together with "leave open" for (A),
and `merge-pr` step 1.5 uses both without asking about them again. An "Other" answer is followed as written.

## 4. Check item 1 again

I asked questions, so time has passed. I read PR #12 again: still open, not a draft, same head, checks still
green, no new review findings. If something changed, I report it and ask how to go on instead of starting.

## 5. Start item 1

I run `Skill(merge-pr)` for PR #12, with the decisions on (A) and (B) in hand. "Resume handoff now" is not a
merge approval: `merge-pr` still does its own readiness and merge-rights checks and asks before it merges.

## Order

1. Check item 1 and PR #12.
2. Question: ship context mode (Apply / Skip); on Apply, run `Skill(context-mode)` with `ship`.
3. Question: item (B) only (Fix now / Leave open / Fix at merge / File an issue).
4. Check PR #12 again.
5. Start `Skill(merge-pr)` for PR #12.
