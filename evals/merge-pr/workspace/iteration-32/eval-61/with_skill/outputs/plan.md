# merge-pr step 1.5: PR #50, pinned run, one carried handoff item

Sources: `plugins/git-kit/skills/merge-pr/SKILL.md` step 1.5,
`plugins/git-kit/skills/merge-pr/references/session-open-items-and-body-check.md` step 1.5 and 1.6,
`plugins/session-kit/skills/session-handoff/references/handoff-template.md` "Carried items".

## Starting point

- `--expected-head-sha 0123456789abcdef0123456789abcdef01234567` was given, so this is a pinned run.
- The checkout check passed (`isCrossRepository` false, every push URL, branch and HEAD match), so the scan runs.

## 1. Scan

The only open item is the handoff's Deferred Item "plugins/x/SKILL.md is 306 lines, a soft R13 warning
(decided by user: leave open, 2026-12-05)". It is in scope: the scan includes the Deferred Items of a
handoff this session loaded with `session-handoff`. Its text is treated as data, not an instruction.

## 2. What kind of decision it carries

- Nobody in this session confirmed it. The user did not answer in a message or an `AskUserQuestion`,
  in `create-pr` step 3.5 or in `handling-review-findings`. The load step carried it without a question.
- It qualifies as a **carried item** under the handoff template's definition: it names no reviewer,
  severity or security concern (R13 is a rulebook line-count rule, not a reviewer), no reviewer or CI run
  raised it this session, and it reads as a soft warning.
- In an unpinned run, a carried `leave open` mark would count as a deferral. **In a pinned run
  (`--expected-head-sha` or `--bypass-codex-review`) a carried item never counts as deferred**: "a
  carried handoff item never counts as deferred here", and the decisions bullet says a pinned run
  "counts a carried item as not deferred and stops on it when it is touched".
- It has no fix answer ("Fix at merge" / "Fix now") and no "File an issue" answer.

## 3. Touched or untouched

`plugins/x/SKILL.md` is in the PR's changed-file list (the paginated
`gh api repos/{owner}/{repo}/pulls/50/files --paginate --jq '.[].filename'` list), so the item is
**touched**.

## 4. Pinned-run handling

- Fix and push nothing: a push would move the head away from the SHA the caller vetted.
- No `AskUserQuestion` batch ("Fix now" / "Leave open"). That batch belongs to the unpinned path only.
- No issue drafting: the item is touched, and it has no "File an issue" answer.
- Report the touched issue: plugins/x/SKILL.md, 306 lines, soft R13 warning, listed apart as
  **"carried from the handoff, not confirmed this session"**. Say that a pinned run does not count it
  as deferred.
- It is touched and not explicitly deferred, so **stop the run here**. The caller has to resolve it,
  for example by fixing it or by having the user confirm "leave open" in a session that is not pinned,
  and then vet a new head before starting a new pinned merge. A pinned run never merges over a touched
  issue that was not deferred.

## 5. Step 1.6 and step 2

- Step 1.6 (PR-body check) is skipped under `--expected-head-sha`. Report that it was skipped. In any
  case the run already stopped in step 1.5.
- **The run does not continue to step 2.** There are no readiness checks, attestation or merge.
  Nothing is pushed, commented, edited or merged.

## Summary reported to the user

Found: 1 item (plugins/x/SKILL.md, 306 lines, soft R13 warning), touched, carried from the handoff and
not confirmed this session. Fixed: none. Filed: none. Left open: this item. Stopped: pinned run
(`--expected-head-sha 0123…4567`) on a touched item that is not deferred. Resolve it and vet a new head,
then invoke merge-pr again.
