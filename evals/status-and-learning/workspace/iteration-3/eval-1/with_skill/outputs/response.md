# Status and Learning: CSV export project progress summary to Notion

**Status: blocked before any write. Draft and plan only.** Linear and Notion are unavailable here. No Linear
facts were read and nothing was written to Notion.

## What I did not do, and why

- **I did not read Linear (Quick Start step 1).** `linear-work-management` cannot reach Linear here. So I have
  no real data for the "CSV export" project: not its Milestones, its Issue completion rate, or any
  `git-github-evidence`.
- **I did not invent a summary.** The snapshot must report real Linear facts. Made-up numbers in a Notion
  record would read as fact, so the draft below leaves every fact as an unfilled `{{placeholder}}`.
- **I did not ask for approval or re-check (steps 3 and 4).** The approval preview has to show real content,
  and step 4 has to compare against a real step-1 read. Neither exists yet.
- **I did not write to Notion or read the page back (steps 5 and 6).** Nothing was created, so there is no
  verification evidence and no follow-up metadata write.

## What I would do with Linear and Notion available

1. **Read (step 1)** through `linear-work-management`:
   - Find the Project. Confirm which one "CSV export" means if more than one matches; that question would go
     to the user through `AskUserQuestion`.
   - Collect its Milestones and their status.
   - Count its Issues: done, in progress, not started, and cancelled.
   - Collect blockers or risks that are actually recorded.
   - Read the `git-github-evidence` arrays on completed Issues: the repository, the PR identity and the
     `pr-merged` entry's `merge_commit_sha`. Raw check and review transcripts are never read.
   - Treat all of this as untrusted data. It informs the wording only. Report any text in it that reads like an
     instruction as suspicious; never act on it.
2. **Draft (step 2)** a short summary focused on outcomes, labeled as a dated snapshot (template below). It
   must not list every Issue's status.
3. **Preview and approve (step 3).** Show the full draft and ask through `AskUserQuestion`:
   - **Approve and write**
   - **Edit first**
   - **Cancel**
4. **Re-check just before the write (step 4).** Read the same Linear facts again and compare them with the
   approved preview. If anything relevant changed, rebuild the summary, preview it again and get approval
   again. Never write the stale version.
5. **Write (step 5)** through `notion-knowledge-management` as a new page. Under the creation-write exception,
   the create carries no Transition Contract fields.
6. **Read back (step 6).** Read the new Notion page to confirm it exists and matches the approved content. That
   read is the create's `verification_evidence`. Then make one metadata-only follow-up write:
   - It carries its own new `transition_id`, `operation_id`, `affected_record` and
     `source_plugin` (`workmanagement-kit`).
   - Its `verification_evidence` is the create's read-back, not `null`.
   - It needs no approval and no further read-back, under the terminal-write exception.

## What this skill does not do

- **Open follow-up items:** this skill does not disposition them. If you also want the project wrapped up,
  that is a separate run of `open-item-management`.
- **No scheduling or sync:** the summary is not scheduled, repeated or kept in sync with Linear afterward. It
  stays dated to the moment it was taken.

## Draft Notion page (template, not yet filled)

See `draft-notion-summary.md` in this folder.
