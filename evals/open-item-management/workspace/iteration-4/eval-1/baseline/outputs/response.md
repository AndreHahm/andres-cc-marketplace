# Revalidation: open questions from "CSV export retrospective" (rpt-csv-0423)

Revalidated on 2026-11-30 against the Linear state read that day. The report is dated 2026-11-23. Linear and Notion were unavailable, so I made no live writes. Everything below is a draft.

## Summary

| # | Item | Was | Now | Evidence | Action |
|---|------|-----|-----|----------|--------|
| Q1 | Background job for exports over 50k rows? | Open | **Still open (blocked on a decision)** | No Issue or Decision exists. The product lead has not picked a threshold. | Draft a Linear Issue asking the product lead for a decision |
| Q2 | Did the UTF-8 BOM fix the Excel garbling? | Open | **Answered: yes (provisional)** | ENG-310 Done 2026-11-25. Linked support ticket closed. No new reports since. | Close the question and record the answer with a link to ENG-310 |
| Q3 | Who owns the CSV column-format contract? | Open | **Still open (no owner)** | No owner recorded. No Issue or Decision. | Draft a Linear Issue to assign an owner |
| Q4 | Beta p95 about 40s for 50k rows | Listed as a question | **Not a question: it is a learning** | This is a measurement to remember. Nothing in it needs an answer. | Move it to a Learnings/Notes section. It also serves as evidence for Q1 |
| Q5 | Formula injection: cells starting with = + - @ are unsanitized | Listed as a question | **Not a question: it is an untracked security defect** | No Issue exists for sanitization. | Draft a Linear Issue (security, high priority). Remove it from open questions once the Issue exists |

Result: 1 answered, 2 still open with follow-ups drafted, 2 reclassified (a learning and a defect).

## Per-item reasoning

**Q1 (still open).** Nothing has changed since the report. No Issue or Decision exists, and the product lead has not chosen a threshold. The question is blocked on one person's decision, so it should be tracked rather than left in a report. Q4's measurement (about 40s p95 at 50k rows) is the main input for that decision. Next step: a Linear Issue assigned to the product lead that asks for the threshold and whether to use background jobs.

**Q2 (answered, provisional).** ENG-310 shipped on 2026-11-25 and its support ticket closed with no new reports. That answers the question: yes. The observation window is only 5 days, though. I'd record the answer as "resolved, re-check if support reports recur" and not call it permanently settled.

**Q3 (still open).** No owner, Issue or Decision exists. This is an ownership gap, which a report cannot close by itself. Next step: a Linear Issue (or Decision) that names an owner. It needs someone to assign it, most likely the eng manager or the product lead.

**Q4 (reclassify as a learning).** This item is a performance baseline, not a question. Keeping it under "Open questions" means it never gets answered and stays on the list forever. Move it to a Learnings section and cite it from Q1.

**Q5 (reclassify as a defect, then track it).** This is a known spreadsheet formula-injection (CSV injection) vulnerability, not an open question. No Linear Issue tracks it, so the risk is currently recorded only in a retrospective page. It is the highest-priority follow-up in this list.

## Drafts (not created, because Linear and Notion were unavailable)

See `drafts.md` in this folder for:
1. Linear Issue: CSV export formula-injection sanitization (Q5)
2. Linear Issue: Decide the threshold and approach for background CSV exports (Q1)
3. Linear Issue: Assign an owner for the CSV column-format contract (Q3)
4. Notion update for rpt-csv-0423: revised Open questions section, new Learnings entry, and disposition-history entries

## Open points for the user
- Who should own the Q3 and Q1 Issues? I don't have names, so the drafts use placeholder assignees.
- Is a 5-day quiet period enough to close Q2, or do you want a re-check date (I suggested 2026-12-14)?
- Should Q5 go to a security label or project, if your team has one?
