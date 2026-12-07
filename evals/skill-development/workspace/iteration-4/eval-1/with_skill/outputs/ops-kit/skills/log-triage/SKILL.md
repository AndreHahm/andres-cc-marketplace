---
name: log-triage
description: >-
  Triages an application log file: extracts error lines with grep, parses error-level JSON log
  entries with jq, groups repeats by normalizing timestamps, IDs and numbers, and summarizes the
  top recurring errors with counts and examples. Use when the user points at a log file and asks
  to "triage this log", "what's failing in app.log", "summarize the errors in this log", "find
  recurring errors", or "what are the top errors". Read-only: it never edits or rotates the log.
allowed-tools: Read Grep Bash(bash ${CLAUDE_SKILL_DIR}/scripts/triage.sh *)
---

# Log Triage

Rank the recurring errors in one log file, then explain the top ones to the user.

## When NOT to Use

- Live tailing or watching a log as it grows → this skill reads one finished snapshot.
- Querying a log platform (Loki, Elasticsearch, CloudWatch) → this skill reads local files only.
- Fixing the bug behind an error → triage first, then hand the chosen error to normal debugging.

## Workflow

1. **Confirm the file.** Use the path the user gave. If they named a directory or several files, ask
   which one, or run step 2 once per file; the script handles one file per call. For a compressed
   log (`.gz`, `.bz2`, `.xz`, `.zst`), the script refuses it: ask the user to decompress it to a
   scratch location rather than decompressing next to the original.
2. **Run the helper.** Don't `Read` the whole log first: logs are often far larger than the context
   window, and the script does the counting outside it.

   ```bash
   bash ${CLAUDE_SKILL_DIR}/scripts/triage.sh <log-file> [top-n]
   ```

   It prints a header line (`lines`, `json_lines`, `json_unparsable`, `text_errors`, `json_errors`)
   and then the top N patterns (default 10) as `count  pattern` plus one raw example line. Exit 2
   means a bad argument or an unreadable or compressed file; report the message as-is.
3. **Drill into the top patterns.** For the top 3 (or what the user asked about), use `Grep` with a
   literal fragment of the example line and `-n`, then `Read` a few lines around one hit with
   `offset`/`limit` to see the surrounding context (a stack trace, the request that preceded it).
4. **Summarize** in this shape:

   ```markdown
   ## Log triage: <file>
   <lines> lines, <text_errors + json_errors> error entries (<json_errors> from JSON), <json_unparsable> unparsable JSON lines

   | # | Count | Error (normalized) | Likely cause |
   |---|---|---|---|
   | 1 | 42 | upstream timeout after <n>ms calling http://<ip>/orders | ... |

   **Notes:** first/last occurrence if timestamps are present, anything the counts hide (one
   fatal error outranked by noisy warnings), and the caveats from Gotchas that applied.
   ```

   Keep "Likely cause" to what the log actually shows; say "unclear from the log" rather than guess.

## What the script counts

- **Text lines:** non-JSON lines containing a word-bounded `error`, `fatal`, `critical`, `crit`,
  `panic` or `severe` (any case), or a `SomethingError:`/`SomethingException:` line. Word bounds keep
  `processed 0 errors` and `error_count=0` out.
- **JSON lines** (lines starting with `{`): kept when `level`, `severity`, `lvl` or `log.level` is
  `err`/`error`/`fatal`/`crit`/`critical`/`alert`/`emerg`/`panic` (any case), or a number ≥ 50
  (pino/bunyan: 50 error, 60 fatal). The message comes from `msg`, `message`, `error.message`,
  `err.message` or `error`, else the whole entry.
- **Normalization** before grouping: timestamps → `<ts>`, UUIDs → `<uuid>`, `0x…` → `<hex>`, IPv4
  (with port) → `<ip>`, quoted strings → `<str>`, remaining digits → `<n>`.

## Gotchas

- **Stack traces count once, by their last line.** The script skips `Traceback (most recent call
  last)` and frame lines and counts the `ValueError: …` line. To see where it was raised, use step 3's
  `Grep` + `Read` on the example line.
- **A different JSON schema gives `json_errors: 0`.** If `json_lines` is large but `json_errors` is
  0, the app probably uses another level field (for example `@l` in Serilog, `level_name` in Monolog)
  or level value. `Grep` a few JSON lines, tell the user which field holds the level, and say the
  JSON count is incomplete rather than reporting "no JSON errors".
- **`json_unparsable` > 0 means truncated or multi-line JSON.** Those lines are skipped, not
  counted; mention the number so the user knows the totals are a lower bound.
- **Without `jq` the JSON half is skipped.** The script warns on stderr and still reports text
  errors. Tell the user JSON entries were not analyzed; don't parse JSON by hand with regexes.
- **Over-merged or under-merged groups.** Normalization can merge two errors that differ only in a
  number that matters (an HTTP status, an exit code), or leave apart two that differ in a word. If a
  group looks wrong, check it with `Grep` before reporting it.

## Testing & Validation

Test prompts: `evals/evals.json`; fixture log: `evals/files/sample-app.log`.

**Quality gates:**
- On the fixture, `triage.sh` exits 0 and ranks the 4× upstream timeout first, with
  `json_unparsable: 1`, `json_errors: 5` and `text_errors: 6`.
- `processed 0 errors` (text) and `"error_count":0` (an info-level JSON entry) are not counted.
- A missing file or a non-numeric `top-n` exits 2 with a message on stderr.
