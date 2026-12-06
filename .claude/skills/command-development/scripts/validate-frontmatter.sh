#!/bin/bash
# Validate a command file's frontmatter fields: model value, allowed-tools presence, description length.

set -euo pipefail

if [ $# -eq 0 ]; then
  echo "Usage: $0 <command-file.md>"
  exit 1
fi

COMMAND_FILE="$1"

# Read only the frontmatter block: line 1 must be "---", and the block ends at
# the next "---" line, so example frontmatter inside the body's code blocks is
# never read. Carriage returns are stripped first, so a file with CRLF line
# endings still matches the delimiters. awk reads to the end rather than
# exiting early, so tr never gets SIGPIPE under pipefail. A block opened on
# line 1 but never closed makes awk exit 3, so the body is never read as
# frontmatter.
FM_STATUS=0
FRONTMATTER=$(tr -d '\r' < "$COMMAND_FILE" | awk 'NR == 1 { if ($0 != "---") done = 1; else open = 1; next } done { next } $0 == "---" { done = 1; closed = 1; next } { print } END { if (open && !closed) exit 3 }') || FM_STATUS=$?

if [ "$FM_STATUS" -eq 3 ]; then
  echo "ERROR: Frontmatter not closed (missing second ---)"
  exit 1
elif [ "$FM_STATUS" -ne 0 ]; then
  exit "$FM_STATUS"
fi

if [ -z "$FRONTMATTER" ]; then
  echo "No frontmatter to validate"
  exit 0
fi

if echo "$FRONTMATTER" | grep -q "^model:"; then
  MODEL=$(echo "$FRONTMATTER" | grep "^model:" | cut -d: -f2 | tr -d ' ')
  if [ -z "$MODEL" ]; then
    echo "ERROR: Empty model field (remove the line to inherit the session model, or set a value)"
    exit 1
  fi
  if ! echo "sonnet opus haiku fable inherit" | grep -qw "$MODEL" && [[ "$MODEL" != claude-* ]]; then
    echo "ERROR: Invalid model '$MODEL' (must be sonnet, opus, haiku, fable, inherit, or a full model ID string e.g. claude-sonnet-4-5)"
    exit 1
  fi
  echo "OK: Model field valid: $MODEL"
fi

if echo "$FRONTMATTER" | grep -q "^allowed-tools:"; then
  echo "OK: allowed-tools field present"
fi

if echo "$FRONTMATTER" | grep -q "^description:"; then
  # Supports both single-line ("description: text") and YAML block-scalar
  # ("description: >-" or "description: |" followed by indented lines) forms,
  # the same way agent-development's validate-agent.sh reads them: a block
  # scalar's indented lines are joined with single spaces, and surrounding
  # quotes on a single-line value are dropped. A block-scalar header may carry a
  # chomping or indentation indicator (">+", "|2-"), trailing spaces or a
  # comment; blank lines inside the block are skipped, not treated as its end. An
  # empty value followed by indented lines (a multi-line plain scalar) is read
  # the same way.
  DESC=$(echo "$FRONTMATTER" | awk '
    /^description:/ {
      line = $0
      sub(/^description:[ \t]*/, "", line)
      if (line == "" || line ~ /^[>|][-+0-9]*[ \t]*(#.*)?$/) {
        in_block = 1
        next
      }
      gsub(/^["\047]/, "", line)
      gsub(/["\047]$/, "", line)
      print line
      exit
    }
    in_block {
      if ($0 ~ /^[ \t]*$/) { next }
      if ($0 !~ /^[ \t]/) { exit }
      text = $0
      sub(/^[ \t]+/, "", text)
      out = (out == "") ? text : out " " text
      next
    }
    END { if (in_block) print out }
  ')
  # Count characters, not bytes, whatever the locale: drop UTF-8 continuation
  # bytes (0x80-0xBF) and count what is left. ${#DESC} would count bytes under
  # LANG=C, so an em dash would count as 3.
  LENGTH=$(printf '%s' "$DESC" | LC_ALL=C tr -d '\200-\277' | wc -c)
  LENGTH=$((LENGTH + 0))
  if [ "$LENGTH" -gt 60 ]; then
    echo "WARNING: Description length $LENGTH (recommend < 60 chars, shown truncated in /help beyond that)"
  else
    echo "OK: Description length acceptable: $LENGTH chars"
  fi
fi

echo "OK: Frontmatter fields valid"
