#!/usr/bin/env bash
# Create <run-dir>/blind, an empty git repository Codex runs from in diff-only mode (issue #843).
#
# usage: git-review-blind-dir.sh <run-dir>
#
# In diff-only mode `cross-model-review` dispatches Codex with `--cwd <run-dir>/blind` instead of the
# repository, so the working root Codex is told about holds nothing but what the instruction file
# embeds. `codex exec` refuses a working directory outside a git repository ("Not inside a trusted
# directory"), and the bridge passes no flag to skip that check, so the directory is an empty
# `git init` with no commits and no files. This is best effort, not isolation: Codex's read-only
# sandbox limits writes, not reads, so it could still open the repository by an absolute path.
#
# The run directory gets the same checks as the other helpers: it exists, is not a symlink, is owned
# by the caller, is private, sits directly under the temp directory and lies outside the repository.
# It never overwrites: an existing <run-dir>/blind is refused. It prints the blind directory's path.
set -euo pipefail
[[ ${BASH_SOURCE[0]} == *[/\\]* ]] || { echo "git-review-blind-dir.sh: run this helper by its path" >&2; exit 2; }
# shellcheck source=git-review-path.sh
source "${BASH_SOURCE[0]%[/\\]*}/git-review-path.sh" || exit 2 # before any program runs; Git Bash may pass backslashes

fail() {
  echo "git-review-blind-dir.sh: $*" >&2
  exit 2
}

[ "$#" -eq 1 ] || fail "usage: <run-dir>"
run_dir=$1

[[ $run_dir != -* && $run_dir != *$'\n'* ]] || fail "invalid run directory"
[ -d "$run_dir" ] && [ ! -L "$run_dir" ] || fail "run directory must be an existing directory, not a symlink"
[ -O "$run_dir" ] || fail "run directory must be owned by the current user"
[ -z "$(find "$run_dir" -maxdepth 0 \( -perm -020 -o -perm -002 \) 2>/dev/null)" ] ||
  fail "run directory must not be writable by group or others"

unset GIT_INDEX_FILE GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_CONFIG_COUNT GIT_CONFIG_PARAMETERS \
  GIT_CEILING_DIRECTORIES GIT_TEMPLATE_DIR

run_dir=$(CDPATH='' cd -P -- "$run_dir" && pwd -P)
[[ $(basename -- "$run_dir") =~ ^tmp\.[A-Za-z0-9]{8,12}$ ]] || fail "run directory must be a mktemp -d directory"
script_dir=$(CDPATH='' cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
# shellcheck source=git-review-run-dir.sh
source "$script_dir/git-review-run-dir.sh"
check_run_dir_private "$run_dir"
run_parent=$(dirname -- "$run_dir")
tmp_a=$(CDPATH='' cd -P -- /tmp 2>/dev/null && pwd -P || true)
tmp_b=$(CDPATH='' cd -P -- "${TMPDIR:-/tmp}" 2>/dev/null && pwd -P || true)
[ "$run_parent" = "$tmp_a" ] || [ "$run_parent" = "$tmp_b" ] ||
  fail "run directory must be directly under the temp directory"
top=$(git rev-parse --show-toplevel 2>/dev/null || true)
[ -n "$top" ] || fail "not inside a git work tree"
top=$(CDPATH='' cd -P -- "$top" && pwd -P)
[ "$top" != / ] || fail "refusing to treat / as the repository"
check_run_dir_outside_repo "$run_dir" "$top"

blind=$run_dir/blind
[ ! -e "$blind" ] && [ ! -L "$blind" ] || fail "$blind already exists"
umask 077
mkdir -- "$blind"
# No template directory: nothing from the user's or system git templates (hooks included) is copied in.
git -c init.templateDir= init -q --template= -- "$blind" >/dev/null || fail "git init failed"
printf '%s\n' "$blind"
