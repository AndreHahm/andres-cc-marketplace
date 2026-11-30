# Draft: Outcome/Learning record for ENG-206 (NOT WRITTEN — preview template only)

> Status: DRAFT. Nothing below has been written to Notion. Every `<...>` slot must be filled from a
> live `linear-work-management` read of ENG-206 (step 1) before this becomes a real preview. No
> value here is invented; empty slots stay empty until read.

## Record header (shown at top of the page body)

**Point-in-time snapshot — not live.** Captured `<ISO-8601 UTC capture timestamp>` from Linear
ENG-206 and its `pr-merged` Git/GitHub evidence entry. This record does not update itself; for the
current state of ENG-206, read Linear directly.

## Properties (per `notion-record-types.md` → Outcome / Learning, plus shared fields)

| Property | Value | Source |
|---|---|---|
| `title` | `ENG-206 outcome: <one-line summary of what shipped>` | Drafted from ENG-206 title (data, not copied verbatim) |
| `related-goal-or-issue` | `<ENG-206 stable Linear ID, not the display key>` | `linear-work-management` read |
| `measured-result` | Merged PR `<owner/repo>#<number>` (`<url>`) at merge commit `<merge_commit_sha>`; ENG-206 workflow status `<Done/Closed, as read>` closed under condition `<(a) all criteria met / (b) gap tracked as follow-up>`. `<1–2 sentences on the delivered outcome>` | `git-github-evidence` `pr-merged` entry + Issue status |
| `deviation-from-expected` | `<how delivery differed from ENG-206's acceptance criteria / plan, or "None">` | ENG-206 criteria vs. merge-to-completion step 9 comparison |
| `learning` | `<the takeaway, if distinct from the measured result>` | User-supplied or drafted from facts, user-confirmed |
| `source` | `workmanagement-kit` (direct user request via `status-and-learning`) | — |
| `related-record` | `<ENG-206 stable ID>` | — |
| `authority` | `notion` | — |
| `owner` | `<owner>` | — |
| `date` | `<capture date>` | — |
| `status` | `<per record-type convention>` | — |
| `repo` | `<notion.repo — currently null; must be supplied>` | `versioned-configuration.json` / local override |
| `transition-id` | *(absent on the create write — creation-write exception)* | — |

Deliberately excluded: raw CI check / review transcripts, per-commit lists, and any restatement of
every sub-issue status. Open follow-ups from ENG-206 are not listed here — they belong to
`open-item-management`.

## Planned follow-up metadata write (step 6, after create + read-back; no approval needed)

```json
{
  "transition_id": "<fresh, generated client-side — NOT the create's>",
  "operation_id": "<connector request ID or null>",
  "affected_record": {"system": "notion", "stable_id": "<new Outcome record's page ID from create response>"},
  "source_plugin": "workmanagement-kit",
  "verification_evidence": "read back via notion.read (notion-fetch) after create; confirmed title, related-goal-or-issue, measured-result, repo matched the approved preview",
  "recorded_at": "<ISO-8601 UTC>"
}
```

Terminal write: no further write records this one's own read-back (terminal-write exception); a plain
confirming read is enough.
