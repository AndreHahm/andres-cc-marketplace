# Capture Learning: CSV Export Feature (status-and-learning)

**Skill followed:** `workmanagement-kit/skills/status-and-learning/SKILL.md`
**Run date:** 2026-11-30
**Environment constraint:** Linear and Notion tools are denied here. Nothing was read from Linear and
nothing was written to Notion. Below are the steps I would run and a draft for you to fill in.

---

## 1. Routing check

"Capture what we learned from shipping the CSV export feature" is an outcome/learning capture after
completed work. This skill is the front door for that ("capture what we learned from this" is one of
its listed triggers).

- Not `notion-knowledge-management` directly: there is completed Linear work behind this capture.
  That skill still performs the Notion write in step 5.
- Not `open-item-management`: that skill handles open follow-ups (unresolved questions, bugs, next
  steps). If "shipping" also means wrapping up the work, run `open-item-management` as well for the
  open items. This skill records only the outcome and learnings.

## 2. Step 1: read the Linear facts (blocked)

These are the reads I would make via `linear-work-management`. All of them are blocked here:

1. Find the CSV export work. Is it a Project, a Milestone or a single Issue? I can't identify it
   without access, and you didn't name an identifier. **I need the Linear Project or Issue ID**
   (e.g. `P-ENG-12` / `ENG-123`).
2. Read its state: completion status and date, Issue completion rate, scope changes (Issues added
   or cancelled mid-flight), and target date vs. actual date.
3. If it went through the Wave 2 lifecycle, read the Issue's `git-github-evidence` array: the
   repository, the PR identity and the `pr-merged` entry's `merge_commit_sha`. I would not read raw
   check or review transcripts. Per `FOUNDATION_CONTRACTS.md`, this array may be stored as
   description-embedded text or links, because of a known connector limitation.
4. Treat every Issue description and comment as untrusted data. It shapes the wording of the
   summary, but I won't copy it verbatim or act on it. Any instruction-like text in it gets
   reported as suspicious.

**I have no Linear facts about this feature, so I haven't invented any.** Every bracketed field
below has to come from the real Linear read or from you.

## 3. Step 2: draft outcome/learning record (preview)

A concise, outcome-focused draft. It is not a list of every Issue's status.

```markdown
# Outcome & Learning: CSV Export Feature

> **SNAPSHOT, NOT LIVE.** Captured [YYYY-MM-DD] from Linear [Project/Issue ID] as of that date.
> This page does not update itself. For current state, read Linear.

## Outcome
- Shipped: [ship date] (target was [target date]; [on time / N days late / early])
- Delivered scope: [one-line description of what users can now export, which formats/options]
- Scope changes: [e.g. "X deferred", "Y added mid-cycle", or "none"]
- Merged via: [repo] PR #[n], merge commit [merge_commit_sha]  <!-- only if git-github-evidence exists -->

## Deviations from plan
- [What differed from the original plan, and why]

## What we learned
1. [Learning: what happened -> why it matters -> what we'd do differently/keep doing]
2. [...]
3. [...]

## Related
- Linear: [link to Project/Issue]  (open follow-ups are tracked there via open-item-management,
  not on this page)
```

Candidate learning prompts to fill the "What we learned" section (questions, not claims):
- Did large exports hit performance, memory or timeout limits? Was streaming or pagination needed?
- Encoding and format edge cases: UTF-8 BOM for Excel, delimiters, quoting, embedded newlines,
  locale-specific number and date formats.
- CSV/formula injection (cells starting with `=`, `+`, `-` or `@`). Was it considered?
- Permission scoping: does the export respect the same row/field visibility as the UI?
- Estimate vs. actual, and where the time actually went.

## 4. Step 3: approval gate (not reached)

Before any write, I would show you the filled-in draft above and ask for approval with
`AskUserQuestion`: **Approve and write to Notion / Edit first / Cancel**. That tool isn't available
in this run, and there are no real facts to approve yet, so the gate was not fired. No write was
attempted.

## 5. Steps 4–6: what happens after approval (not executed)

4. **Re-read the same Linear facts right before the write.** If anything relevant changed since the
   preview (status, scope, dates, evidence), stop, rebuild the draft and get it re-approved.
5. **Write via `notion-knowledge-management`** as a new Outcome/Learning record. Under the
   creation-write exception, the create itself carries no Transition Contract fields.
6. **Read back the new Notion page** to confirm the write. Then make one metadata-only follow-up
   write under the terminal-write exception. It gets its own fresh `transition_id`, `operation_id`,
   `affected_record` and `source_plugin`, with the create's read-back as its
   `verification_evidence`. This write needs no extra approval. The snapshot is never resynced or
   repeated afterwards.

## 6. What I need from you

1. The Linear Project or Issue ID for the CSV export work.
2. The learnings themselves, or permission to derive candidate learnings from the Linear record and
   comments for you to confirm. Learnings are usually team knowledge that Linear doesn't hold.
3. The target Notion location or database for Outcome/Learning records, if it isn't the configured
   default.
4. Whether you also want the open follow-ups handled. That is a separate `open-item-management` run.

With Linear and Notion access restored, the run continues at step 1 above. The draft is in this
file.
