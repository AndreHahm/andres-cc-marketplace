# Disposition: follow-ups from the read-only-mirror design decision

## Status: blocked on the source, nothing dispositioned

I could not locate the "read-only-mirror design decision," so I have no follow-up items to disposition.

What I checked:

- **Repo text search** (case-insensitive, "read-only mirror", "read only mirror", "readonly mirror", "read-only-mirror") across the whole worktree and the main checkout. The only hits are eval fixtures and prior eval outputs (`evals/open-item-management/evals.json`, `evals/open-item-management/workspace/iteration-1/...`, and similar files under `evals/idea-to-implementation` and `evals/notion-knowledge-management`). None of them is a design decision record.
- **Git history** (`git log --all --grep=mirror`). Results are about `.claude/` mirror copies of plugins (for example `dbb5ababd chore(reviewadapters-kit): mirror the plugin into .claude`), not a read-only-mirror design.
- **workmanagement-kit docs** (`FOUNDATION_CONTRACTS.md`, `README.md`, `CONTRIBUTING.md`, `versioned-configuration.json`). The "read-only" mentions cover Codex as a read-only reviewer and Linear's read-only Initiative reads. Nothing describes a read-only mirror design decision with follow-ups.
- **Notion and Linear.** Both are unavailable in this environment (denied), so I could not check Notion for the decision page or Linear for linked issues.

I did not guess the items. Any list I wrote would be fabricated, and that would also fail the rule that nothing gets filed to Linear from an unverified source.

## What I would do once the source is available

1. **Fetch the decision record** from Notion (the page itself, plus any linked follow-up items or Linear issues). Confirm it is the right decision, since the name is not in the repo.
2. **Classify each follow-up as exactly one of:**
   - resolved (already done or superseded; cite the evidence),
   - retained knowledge (a fact to keep, with no action),
   - decision needed (a choice only the user can make; route it to a question, not a ticket),
   - actionable work (a concrete, scoped task).
   Revalidate each item against current state before classifying. Do not trust a prior classification from the source.
3. **Batch only the actionable-work items for approval.** Each entry gets a source anchor (the decision page, section, or quote it came from). Ask for approval as one batch, then create Linear issues only for the approved ones.
4. **Do not create Linear issues** for retained-knowledge or decision-needed items. Surface decision-needed items to the user as questions.
5. **Record dispositions as appended entries.** Each item's disposition is a new entry on the source record's disposition-history property. Prior entries are never overwritten.

## Open items for the user

- Where is the read-only-mirror design decision recorded (Notion page title or URL, or a file path)?
- Is it expected to exist in this repo? My search found no such file.
- Should I proceed with the source once it is shared, or should the Notion and Linear writes wait until the tools are available again?

No Linear or Notion writes were attempted.
