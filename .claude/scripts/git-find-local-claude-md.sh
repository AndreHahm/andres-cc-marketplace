#!/usr/bin/env bash
# Lists every CLAUDE.local.md that starting-work copies into a new worktree (issue #982).
#
# usage: git-find-local-claude-md.sh
#
# Prints one path per line, relative to the main worktree's root, so the answer is the same when run
# from a linked worktree. That root is `--show-toplevel` when run in the main worktree, and the parent
# of git's common directory when that directory is `<root>/.git`. In any other layout (a git directory
# kept outside the checkout, seen from a linked worktree, or a bare repository) the root cannot be
# found, and the script exits 2 rather than search the wrong tree. One layout is not caught: a git
# directory kept outside the checkout but itself named `.git` (`--separate-git-dir /x/.git`), seen
# from a linked worktree, is taken to live in its checkout, and /x is searched; `git worktree list`
# makes the same assumption, and nothing records where that checkout is. The search skips these
# directories while it walks, instead of filtering their matches out afterwards: .git, node_modules
# and .venv at any depth, and the root's own .temp, .claude/worktrees and .codex/worktrees. A bare
# `**/CLAUDE.local.md` glob walked every one of them, which on Windows took 20-39 s and grew with each
# worktree left behind. A path containing a newline is skipped with a warning. If part of the tree
# cannot be read, the paths found are still printed, a warning goes to stderr and the exit is 0.
# Exit 0 means the search ran (with or without matches); anything else exits 2.
set -Eeuo pipefail
trap 'exit 2' ERR

fail() {
  echo "git-find-local-claude-md.sh: $*" >&2
  exit 2
}

[ "$#" -eq 0 ] || fail "usage: takes no arguments"

gitdir=$(git rev-parse --path-format=absolute --git-dir 2>/dev/null) || fail "not inside a git repository"
common=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null) || fail "not inside a git repository"
if [ "$gitdir" = "$common" ]; then
  root=$(git rev-parse --show-toplevel 2>/dev/null) || fail "cannot find the main worktree root (bare repository?)"
elif [ "$(basename -- "$common")" = .git ]; then
  root=$(dirname -- "$common")
else
  fail "cannot find the main worktree root: the git directory $common is outside the checkout"
fi
cd -- "$root" || fail "cannot enter $root"

# find prints every path with a leading ./, so a record without one is this sentinel, not a path.
incomplete=
while IFS= read -r -d '' path; do
  case $path in
    ./*) ;;
    *) incomplete=${path#find-exit:}; continue ;;
  esac
  path=${path#./}
  if [[ $path == *$'\n'* ]]; then
    echo "git-find-local-claude-md.sh: skipping a path that contains a newline" >&2
    continue
  fi
  printf '%s\n' "$path"
done < <(find . \( -path ./.temp -o -path ./.claude/worktrees -o -path ./.codex/worktrees \
  -o -name .git -o -name node_modules -o -name .venv \) -prune \
  -o -type f -name CLAUDE.local.md -print0 || printf 'find-exit:%s\0' "$?")
if [ -n "$incomplete" ]; then
  echo "git-find-local-claude-md.sh: part of the tree could not be read (find exit $incomplete); the list may be incomplete" >&2
fi
