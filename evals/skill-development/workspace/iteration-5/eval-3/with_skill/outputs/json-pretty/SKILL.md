---
name: json-pretty
description: >-
  Pretty-prints and formats JSON files with jq, normalizing indentation and line layout while leaving every value unchanged. Use when asked to "format JSON", "pretty-print JSON", "prettify JSON files", or "format this JSON file". Reports invalid JSON without repairing it.
allowed-tools: Read Bash(jq *) Bash(mv *) Bash(rm -f *.tmp)
---

# Pretty-Printing JSON

Format JSON files with `jq .`. This one skill covers both former entry points (`fmt-json` and `json-pretty`), which did the same job.

## Procedure

1. Take the file paths from the request. When several files are named, handle them one at a time and report each result.
2. Check that the file parses before touching it: `jq empty "<file>"`. If it fails, stop for that file and report the error (see Gotchas).
3. Format the file. When the user asks to format a file, rewrite it in place through a temp file. jq reads its input before writing output, but a redirect onto the same path truncates the source first, so the temp file keeps the original safe until jq succeeds:

   `jq . "<file>" > "<file>.tmp" && mv "<file>.tmp" "<file>" || rm -f "<file>.tmp"`

   When the user names an output path, write there and leave the source alone.
4. Re-check the result with `jq empty "<file>"` and report the file path. Do not report a change to values: `jq .` only changes layout.

Formatting options:
- **Indentation.** The default is two spaces. Use `--indent <n>` (jq 1.7 or later, 0 to 7) or `--tab` only when the user asks for it.
- **Key order.** jq keeps the source order. Add `-S` (sort keys) only when the user asks, because it reorders the file.

## Gotchas

- **Invalid or commented JSON.** jq rejects trailing commas and comments (JSONC, such as some `tsconfig.json` files). Report the line and column from jq's message and do not repair the file. Stripping commas or comments changes content the user did not ask to change.
- **JSON Lines.** A `.jsonl` or newline-delimited file holds one record per line. `jq .` expands each record into a multi-line block, which breaks the one-record-per-line format. Format such a file only when the user asks, and say that its line format changes.
- **Large numbers.** jq 1.6 stores numbers as doubles, so integers above 2^53 lose precision. Check `jq --version` before formatting a file that holds large IDs. jq 1.7 keeps unchanged number literals as written.
- **Trailing newline.** jq ends its output with a newline. That is expected and is not a change worth reporting.
- **Patterns are not a file list.** A glob such as `*.json` can match generated or lock files the user never meant to touch. When the request uses a pattern, list the matches and confirm them with the user before rewriting anything.

## Scope

Not for querying or filtering JSON (run `jq` with a filter directly for that), and not for YAML or other formats.

## Testing & Validation

**Verify this skill activates on:**
- "format this JSON" / "pretty-print config.json" / "prettify these JSON files"

**Verify it does NOT activate on:**
- "pull the id field out of this JSON" (a query, not a format)
- "convert this YAML to JSON" (a different format)

**Pass criteria:** a named file that parses is rewritten in place with two-space indentation, re-parses cleanly, and reports no value change. A file with a syntax error is left byte-for-byte unchanged and the error is reported.

**Quality gates:**
- Every path in the report is one the user named or confirmed.
- Invalid input is never repaired.

**Last dated run record:** none yet. This merged skill has not been evaluated.
