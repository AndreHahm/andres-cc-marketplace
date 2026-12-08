#!/bin/bash
# PreToolUse guard for promptlibrary-kit (PUR-4): blocks Write, Edit, MultiEdit, NotebookEdit, Bash
# and PowerShell calls that change the catalog or the approvals file outside the plugin's validator.
#
# A text pre-check keeps the common case fast (owner decision 2026-12-07): Python starts only when
# the call's path or command mentions the catalog folder (as the plugin default names it),
# catalog.yaml or promptlibrary-kit, or when a local override that may move the catalog exists. A
# path the pre-check does not see (built from variables, or a catalog moved without that override
# file in the current or project folder) skips the full check. It looks only at the file_path,
# notebook_path and command fields, never at a Write's content.
#
# The pre-check uses bash builtins only, and bash 3.2 syntax (stock macOS /bin/bash): every forked
# process costs tens of milliseconds under Git Bash on Windows, and this runs before every Write,
# Edit and shell call.
#
# Failure mode (owner decision 2026-12-07): the full check runs through uv, else python3, else
# python, each tier tried only if it works and the next one tried if it fails with no output. The
# Python check exits 3 when it ran but failed (bad input, a bug); that ends the cascade, since
# another interpreter would fail the same way. When the check fails, or no tier works, the script
# exits non-zero, and the "onFailure": "continue" registration in hooks.json turns that into a
# warning that lets the call through. The README states this.
set -u
# Paths compare case-insensitively: bash 3.2 has no lowercase expansion.
shopt -s nocasematch

# `cat`, not `read -d ''` (bash's read takes a byte at a time from a pipe: 12 s for 1.8 MB,
# 2026-12-07) and not `$(</dev/stdin)` (no /dev/stdin when a native Windows process such as Claude
# Code starts bash, so the input would be empty and everything allowed).
input=$(cat) || exit 1
source_path=${BASH_SOURCE[0]//\\//}  # a Windows plugin root may arrive with backslashes
here=${source_path%/*}
[ "$here" = "$source_path" ] && here=.
case $here in
  /* | [A-Za-z]:/*) ;;
  *) here="$PWD/$here" ;;
esac

# Backslashes to slashes, `//` and `/./` collapsed, a trailing slash dropped; the result goes to
# $normed (case is left alone: nocasematch above makes the comparisons case-insensitive).
norm() {
  normed=${1//\\//}
  while [[ $normed == *//* ]]; do normed=${normed//\/\//\/}; done
  while [[ $normed == */./* ]]; do normed=${normed//\/.\//\/}; done
  normed=${normed#./}
  [ "${#normed}" -gt 1 ] && normed=${normed%/}
  return 0
}

catalog=".claude/prompts"
settings="$here/../promptlibrary-kit.settings.json"
if [ -f "$settings" ]; then
  while IFS= read -r line || [ -n "$line" ]; do
    if [[ $line =~ \"catalog_root\"[[:space:]]*:[[:space:]]*\"([^\"]*)\" ]]; then
      catalog=${BASH_REMATCH[1]}
      break
    fi
  done <"$settings"
fi
norm "$catalog"
catalog=$normed

# A JSON key's string value, found with one simple regex. Substitutions or prefix removals over the
# whole input take seconds to minutes on a large Write under Git Bash (measured 2026-12-07 on
# 1.8 MB: 135 s to replace the backslashes; a missing key's `${input#*key}` never finished), while
# this regex took 9 ms, or 0.5 s for a key after all the content. Quotes inside a JSON string are
# escaped, so a key named inside a Write's content does not match. The value ends at its first
# quote, which a path does not contain.
value_of() {
  value=""
  local pattern="\"$1\"[[:space:]]*:[[:space:]]*\"([^\"]*)\""
  if [[ $input =~ $pattern ]]; then
    value=${BASH_REMATCH[1]}
  fi
  return 0
}

match=0
value_of tool_name
case $value in
  Bash | PowerShell)
    # Only the command, read with escaped quotes allowed inside it (this regex is slow on large
    # input, so an unusually long call goes straight to the full check instead).
    if [ "${#input}" -gt 16384 ]; then
      match=1
      text=""
    else
      pattern='"command"[[:space:]]*:[[:space:]]*"((\\.|[^"\\])*)"'
      text=""
      if [[ $input =~ $pattern ]]; then
        norm "${BASH_REMATCH[1]}"
        text=$normed
      fi
    fi
    ;;
  *)
    value_of file_path
    fields=$value
    value_of notebook_path
    fields+=" $value"
    # A value ending in a backslash was cut at an escaped quote inside it: let Python read it.
    [[ $fields == *\\\ * || $fields == *\\ ]] && match=1
    norm "$fields"
    text=$normed
    ;;
esac

# A working folder inside the catalog or the approvals folder makes any relative path a protected
# one. Both are matched by their last folders, since Git Bash and WSL may name the same folder by
# another prefix (`/c/...`, `/tmp/...`); the Python check then compares the real folders.
value_of cwd
for where in "$value" "$PWD"; do
  norm "$where"
  [[ -n $catalog && ( $normed == *"/$catalog" || $normed == *"/$catalog/"* ) ]] && match=1
  [[ $normed == */promptlibrary-kit/approvals || $normed == */promptlibrary-kit/approvals/* ]] && match=1
done

# The catalog's last folder name too (`prompts`), so `rm -r prompts` run from `.claude` reaches the
# full check, which compares the path relative to the working folder.
last=${catalog##*/}
if [ -n "$last" ] && [ "$last" != "." ] && [ "$last" != ".." ] && [[ $text == *"$last"* ]]; then
  match=1
fi
case "$text" in
  *catalog.yaml* | *promptlibrary-kit*) match=1 ;;
esac
override=".claude/promptlibrary-kit.local.json"
if [ -f "$override" ] || { [ -n "${CLAUDE_PROJECT_DIR:-}" ] && [ -f "$CLAUDE_PROJECT_DIR/$override" ]; }; then
  match=1
fi
[ "$match" -eq 1 ] || exit 0

script="$here/plib_guard_catalog.py"

# Runs one tier; exits with its result unless the interpreter itself failed with no output.
run_tier() {
  local name=$1
  shift
  local out rc
  out=$(printf '%s' "$input" | "$@" "$script" "$PWD")
  rc=$?
  if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ] || [ -n "$out" ]; then
    printf '%s' "$out"
    exit "$rc"
  fi
  echo "promptlibrary-kit guard hook: $name failed (exit $rc); trying the next interpreter" >&2
}

# uv uses only a Python it installed itself and never downloads one (no managed Python: it fails
# with no output, and the next tier runs). Neither a .venv in a parent folder nor an inherited
# VIRTUAL_ENV can pick its interpreter otherwise (checked with uv 0.13.5, 2026-12-07). An inherited
# UV_PYTHON is an explicit request that only-managed still honors, so it is dropped too.
unset VIRTUAL_ENV UV_PYTHON
if command -v uv >/dev/null 2>&1 && uv --version >/dev/null 2>&1; then
  run_tier uv uv run --directory "$here" --isolated --no-project --no-config \
    --python-preference only-managed --no-python-downloads python -I
fi
if command -v python3 >/dev/null 2>&1 && python3 -I -c '' >/dev/null 2>&1; then
  run_tier python3 python3 -I
fi
if command -v python >/dev/null 2>&1 && python -I -c '' >/dev/null 2>&1; then
  run_tier python python -I
fi
echo "promptlibrary-kit guard hook: no working uv, python3 or python; the catalog is not guarded for this call" >&2
exit 1
