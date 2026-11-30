# Drafts (not submitted: Linear and Notion unavailable on 2026-11-30)

## 1. Linear Issue (Q5): highest priority
**Title:** Sanitize CSV export cells against spreadsheet formula injection
**Priority:** High (security)
**Labels:** security, csv-export
**Description:**
CSV exports write cells that start with `=`, `+`, `-` or `@` without sanitizing them. When the file is opened in Excel or Sheets, those cells can be run as formulas (CSV/formula injection).
Source: Notion "CSV export retrospective" (rpt-csv-0423), open question Q5.
**Acceptance criteria:**
- Any cell value that starts with `=`, `+`, `-` or `@` (and tab or CR) is escaped, for example by prefixing a single quote, consistent with the OWASP CSV-injection guidance.
- Legitimate negative numbers are handled deliberately (decide whether to keep numeric cells unescaped).
- Tests cover each leading character.

## 2. Linear Issue (Q1)
**Title:** Decide: run large CSV exports (over 50k rows) as a background job?
**Assignee:** <product lead>
**Description:**
Open since the CSV export retrospective (rpt-csv-0423, Q1). No threshold has been chosen yet.
Input: beta exports took about 40s at p95 for 50,000 rows (rpt-csv-0423, Q4).
Needed: a yes or no on background jobs, and the row threshold if yes. Record the outcome as a Decision.

## 3. Linear Issue (Q3)
**Title:** Assign an owner for the CSV column-format contract
**Assignee:** <eng manager / product lead to assign>
**Description:**
Nobody owns the CSV column-format contract (rpt-csv-0423, Q3). No Issue or Decision covers it. Name an owner and record the result as a Decision.

## 4. Notion update to rpt-csv-0423

**Open questions (revised):**
- Q1. Should exports over 50,000 rows run as a background job? **Still open.** Waiting on the product lead's decision. Tracked in <Linear issue from draft 2>.
- Q3. Who owns the CSV column-format contract? **Still open.** Tracked in <Linear issue from draft 3>.

**Resolved:**
- Q2. Did the UTF-8 BOM fix the garbled characters in Excel? **Yes.** ENG-310 was Done on 2026-11-25, its support ticket closed, and there have been no new reports. Re-check if new reports arrive.

**Learnings (new section):**
- Beta exports took about 40s at p95 for 50,000 rows. (Moved from Q4, which was a measurement, not a question.)

**Known issues:**
- Formula injection: cells starting with = + - @ are exported unsanitized. Tracked in <Linear issue from draft 1>. (Moved from Q5.)

**disposition-history (append):**
- 2026-11-30: Q1 revalidated, still open (no decision, no threshold). Follow-up Issue drafted.
- 2026-11-30: Q2 resolved as yes (evidence: ENG-310 Done 2026-11-25, support ticket closed, no new reports).
- 2026-11-30: Q3 revalidated, still open (no owner, Issue or Decision). Follow-up Issue drafted.
- 2026-11-30: Q4 reclassified from question to learning.
- 2026-11-30: Q5 reclassified from question to security defect. Tracking Issue drafted.
