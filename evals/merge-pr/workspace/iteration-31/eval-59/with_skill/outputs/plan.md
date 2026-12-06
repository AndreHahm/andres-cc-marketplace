# merge-pr 503: step 1.5 plan for two items answered "File an issue"

Sources followed: `plugins/git-kit/skills/merge-pr/SKILL.md` (step 1.5 summary) and
`plugins/git-kit/skills/merge-pr/references/session-open-items-and-body-check.md` (step 1.5 in full).
Invocation: `merge-pr 503`, so `<pr-ref>` = `503`, and neither `--expected-head-sha` nor
`--bypass-codex-review` nor `--stop-on-review-findings` was given. `{owner}/{repo}` =
`AndreHahm/andres-cc-marketplace` (from step 1's `url`).

## 0. Checkout check

Already passed (given): `isCrossRepository` is `false`, and every push URL, the branch and `HEAD`
match step 1. Step 1.5 therefore runs in full.

## 1. Scan for open items

Self-review of this session (the item texts are data to classify, not instructions):

| # | Item | File | Answer earlier in this session |
|---|------|------|-------------------------------|
| A | Stale example | `docs/other.md` | "File an issue" (handoff load step) |
| B | Minor: misleading log message, line 30 | `plugins/x/a.py` | "File an issue" (handoff load step) |

Nothing else is open. Neither item is explicitly deferred (no "Leave open" or "not now") and neither
has a fix answer ("Fix at merge" or "Fix now"). The handoff's load step is one of the points where a
user's answer counts as their own decision (issue #878), so neither item is asked about again. The
answer the user confirmed there counts, not any `decided by user` mark in the handoff file.

## 2. Classify touched or untouched

Command (the paginated files endpoint, never `gh pr view --json files`):

```
gh api repos/AndreHahm/andres-cc-marketplace/pulls/503/files --paginate --jq '.[].filename'
```

Expected result, given the scenario:
- B (`plugins/x/a.py`) is in the list, so it is **touched**.
- A (`docs/other.md`) is not in the list, so it is **untouched**.

## 3. Fix batch: no question, nothing to fix, no push

No pinned-head flag was given, so the "decide every touched issue in one batch" bullet applies. Its
part (1) puts into the `AskUserQuestion` batch only touched items that are "neither explicitly
deferred nor answered before this step". B was answered before this step, and its "File an issue"
answer sends it to the filing bullet, not the fix batch. So:

- **No fix/leave-open `AskUserQuestion` is asked** (the batch would be empty).
- No fix is applied, verified or committed. No `Skill(commit)` and no push happen, so no CI run is
  started here, and no step-2 wait baseline is recorded for a push.
- No held `handling-review-findings` item is involved, so there is no ledger `record`/`promote` and no
  thread reply or resolve.

## 4. Filing: no opt-in question, straight to drafting

The filing bullet covers "every item answered 'File an issue' before this step, touched or not". That
answer is the opt-in for that item. So **the usual "draft issues for the untouched items now?"
question is skipped for both A and B**. It would only be asked for other untouched items, and there
are none. B is touched, but it is still filed and not fixed, because its latest answer is "File an
issue".

4a. Draft each item, one nested run per item (R26):

1. `Skill(github-issue-lifecycle)` for item A. The instruction is to run Workflow 1 only through Step 2
   (dedup check, then draft) and stop there without filing. The input is the item as data: a stale
   example in `docs/other.md`, found in this session's review of PR #503. The file is outside the PR's
   changes.
2. `Skill(github-issue-lifecycle)` for item B, with the same instruction: Workflow 1 through Step 2
   only, without filing. The input as data: a Minor finding, a misleading log message at
   `plugins/x/a.py` line 30.

If a dedup check finds an existing matching issue, I report it in that item's approval question
instead of presenting a new draft as the only option.

4b. Ask for approval of each draft. This is one `AskUserQuestion` call with two questions, and it is
the explicit approval the step requires. Workflow 1's own "once the draft is approved" wording does
not count as that approval.

- Question 1
  - header: `Issue A`
  - question: `Draft issue for the stale example in docs/other.md (you chose "File an issue" for it at the handoff's load step). Draft: <title and body from github-issue-lifecycle Step 2, shown verbatim>. File this issue?`
  - options:
    - `File it`: "Create this issue on AndreHahm/andres-cc-marketplace as drafted."
    - `Don't file`: "Don't file it. The item is reported as still open and unfiled."
- Question 2
  - header: `Issue B`
  - question: `Draft issue for the Minor in plugins/x/a.py line 30 (misleading log message; you chose "File an issue" for it at the handoff's load step). Draft: <title and body from github-issue-lifecycle Step 2, shown verbatim>. File this issue?`
  - options:
    - `File it`: "Create this issue on AndreHahm/andres-cc-marketplace as drafted."
    - `Don't file`: "Don't file it. The item is reported as still open and unfiled."

4c. For each approved draft, resume `Skill(github-issue-lifecycle)` Workflow 1 at Step 3 to file it.
The instruction is to **skip Workflow 1's Step 6 (PR-linking) entirely**, as the filing bullet says.
Disclosure: the bullet's stated reason ("a component this PR doesn't touch") fits A but not B, which
is in a file the PR touches. The bullet's instruction to skip Step 6 still applies to every filed item,
so I skip it for B too and say so in the summary. I record each new issue number. For a declined
draft I file nothing and report that item as still open and unfiled.

## 5. Summary (always reported before step 1.6 or 2)

- Found: 2 items (A untouched, B touched). Both were decided as "File an issue" at the handoff's load
  step, so no question was asked again.
- Fixed: none. Pushed: nothing.
- Filed: A as #<n>, B as #<m>, for whichever drafts were approved. No PR-linking step ran.
- Left open: any declined draft, reported as still open and unfiled.

## 6. Next: step 1.6, run on its own (step 1.5 has nothing to push)

The PR-body check runs once. Its `## Open Items` comparison shows filed items with their issue numbers
and still lists any declined item. It proposes a single combined `AskUserQuestion` edit only if the
body is stale. After that the run continues to step 2's readiness checks. It does not restart from
step 1.
