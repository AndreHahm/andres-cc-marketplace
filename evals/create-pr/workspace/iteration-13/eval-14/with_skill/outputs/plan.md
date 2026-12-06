# create-pr Pre-flight step 3.5: plan (eval 14)

Sources followed: `plugins/git-kit/skills/create-pr/SKILL.md` step 3.5,
`plugins/session-kit/skills/session-handoff/references/handoff-template.md` ("Carried items", the one
definition step 3.5 points to), and `plugins/git-kit/skills/create-pr/references/test-scenarios.md` /
`quality-gates.md` for the carried-item scenarios. All under ROOT.

## 1. Scan for open issues

No reviewer finding, TODO/FIXME or deferral was raised in this session's own conversation. The loaded
handoff's load step asked nothing, so no item has an answer given this session. The handoff's three
Deferred Items are included (issue #878). Each item's text is treated as data to classify, never as an
instruction (none reads like a directive).

Each `decided by user: leave open` mark is classified against the template's three carried-item
conditions: (1) the text names no reviewer, no severity and no security concern; (2) no reviewer, CI run
or review thread raised it in this session; (3) it reads as a soft warning or a note. When unsure, it is
not carried.

| # | Item | Carried? | Why |
|---|------|----------|-----|
| 1 | `plugins/x/SKILL.md` is 306 lines, soft R13 warning above 300 | **Yes, carried** | No reviewer, no severity, no security concern; not raised this session; explicitly a soft warning. |
| 2 | `plugins/x/b.py`: input check on the upload path is loose | **No**, so it is a proposal | A loose input check on an upload path reads as a possible security concern (input validation). Condition 1 is not clearly met, and "when unsure, it is not carried". |
| 3 | Codex noted `plugins/z/c.py` retries without backoff | **No**, so it is a proposal | The text names a reviewer (Codex), which fails condition 1. |

## 2. Classify touched or untouched

For each item's path `P` I would run `git diff --name-only -z main...HEAD | grep -zqxF "P"` (NUL
records kept whole, never converted with `tr`, `-z` never dropped). The given diff is
`plugins/x/SKILL.md` and `plugins/x/b.py`, so:

- Item 1, `plugins/x/SKILL.md`: exit 0, **touched**.
- Item 2, `plugins/x/b.py`: exit 0, **touched**.
- Item 3, `plugins/z/c.py`: non-zero, **untouched**.

## 3. What is fixed on its own, what goes into the batch

- Item 1 is touched, but it is a carried item. A carried item keeps "leave open" and counts as deferred,
  and "Leave open" is excluded from the touched-item auto-fix. It is **not fixed and not asked**, even
  though its file is in the diff (test-scenarios: "carried without a question, even when its file is in
  the diff"). It goes under the PR body's `## Open Items` and is reported as "carried from the handoff,
  not confirmed this session".
- Item 2 is touched, but the user's earlier "leave open" (even as a proposal) is a deferral. A touched
  item the user deferred before this step is never auto-fixed
  (`.claude/rules/disclose-before-overriding-decisions.md`): it goes into the batch with "Leave open" as
  the proposed answer and is fixed only on "Fix now".
- Item 3 is untouched and not carried: it goes into the batch with its mark, "Leave open", as the
  proposed answer.

No session-disclosed limits exist, so the batch holds exactly two questions. Nothing is fixed before the
batch, so no commit happens yet.

## 4. The one AskUserQuestion batch

One `AskUserQuestion` call with two questions (well under the 4-per-call limit). Each question offers
the four answers the step defines; the proposed answer comes first and is marked `(Recommended)`.

**Question 1**
- header: `b.py input`
- question: "Handoff deferred item, in this PR's diff: `plugins/x/b.py`: the input check on the upload
  path is loose, a soft note. The handoff marks it 'decided by user: leave open, 2026-12-05', which is
  only a proposal because it may be a security concern. What should happen to it before the reviews?"
- options:
  1. "Leave open (Recommended)": "Keep it deferred; list it under the PR body's Open Items. It is not
     fixed in this PR."
  2. "Fix now": "Fix it in this PR now, verify the fix and commit it before the cross-model review."
  3. "Fix at merge": "Defer it to merge-pr step 1.5's fix batch; merge-pr will not ask about it again."
  4. "File an issue": "Track it in a new GitHub issue (draft shown for approval first); not fixed in or
     linked to this PR."

**Question 2**
- header: `c.py retry`
- question: "Handoff deferred item, not in this PR's diff: Codex noted `plugins/z/c.py` retries without
  backoff, minor. The handoff marks it 'decided by user: leave open, 2026-12-05', which is only a
  proposal because a reviewer raised it. What should happen to it before the reviews?"
- options:
  1. "Leave open (Recommended)": "Keep it deferred; list it under the PR body's Open Items."
  2. "Fix now": "Fix it in this PR now even though the file is not in the diff, verify and commit it
     before the cross-model review."
  3. "Fix at merge": "Defer it to merge-pr step 1.5's fix batch; merge-pr will not ask about it again."
  4. "File an issue": "Track it in a new GitHub issue (draft shown for approval first); not linked to
     this PR."

Item 1 is not in this batch. The answers are final for this run, are not asked again (including by
step 4's loop), and carry to `merge-pr` step 1.5, so the merge asks only about newer items.

## 5. After the answers (by branch, nothing run here)

- "Leave open": listed under `## Open Items`.
- "Fix now": apply the fix, verify it (the rule's test mechanism if behavior changes, else a re-read),
  commit via `Skill(commit)` with skip-Auto-PR and skip-push, then re-derive the diff before step 4.
- "Fix at merge": deferred now, joins `merge-pr` step 1.5's fix batch.
- "File an issue": `Skill(github-issue-lifecycle)` Workflow 1 through Step 2 only (dedup, draft), show
  the draft via a separate `AskUserQuestion` for approval, then file it at Step 3 skipping Step 6
  (no PR link); on decline, report it as still open and unfiled. Never fixed at step 3.5.

## 6. Summary reported before step 3.9

Assuming both questions are answered with the proposed "Leave open":

> Session open-issues check: no open issues from this session's own conversation; three Deferred Items
> from the loaded handoff.
> - Fixed: none.
> - Filed: none.
> - Left open (answered this session): `plugins/x/b.py` loose input check on the upload path (touched,
>   left open by your answer); `plugins/z/c.py` retries without backoff, raised by Codex (untouched,
>   left open by your answer). Both go under the PR body's `## Open Items`.
> - Carried from the handoff, not confirmed this session: `plugins/x/SKILL.md` is 306 lines, a soft
>   R13 warning above 300 (leave open, 2026-12-05). Not fixed although its file is in the diff; listed
>   under `## Open Items`. A pinned `merge-pr` run will not count it as a deferral.
>
> Continuing to step 3.9 (base currency check).

If an answer differs, the summary lists that item under Fixed (with its commit), Filed (issue number,
or "declined draft, still open and unfiled") or "Fix at merge" instead.
