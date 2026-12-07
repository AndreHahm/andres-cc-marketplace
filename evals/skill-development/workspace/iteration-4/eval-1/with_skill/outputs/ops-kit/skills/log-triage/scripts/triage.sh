#!/usr/bin/env bash
# Triage one application log file: pull error lines (grep) and error-level
# JSON entries (jq), normalize volatile tokens, and rank recurring errors.
#
# Usage: bash triage.sh <log-file> [top-n]   (top-n defaults to 10)
# Exit codes: 0 ok, 2 bad arguments or unreadable/compressed file.
# Read-only: writes nothing except a temp file under the system temp dir,
# removed on exit.
set -u

if [ $# -lt 1 ] || [ $# -gt 2 ]; then
  echo "usage: triage.sh <log-file> [top-n]" >&2
  exit 2
fi
file=$1
top=${2:-10}
case $top in ''|*[!0-9]*) echo "error: top-n must be a positive integer" >&2; exit 2 ;; esac
if [ ! -f "$file" ] || [ ! -r "$file" ]; then
  echo "error: not a readable file: $file" >&2
  exit 2
fi
case $file in
  *.gz|*.bz2|*.xz|*.zst)
    echo "error: compressed log; decompress it to a scratch location first" >&2
    exit 2 ;;
esac

tmp=$(mktemp "${TMPDIR:-/tmp}/log-triage.XXXXXX") || exit 2
trap 'rm -f "$tmp" "$tmp.json" "$tmp.norm"' EXIT

json_re='^[[:space:]]*\{'
# Word-bounded severity keywords, or a "SomethingError:"/"SomethingException:" line
# (the useful last line of a Python/Java stack trace). Portable ERE, no \b.
text_re='(^|[^[:alnum:]_])(error|fatal|critical|crit|panic|severe)([^[:alnum:]_]|$)|[A-Za-z]+(Error|Exception):'

total=$(wc -l < "$file" | tr -d ' ')
json_lines=$(grep -c -E "$json_re" "$file")

# 1. Plain-text error lines (non-JSON lines only, so JSON entries are not double-counted).
grep -v -E "$json_re" "$file" | grep -i -E "$text_re" | grep -v 'Traceback (most recent call last)' > "$tmp"
text_errors=$(wc -l < "$tmp" | tr -d ' ')

# 2. Error-level JSON entries: their message, appended to the same list.
json_errors=0
json_bad=0
if command -v jq >/dev/null 2>&1; then
  parsed=$(grep -E "$json_re" "$file" | jq -R -c 'fromjson? | objects | 1' | wc -l | tr -d ' ')
  json_bad=$((json_lines - parsed))
  grep -E "$json_re" "$file" | jq -R -r '
    fromjson? | objects
    | (.level // .severity // .lvl // .log.level // "") as $l
    | select(
        (($l | type) == "number" and $l >= 50)
        or (($l | type) == "string"
            and ($l | ascii_downcase | test("^(err|error|fatal|crit|critical|alert|emerg|panic)$"))))
    | (.msg // .message // .error.message // .err.message // .error // .)
    | if type == "string" then . else tojson end
    | gsub("[\t\n\r]"; " ")
  ' > "$tmp.json"
  json_errors=$(wc -l < "$tmp.json" | tr -d ' ')
  cat "$tmp.json" >> "$tmp"
  rm -f "$tmp.json"
else
  echo "warning: jq not found on PATH; JSON entries were not analyzed" >&2
fi

echo "file: $file"
echo "lines: $total  json_lines: $json_lines  json_unparsable: $json_bad  text_errors: $text_errors  json_errors: $json_errors"
echo
echo "== top $top recurring errors (count | pattern | first example) =="

if [ ! -s "$tmp" ]; then
  echo "(none found)"
  exit 0
fi

# Normalize volatile tokens so repeats of one error group together. Order matters:
# timestamps and UUIDs before the generic number rule.
tr '\t' ' ' < "$tmp" | sed -E \
  -e 's/[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9:.,]+(Z|[+-][0-9]{2}:?[0-9]{2})?/<ts>/g' \
  -e 's/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/<uuid>/g' \
  -e 's/0x[0-9a-fA-F]+/<hex>/g' \
  -e 's/([0-9]{1,3}\.){3}[0-9]{1,3}(:[0-9]+)?/<ip>/g' \
  -e 's/"[^"]*"/<str>/g' \
  -e "s/'[^']*'/<str>/g" \
  -e 's/[0-9]+/<n>/g' \
  -e 's/[[:space:]]+/ /g' -e 's/^ //' -e 's/ $//' > "$tmp.norm"

tr '\t' ' ' < "$tmp" | paste "$tmp.norm" - \
  | awk -F '\t' '{ c[$1]++; if (!($1 in ex)) ex[$1] = substr($2, 1, 200) }
      END { for (k in c) printf "%d\t%s\t%s\n", c[k], k, ex[k] }' \
  | sort -t "$(printf '\t')" -k1,1nr -k2,2 \
  | head -n "$top" \
  | awk -F '\t' '{ printf "%6d  %s\n        e.g. %s\n", $1, $2, $3 }'
rm -f "$tmp.norm"
