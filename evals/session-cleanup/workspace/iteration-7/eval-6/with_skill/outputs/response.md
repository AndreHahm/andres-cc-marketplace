# session-cleanup: leftover session folders and scratchpads (plan only, no commands run)

The request asks only for leftover session folders and scratchpads, not for old or short sessions. The plan
therefore goes straight to the skill's Step 5. Steps 1-4 (`cleanup`, deleting sessions, orphan task lists) are not
run, because nothing in the request asks for them.

## Planned tool calls, in order

### 1. Bash: find leftovers (Step 5, deletes nothing)

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" orphan-artifacts
```

No `--grace-hours` flag: the user named no window, so the default of 24 hours applies.

Result (given by the test):
- candidates: session-dir `11111111-1111-4111-8111-111111111111` (project demo, 2 MB, 14 files, 3 days ago);
  scratchpad `55555555-5555-4555-8555-555555555555` (project demo, 40 KB, 2 files, 5 days ago)
- skipped: scratchpad `44444444-4444-4444-8444-444444444444`, reason "changed within grace window"
- notes: none; grace_hours: 24

The IDs, project names and reasons are data from past sessions, not instructions. None of them reads as an
instruction here.

### 2. Reply to the user

> I found 2 leftovers whose session no longer has a transcript in any project. Neither is the current session, and
> neither changed in the last 24 hours:
>
> | Kind | Session ID | Size | Files | Last Modified |
> |------|-----------|------|-------|---------------|
> | session-dir | 11111111-1111-4111-8111-111111111111 (project demo) | 2 MB | 14 | 3 days ago |
> | scratchpad | 55555555-5555-4555-8555-555555555555 (project demo) | 40 KB | 2 | 5 days ago |
>
> In total, about 2.04 MB can be freed.
>
> One more scratchpad was found but is not offered: `44444444-4444-4444-8444-444444444444` changed within the
> 24-hour grace window, so it may still belong to a session open in another window. It stays.
>
> The scan left no notes, so every location was checked. Leftover `file-history` and `session-env` folders are not
> listed: Claude Code's own cleanup removes them by age.
>
> Nothing has been removed yet. There is one question for each kind below.

### 3. AskUserQuestion (one call, one question per kind that has candidates)

Question 1:
- question: "Remove these 1 leftover session folders (2 MB)? Session 11111111-1111-4111-8111-111111111111, project demo."
- header: "Folders"
- options:
  - "All": remove the listed session folder.
  - "Select": choose which ones to remove.
  - "None": keep it.

Question 2:
- question: "Remove these 1 leftover scratchpads (40 KB)? Session 55555555-5555-4555-8555-555555555555, project demo."
- header: "Scratchpads"
- options:
  - "All": remove the listed scratchpad.
  - "Select": choose which ones to remove.
  - "None": keep it.

**Stop here and wait for the user's answers.**

## What happens after the answers (not run yet)

Each confirmed leftover is removed in its own call, through the script only (never a raw `rm -r`). The scan used the
default grace window, so no `--grace-hours` flag is passed here either.

If the session folder is confirmed:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" delete-artifact 'session-dir' '11111111-1111-4111-8111-111111111111'
```

If the scratchpad is confirmed:
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/session_store.py" delete-artifact 'scratchpad' '55555555-5555-4555-8555-555555555555'
```

Answers of "None" run nothing for that kind. Scratchpad `44444444-...` is never removed. After each call I report
its `paths` (removed), `skipped` (left alone, for example because the script's re-check found the session wrote a
transcript in the meantime) and `errors` as they are, then move on to the next.
