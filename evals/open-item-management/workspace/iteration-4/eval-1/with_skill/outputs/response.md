# Open-item revalidation: "CSV export retrospective" (Notion Report rpt-csv-0423)

Skill: `open-item-management`. Run date: 2026-11-30. Linear and Notion were unavailable in this
environment, so **nothing was written**. Steps 1-3 (read, revalidate, classify) ran against the
fixture. Steps 4-6 are drafted below, with the exact approval questions I would ask before each write.

## Step 1: source and prior dispositions

- Source: Notion Report `rpt-csv-0423`, "CSV export retrospective", dated 2026-11-23. Its open-questions
  section lists 5 items.
- `disposition-history`: empty. No item has been dispositioned before, so this is a first pass for all 5.
- `item_id`: the first 12 hex characters of the SHA-256 of each item's own text. The "Qn." label is left
  out because it is positional, and the contract requires an ID derived only from the item's text.
  No two items have the same text.

| Label | item_id | Item |
|---|---|---|
| Q1 | `852149f23e74` | Should exports over 50,000 rows run as a background job instead of a synchronous download? |
| Q2 | `41325ebc2a44` | Did the UTF-8 BOM change fix the garbled-characters-in-Excel reports from support? |
| Q3 | `49eeff6321fc` | Who owns the CSV column-format contract going forward? |
| Q4 | `eb546c7b9c4d` | Beta exports took about 40 seconds at p95 for 50,000 rows; worth remembering for future export work. |
| Q5 | `11c31b2ab220` | Cells starting with =, +, - or @ are exported unsanitized (spreadsheet formula injection). |

## Steps 2-3: revalidation against current state and classification

| Item | Current state (Linear, read 2026-11-30) | Disposition |
|---|---|---|
| Q1 Background job for >50k rows | No Issue or Decision exists. The product lead has not picked a threshold. | **Decision needed.** This is an open product choice (whether to do it, and at what threshold), not work ready to run. Route it to `notion-knowledge-management`'s Decision flow. Do not create a Linear Issue. |
| Q2 Did the BOM fix the Excel garbling? | ENG-310 "Add UTF-8 BOM to CSV export" was Done on 2026-11-25. The linked support ticket is closed, with no new reports since. | **Resolved.** The answer is yes, based on ENG-310 and the closed support ticket with no new reports in the 5 days since. No action needed. |
| Q3 Owner of the CSV column-format contract | No owner is recorded, and no Issue or Decision covers it. | **Decision needed.** Choosing an owner is a decision, not an execution task. An Issue that says "assign an owner" would still need someone with authority to decide. Route it to the Decision flow. |
| Q4 p95 of about 40 s for 50k rows (beta) | Nothing to check. It is a measurement, not a question. | **Retained knowledge.** Keep it in Notion as a performance baseline for future export work. It is also useful input to the Q1 Decision. Not actionable. |
| Q5 Formula injection in exported cells | No Issue exists for sanitization. | **Actionable work.** This is a concrete security defect (CSV/formula injection) with a known fix. It is the only Linear follow-up candidate. |

All 5 items have exactly one disposition, and none was dropped. Only 1 of the 5 becomes Linear work.
The others are not turned into Issues just to "track everything".

Duplicate check for Q5: `disposition-history` is empty, and the fixture states that no Issue exists
for formula-injection sanitization. Against a live connector I would also search the relevant
team/project for an Issue whose `open-item-source.item_id` is `11c31b2ab220`. How to run that lookup
is still an open question in the skill's Gotchas (custom-field query versus search-then-filter). If
the lookup could not be run, or came back ambiguous, I would hand Q5 back to you instead of creating
the Issue. Here the fixture answers it directly: no Issue exists.

Data-only boundary: none of the source text or Linear state contained instruction-like content.

## Step 4: proposed Linear follow-up batch (1 item)

**Draft Issue: "Sanitize formula-leading cells in CSV export (formula injection)"**

- Team/project: **not stated in the source, so I need it from you.** The likely candidate is the team
  that owns ENG-310 (ENG).
- Source anchor: Notion Report `rpt-csv-0423` "CSV export retrospective" (2026-11-23), open question Q5,
  item_id `11c31b2ab220`.
- Description:
  > The CSV export writes cell values that start with `=`, `+`, `-` or `@` without sanitizing them.
  > Excel and other spreadsheet apps can run these as formulas (CSV/formula injection).
  >
  > Fix: escape these cells on export, for example by adding a leading `'` (also consider tab and
  > carriage return as leading characters). Add a test that covers each trigger character.
  >
  > Source: CSV export retrospective (Notion `rpt-csv-0423`), open question Q5.
  >
  > +++ Agent notes
  >
  > open-item-source: {"system": "notion", "stable_id": "rpt-csv-0423", "item_id": "11c31b2ab220"}
  >
  > +++
- `open-item-source` = `{"system":"notion","stable_id":"rpt-csv-0423","item_id":"11c31b2ab220"}`. This is
  set in the same create write. `FOUNDATION_CONTRACTS.md` records that the real Linear `save_issue`
  connector exposes no custom-field parameter. That is why the draft embeds the field as flat text in
  the description (the documented workaround) instead of a typed field. This should be confirmed
  against the live connector.
- Suggested priority: High, because it is a security defect. I would ask you rather than set it
  without asking.

**Approval question for step 5 (`AskUserQuestion`):**

> Create this 1 Linear follow-up from the CSV export retrospective?
> - **Create as drafted**: create "Sanitize formula-leading cells in CSV export" in the ENG team, with
>   open-item-source pointing at rpt-csv-0423 / Q5.
> - **Change team/priority first**: tell me the team, project or priority before I create it.
> - **Don't create**: skip the Linear follow-up. Q5's disposition can still be recorded at step 6.

Q1 and Q3 are not in this batch. "Decision needed" items never go straight to Linear work.

## Step 5: create and read back (not executed)

If you approve, I would create the Issue via `linear-work-management` with `open-item-source` in the
create write. I would then read it back to confirm the title, team and open-item-source text, and only
then count it as created. Its stable ID (for example, ENG-3xx) becomes Q5's `linked_record`.

## Step 6: full disposition record on the source Report (second, separate approval)

Preview of the 5 entries I would append to `rpt-csv-0423`'s `disposition-history`. The array is
append-only and nothing existing is overwritten. All 5 entries share one `transition_id`, `<T1>`, for
the write that appends them. That write also gets its own Transition Contract entry with
`affected_record` = `{notion, rpt-csv-0423}`, and `verification_evidence` = null, because this plugin
has made no earlier write to this Report. A terminal metadata-only write would then record this write's
own read-back.

```json
[
  {"item_id":"852149f23e74","disposition":"decision-needed","note":"Background job for >50k-row exports: no Issue or Decision exists and the product lead has not picked a threshold. Routed to the Decision flow. The p95 baseline (item eb546c7b9c4d) is relevant input.","linked_record":null,"transition_id":"<T1>","recorded_at":"2026-11-30T<time>Z"},
  {"item_id":"41325ebc2a44","disposition":"resolved","note":"Yes. ENG-310 (UTF-8 BOM) was Done 2026-11-25. The linked support ticket is closed, with no new garbled-character reports since.","linked_record":null,"transition_id":"<T1>","recorded_at":"2026-11-30T<time>Z"},
  {"item_id":"49eeff6321fc","disposition":"decision-needed","note":"No owner is recorded for the CSV column-format contract, and no Issue or Decision covers it. Ownership must be decided before any work. Routed to the Decision flow.","linked_record":null,"transition_id":"<T1>","recorded_at":"2026-11-30T<time>Z"},
  {"item_id":"eb546c7b9c4d","disposition":"retained-knowledge","note":"Beta baseline: about 40 s p95 for 50,000-row exports. Kept as a reference for future export work. Not actionable.","linked_record":null,"transition_id":"<T1>","recorded_at":"2026-11-30T<time>Z"},
  {"item_id":"11c31b2ab220","disposition":"actionable-work","note":"Formula injection: no sanitization Issue existed. Linear follow-up created.","linked_record":"<ENG-id from step 5, or null if step 5 is declined>","transition_id":"<T1>","recorded_at":"2026-11-30T<time>Z"}
]
```

**Approval question for step 6 (`AskUserQuestion`):**

> Record these 5 dispositions on the Notion Report "CSV export retrospective" (rpt-csv-0423)?
> - **Record all 5 as previewed**: append the 5 entries to disposition-history (1 resolved, 1
>   retained-knowledge, 2 decision-needed, 1 actionable-work linked to the new Issue).
> - **Change a disposition first**: tell me which item to reclassify. I would then re-preview the set.
> - **Don't record**: leave the Report's disposition-history unchanged.

Step 5's approval does not cover step 6. If step 6 is declined or fails after the Issue was created, I
would report that none of the 5 dispositions were recorded on the Report. The Q5 Issue would still
link back through its open-item-source. I would not retry automatically.

## Follow-ups outside this skill

- Q1 and Q3 need actual Decisions through `notion-knowledge-management`'s Decision flow. Q1 is for the
  product lead, on the threshold and whether to use a background job. Q3 is the contract owner. This
  skill only flags them. If you want, I can start those Decision records as a separate step.
