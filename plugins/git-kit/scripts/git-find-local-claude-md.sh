#!/usr/bin/env bash
# Lists every CLAUDE.local.md that starting-work copies into a new worktree (issue #982).
#
# usage: git-find-local-claude-md.sh
#
# Run it from the main worktree. It prints one path per line, relative to that worktree's root
# (`--show-toplevel`). From a linked worktree it exits 2: the main worktree's root cannot be found
# reliably there (a git directory kept outside the checkout can look exactly like `<root>/.git`), so
# it refuses rather than search a guessed tree. A bare repository also exits 2.
#
# The search skips these directories while it walks, instead of filtering their matches out
# afterwards: .git, node_modules and .venv at any depth, and the root's own .temp, .claude/worktrees
# and .codex/worktrees. A bare `**/CLAUDE.local.md` glob walked every one of them, which on Windows
# took 20-39 s and grew with each worktree left behind. A symlinked CLAUDE.local.md is listed only
# when it resolves to a regular file inside the root and outside those directories; any other symlink
# is skipped with a warning, so the copy can never pull in a file from elsewhere. A path containing a
# newline is skipped with a warning. If part of the tree cannot be read, the paths found are still
# printed, a warning goes to stderr and the exit is 0.
# Exit 0 means the search ran (with or without matches); anything else exits 2.
set -Eeuo pipefail
trap 'exit 2' ERR

fail() {
  echo "git-find-local-claude-md.sh: $*" >&2
  exit 2
}

warn() {
  echo "git-find-local-claude-md.sh: $*" >&2
}

[ "$#" -eq 0 ] || fail "usage: takes no arguments"

gitdir=$(git rev-parse --git-dir 2>/dev/null) || fail "not inside a git repository"
common=$(git rev-parse --git-common-dir 2>/dev/null) || fail "not inside a git repository"
[ "$gitdir" -ef "$common" ] ||
  fail "run this from the main worktree: from a linked worktree its root cannot be found reliably"
root=$(git rev-parse --show-toplevel 2>/dev/null) || fail "cannot find the worktree root (bare repository?)"
cd -- "$root" || fail "cannot enter $root"
real_root=$(pwd -P)

# A symlink counts only if its target is a regular file inside the root and not in a pruned directory.
symlink_ok() {
  local target rel
  [ -f "$1" ] || return 1
  target=$(realpath -- "$1" 2>/dev/null) || return 1
  case $target in
    "$real_root"/*) rel=${target#"$real_root"/} ;;
    *) return 1 ;;
  esac
  case /$rel in
    /.temp/* | /.claude/worktrees/* | /.codex/worktrees/* | */.git/* | */node_modules/* | */.venv/*) return 1 ;;
  esac
  return 0
}

# find prints every path with a leading ./, so a record without one is this sentinel, not a path.
incomplete=
while IFS= read -r -d '' path; do
  case $path in
    ./*) ;;
    *) incomplete=${path#find-exit:}; continue ;;
  esac
  path=${path#./}
  if [[ $path == *$'\n'* ]]; then
    warn "skipping a path that contains a newline"
    continue
  fi
  if [ -L "$path" ] && ! symlink_ok "$path"; then
    warn "skipping $path: a symlink that does not resolve to a regular file inside the repository"
    continue
  fi
  printf '%s\n' "$path"
done < <(find . \( -path ./.temp -o -path ./.claude/worktrees -o -path ./.codex/worktrees \
  -o -name .git -o -name node_modules -o -name .venv \) -prune \
  -o \( -type f -o -type l \) -name CLAUDE.local.md -print0 || printf 'find-exit:%s\0' "$?")
if [ -n "$incomplete" ]; then
  warn "part of the tree could not be read (find exit $incomplete); the list may be incomplete"
fi
