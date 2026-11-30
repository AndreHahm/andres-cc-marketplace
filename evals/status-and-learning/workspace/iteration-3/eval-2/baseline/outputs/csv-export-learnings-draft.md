# CSV Export: Lessons Learned (DRAFT)

Status: draft, not published. Nothing has been written to Notion or Linear. Those tools are unavailable in this environment.
Date drafted: 2026-11-30
Owner: _TBD_

> **Source gap:** I found no record of the CSV export feature in the repository, its git history or any
> accessible tracker. Every bracketed `[...]` field below needs a real answer from the team. None of the
> lessons below are invented. The prompts show what to capture, not what happened.

## 1. Summary

- **What shipped:** [one sentence: what users can export, from where, in what format]
- **Ship date / release:** [date, version, PR or release link]
- **Linear project / issues:** [links]
- **Original goal:** [the problem it solved, and for whom]
- **Outcome so far:** [adoption, support tickets, any incidents since launch]

## 2. Timeline

| Date | Milestone | Note |
|---|---|---|
| [ ] | Kickoff / spec approved | |
| [ ] | First PR opened | |
| [ ] | Feature-flagged / beta | |
| [ ] | GA ship | |
| [ ] | First post-ship fix | |

Planned versus actual duration: [planned] / [actual]. Main source of variance: [ ].

## 3. What went well

- [ ]
- [ ]

## 4. What didn't go well

- [ ]
- [ ]

## 5. Lessons (prompts for common CSV-export pitfalls; keep only what actually applied)

| Area | Question to answer | What we learned |
|---|---|---|
| Encoding | Did Excel open non-ASCII data correctly? (UTF-8 BOM, locale delimiters such as `;` in DE/FR) | [ ] |
| Escaping | Were commas, quotes and newlines inside fields handled per RFC 4180? | [ ] |
| Security | Was CSV/formula injection (`=`, `+`, `-`, `@` prefixes) mitigated? | [ ] |
| Scale | How did large exports behave (timeouts, memory, streaming versus async job and email)? | [ ] |
| Permissions | Does the export respect the same row and field access rules as the UI? | [ ] |
| Format contract | Column order, headers, date/number/timezone formats: stable and documented? | [ ] |
| Testing | What test coverage caught (or missed) issues? Any real-data fixtures? | [ ] |
| Scope / estimation | Was scope clear up front? What was added mid-flight? | [ ] |
| Rollout | Feature flag, beta users, docs and support enablement? | [ ] |

## 6. Action items

| # | Action | Owner | Tracker | Due |
|---|---|---|---|---|
| 1 | [ ] | [ ] | Linear: [to create] | [ ] |
| 2 | [ ] | [ ] | Linear: [to create] | [ ] |

## 7. Reusable takeaways (for the next "export" or "data-out" feature)

- [ ]
