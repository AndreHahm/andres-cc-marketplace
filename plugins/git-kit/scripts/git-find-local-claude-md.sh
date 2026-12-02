#!/usr/bin/env bash
# Lists every CLAUDE.local.md that starting-work copies into a new worktree (issue #982).
#
# usage: git-find-local-claude-md.sh
#
# Prints one path per line, relative to the main worktree's root (the parent of git's common
# directory, so the answer is the same when run from a linked worktree). The search skips these
# directories while it walks, instead of filtering their matches out afterwards: .git, node_modules
# and .venv at any depth, and the root's own .temp, .claude/worktrees and .codex/worktrees. A
# bare `**/CLAUDE.local.md` glob walked every one of them, which on Windows took 20-39 s and grew
# with each worktree left behind. A path containing a newline is skipped with a warning. Exit 0
# means the search ran (with or without matches); anything else exits 2.
set -Eeuo pipefail
trap 'exit 2' ERR

fail() {
  echo "git-find-local-claude-md.sh: $*" >&2
  exit 2
}

[ "$#" -eq 0 ] || fail "usage: takes no arguments"

common=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null) || fail "not inside a git repository"
root=$(dirname -- "$common")
cd -- "$root" || fail "cannot enter $root"

find . \( -path ./.temp -o -path ./.claude/worktrees -o -path ./.codex/worktrees \
  -o -name .git -o -name node_modules -o -name .venv \) -prune \
  -o -type f -name CLAUDE.local.md -print0 |
  while IFS= read -r -d '' path; do
    path=${path#./}
    if [[ $path == *$'\n'* ]]; then
      echo "git-find-local-claude-md.sh: skipping a path that contains a newline" >&2
      continue
    fi
    printf '%s\n' "$path"
  done
