#!/bin/bash
# PreToolUse guard: hard-blocks a raw `gh pr create` or `gh pr merge`
# invocation that wasn't immediately preceded by an allowlisted git-kit
# skill's marker handshake. Same mechanism as git-guard-raw-commit.sh (see that
# script's header comment for the full marker-handshake rationale) -- kept
# as a separate script/hook registration since it guards a different pair
# of commands and has its own guard-type values.
set -euo pipefail

# Fail closed on an unexpected non-zero exit below (not the deliberate deny
# paths, and not a context set -e already exempts -- an if/while/&&/||/case
# test). Residual, not covered by this trap: a fatal expansion error (an
# unbound variable, a bad arithmetic expression) is a parse-time error bash
# treats differently from a command's exit status, and a missing/
# non-executable interpreter or a hook timeout kill are outside this script's
# control entirely -- all three now fail closed
# through this hook's "onFailure": "block" registration (Claude Code
# v2.1.295 or later; issue #1034;
# the "onError" field it used before is ignored by Claude Code). What this
# trap does close: an ordinary command failure (e.g. `jq` choking on malformed input) that would otherwise crash
# the script and let the guarded command through with no marker check at
# all. See issue #83.
fail_closed_deny() {
  cat <<'EOF' || true
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "git-kit's PR-operations guard failed unexpectedly and could not verify the command is safe -- denying by default rather than allowing it through unguarded."
  }
}
EOF
  exit 0
}
trap fail_closed_deny ERR

# Fail closed, not open: if jq isn't available, the script below can't parse
# INPUT and would otherwise crash -- without "onFailure": "block" a crash would let
# the call through; with it, the block carries only a generic reason. Emit an
# explicit deny instead, so a missing dependency can't silently defeat this
# guard.
if ! command -v jq >/dev/null 2>&1; then
  cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "git-kit's PR-operations guard requires `jq`, which isn't available in this environment -- install jq or this guard cannot verify the command is safe."
  }
}
EOF
  exit 0
fi

INPUT=$(cat)
TOOL_NAME=$(echo "$INPUT" | jq -r '.tool_name // empty')
COMMAND=$(echo "$INPUT" | jq -r '.tool_input.command // empty')

if { [ "$TOOL_NAME" != "Bash" ] && [ "$TOOL_NAME" != "PowerShell" ]; } || [ -z "$COMMAND" ]; then
  exit 0
fi

# Consume our own marker on every Bash/PowerShell call, before the subcommand
# match below determines which of this script's two guard types actually
# applies. See git-guard-raw-destructive-cleanup.sh's header comment for the full
# rationale (consuming only inside the match branch let a marker survive its
# full 60s TTL through any number of intervening non-matching commands).
# Unlike the other guards, this script owns two guard types ("gh-pr-create"
# and "gh-pr-merge") -- a marker is consumed here if it belongs to EITHER of
# them (before we know which specific subcommand, if any, this call is), but
# is only treated as authorizing this call once the actual subcommand is
# known below. A marker written for a sibling guard (a different type
# entirely) is left alone.
GIT_DIR=$(git rev-parse --git-dir 2>/dev/null) || exit 0  # not in a git repo -- nothing to guard
MARKER="$GIT_DIR/git-kit-marker.txt"

# Diagnostics (issue #373/#83): best-effort logging to a gitignored, per-repo file -- never to
# stdout, which is this hook's exclusive JSON-decision channel. The `start` line below and the
# `trap ... EXIT` handler together bracket every normal completion path -- an explicit `exit 0`
# anywhere in this file, the ERR trap's own `exit 0` inside fail_closed_deny, or simply reaching
# the end of the script all trigger an EXIT trap uniformly (verified live: exiting from within the
# ERR trap's own handler does still fire it), so this doesn't need hand-instrumenting every
# individual exit point. What it CANNOT catch, also verified live via a killed-subprocess test: an
# unblockable kill (this hook's own timeout, or an OS-level SIGKILL) and an interpreter that never
# launches at all -- both leave a `start` line with no matching `finish` line, which is itself the
# diagnostic signal a future investigation into #373's still-unconfirmed root cause needs. A
# failure to write here (e.g. a read-only .git) is silently ignored -- this is diagnostics, not a
# security boundary, and must never itself change this guard's own allow/deny behavior.
# Disclosed tradeoff (hook-reviewer pass): this log has no size cap or rotation -- it grows for as
# long as the repo exists. Accepted deliberately rather than adding rotation logic to a security
# guard's own hot path; a stale/oversized log is a housekeeping concern, not a correctness or
# security one, and can be cleared manually if it ever becomes large enough to matter.
DIAG_LOG="$GIT_DIR/git-kit-guard-diagnostics.log"
DIAG_GUARD_NAME="${0##*/}"  # no external process (unlike `basename "$0"`), so this can't itself fail
# `[ ! -L "$DIAG_LOG" ]` rejects the path outright if it's a symlink -- `[ -f "$DIAG_LOG" ]` alone
# dereferences a symlink and tests the FINAL target's type, so a symlink to a regular file passed
# `-f` and a dangling symlink passed `! -e`, both following the link and appending to whatever
# arbitrary file it points at instead of staying inside the repo (Codex finding, PR #380 round 8,
# live-verified: a symlinked `$DIAG_LOG` pointing outside the repo received both diagnostic lines
# from an unrelated benign command). Rejecting any FIFO or other non-regular-file target this path
# might resolve to (not just a symlink) still matters too -- opening it for append could block
# indefinitely, and combined with a hook timeout, that turned the guarded
# operation into a fail-open bypass before issue #1034 (under `onFailure: "block"` it now blocks it) (Codex finding, PR #380 round 7). Live-verified: an `mkfifo`'d
# path and a symlinked path both skip the write instantly instead of hanging/following; a regular/
# nonexistent path still logs normally.
if [ ! -L "$DIAG_LOG" ] && { [ ! -e "$DIAG_LOG" ] || [ -f "$DIAG_LOG" ]; }; then
  { printf '%s guard=%s event=start\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$DIAG_GUARD_NAME" >> "$DIAG_LOG" || true; } 2>/dev/null
fi
# `rc=$?` is captured FIRST, on its own statement -- a command substitution later in the same
# printf argument list (the `$(date ...)` call) would otherwise overwrite `$?` before `"$?"` is
# ever read, silently logging date's own exit status instead of this script's real one.
# A named function, not an inline `trap '...' EXIT` string -- ShellCheck's SC2154 ("rc is
# referenced but not assigned") can't track an assignment made inside a trap's own single-quoted
# argument, even though `rc=$?` genuinely runs before `"$rc"` is read there; a real function
# resolves this cleanly since `local rc=$?` and its later use are both ordinary statements in the
# same scope (Codacy, PR #380).
guard_diag_log_finish() {
  local rc=$?
  if [ ! -L "$DIAG_LOG" ] && { [ ! -e "$DIAG_LOG" ] || [ -f "$DIAG_LOG" ]; }; then
    { printf '%s guard=%s event=finish exit=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$DIAG_GUARD_NAME" "$rc" >> "$DIAG_LOG" || true; } 2>/dev/null
  fi
}
trap guard_diag_log_finish EXIT

now=$(date +%s)
allowed=false
marker_guard=""
marker_ts=""

if [ -f "$MARKER" ]; then
  read -r guard ts _skill < "$MARKER" || true
  guard="${guard:-}"  # defensive: a concurrent/partial read under `set -u` must degrade to "no marker", never crash
  if [ "$guard" = "gh-pr-create" ] || [ "$guard" = "gh-pr-merge" ]; then
    case "${ts:-}" in '' | *[!0-9]*) ts="" ;; esac  # digits-only -- never reaches arithmetic otherwise
    if [ -n "$ts" ] && [ "${#ts}" -gt 10 ]; then ts=""; fi  # bound magnitude -- 10 digits covers epoch seconds until year 2286; robustness hardening (bash arithmetic silently wraps an oversized literal rather than erroring), not a bypass fix -- anyone who can write ts already controls the marker file
    if [ -n "$ts" ]; then
      ts=$((10#$ts))  # force base-10 -- a leading-zero epoch would otherwise be misread as octal
    fi
    marker_guard="$guard"
    marker_ts="$ts"
    # `if ! rm -f ...; then marker_ts=""; ...` -- not the earlier
    # `rm -f "$MARKER" || true` -- so a genuinely failed deletion (e.g. .git
    # becomes read-only/permission-restricted after the marker was written,
    # the marker file itself still readable) withholds authorization instead
    # of trusting a marker we couldn't actually consume. Blanking marker_ts on
    # failure reuses this file's own existing invalid-marker sentinel (see its
    # initialization above and the malformed-timestamp handling just above
    # this block) -- the later `[ -n "$marker_ts" ]` check further down
    # already treats an empty marker_ts as "no valid marker", so no new
    # variable is needed. The old `|| true` form let marker_ts/marker_guard
    # stay populated while the marker stayed on disk unconsumed, so a later
    # matching command within the remaining TTL could also be authorized by
    # the same once-intended marker -- found independently by both Devin and
    # Codex on the sibling git-guard-raw-destructive-cleanup.sh (PR #177), same
    # pattern here. An `if` construct is itself exempt from `set -e`/the ERR
    # trap, so this closes the gap without reopening the session-wide-lockout
    # risk the original `|| true` existed to prevent. See
    # git-guard-raw-destructive-cleanup.sh's own copy of this fix for the fuller
    # rationale and the one residual it explicitly leaves open.
    if ! rm -f "$MARKER"; then
      marker_ts=""
    fi
  fi
fi

GUARD_TYPE=""
SKILL_NAME=""
GH_SUBCOMMAND=""
SKILL_HANDLES=""
# gh(\.exe)? also catches the literal `gh.exe` invocation PowerShell callers sometimes use.
# Herestring, not `echo "$COMMAND" | grep -qE ...` -- under `pipefail`, a
# large-enough $COMMAND can SIGPIPE `echo` when `grep -q` exits on an early
# match, and pipefail then reports that non-zero exit even though grep
# matched -- an `if`/`elif` condition is exempt from `set -e` aborting on
# that, so a real match would silently read as "no match" and fall through
# to allow. See issue #87; git-guard-raw-pr-review.sh already uses this fix.
# Residual: if the herestring redirection itself fails (unwritable/full
# $TMPDIR), grep never runs and the condition reads as "no match" -> allow.
# Not caught by the ERR trap (if-conditions are exempt) -- same class as the
# pipe form's own fork-failure path, not a regression from it.
# Negated-identifier prefix class, not an enumerated one -- the old
# `(^|[;&|]|[[:space:]])` boundary missed `$(`, a backtick, and a
# path-qualified invocation's `/`, letting each bypass this guard with no
# marker check. `[^[:alnum:]_.-]` admits any of those as a valid boundary
# while still excluding `.`/`-`, so "gh" mid-identifier is never mistaken
# for an invocation start. The optional `['"]?` right after `(\.exe)?`
# tolerates a PowerShell quoted-path invocation's closing quote landing
# between the executable name and the required whitespace. See issue #85.
# Tradeoff, accepted: widening the boundary this way also makes a quoted
# textual *mention* of the guarded command (e.g. `grep -r "git commit" ./`)
# indistinguishable from an invocation, since a quote is just another
# non-identifier character -- such a mention now denies too. Fail-safe in
# direction; a real behavior change from before, worth knowing if a
# grep/rg call over this exact literal starts unexpectedly denying.
# Trailing boundary also widened the same way: an argument-less `` `gh pr
# create` ``/`$(gh pr merge)` left a `` ` ``/`)` immediately after the
# subcommand with no trailing whitespace, which the old `([[:space:]]|$)`
# didn't recognize as a boundary -- both are valid, real invocations with
# no required arguments.
# Flag tokens tolerated between `gh`, `pr` and the subcommand (live-verified on gh 2.45.0,
# 2026-10-08). cobra lets any flag valid on the FINAL command sit before the subcommand words, not
# only `-R`/`--repo`: `gh -R o/r pr merge`, `gh pr -R o/r merge`, `gh --repo=o/r pr create`,
# `gh --squash=true pr merge` and `gh --json=number pr view` all run, so a pattern requiring
# `pr <subcommand>` to be contiguous let each of them through with no marker check -- including the
# irreversible `gh pr merge`. GH_FLAGS is zero or more dash-prefixed tokens, each optionally followed
# by ONE value token that does not itself start with a dash (`--x=v`, `-xV`, `-x v` and a bare
# `--flag` all fit). It over-matches on purpose (it also accepts a nonsense `gh -x foo pr merge`) and
# over-matching only adds denies; a command without any dash-prefixed token before the subcommand
# matches exactly as before. Kept byte-identical to GH_FLAGS in git-guard-raw-pr-review.sh (the two
# guards are standalone scripts); tests/git-test-guard-raw-pr-ops.sh fails if the copies drift.
#
# `gh pr create` also has a built-in alias, `gh pr new` (verified: `gh pr new --help` prints the
# create help), so the create matcher accepts `create` or `new`. `merge` has no alias.
#
# Known residuals this does NOT close: (1) this guard matches the raw $COMMAND only, line by line --
# unlike git-guard-raw-pr-review.sh it has no COMMAND_FLAT continuation flattening and no
# COMMAND_DEQUOTED fallback, so quoted/escaped command words (`gh "pr" merge 5`, `gh \pr merge`) and
# backslash-newline continuations still evade it; porting that normalization is tracked as a
# follow-up (security review of this change, finding b3-3, which also exists for the old pattern);
# (2) a flag value whose source text contains whitespace that bash removes at expansion
# (`-R "$(echo o/r)"`), a value with a backslash-escaped or PowerShell backtick-escaped space,
# variable- or eval-built command words, user-defined `gh alias set` aliases and shell
# aliases/functions, and PowerShell's `--%`; also an escaped or doubled quote inside a quoted segment
# (`--body "say \"hi\" now"`, PowerShell `'it''s a b'`), an ANSI-C `$'a b'` value and an unbalanced
# quote. These sit outside a text pattern's reach and are covered only by this guard's
# policy-guardrail status. Flag and value tokens ARE modeled as shell words -- plain characters mixed
# with double- or single-quoted segments -- so `--subject "Release v2"`, `--subject="ship it now"`,
# `-b"two words"` and adjacent segments are each one word, as bash sees them, with exactly one parse
# per word.
# Accepted over-match (fail-safe): a flag placed before the subcommand whose VALUE equals a guarded
# word is read as the subcommand (`gh pr --search merge list` is denied although gh runs `pr list`).
GH_FLAGS='([[:space:]]+-([^[:space:]"'"'"']|"[^"]*"|'"'"'[^'"'"']*'"'"')*([[:space:]]+([^-[:space:]"'"'"']|"[^"]*"|'"'"'[^'"'"']*'"'"')([^[:space:]"'"'"']|"[^"]*"|'"'"'[^'"'"']*'"'"')*)?)*'
PR_CREATE_RE='(^|[^[:alnum:]_.-])gh(\.exe)?['"'"'"]?'"$GH_FLAGS"'[[:space:]]+pr'"$GH_FLAGS"'[[:space:]]+(create|new)([^[:alnum:]_.-]|$)'
PR_MERGE_RE='(^|[^[:alnum:]_.-])gh(\.exe)?['"'"'"]?'"$GH_FLAGS"'[[:space:]]+pr'"$GH_FLAGS"'[[:space:]]+merge([^[:alnum:]_.-]|$)'
if grep -qE "$PR_CREATE_RE" <<< "$COMMAND"; then
  GUARD_TYPE="gh-pr-create"
  SKILL_NAME="create-pr"
  GH_SUBCOMMAND="gh pr create"
  SKILL_HANDLES="template resolution, draft-vs-ready confirmation, and pre-flight commit checks"
elif grep -qE "$PR_MERGE_RE" <<< "$COMMAND"; then
  GUARD_TYPE="gh-pr-merge"
  SKILL_NAME="merge-pr"
  GH_SUBCOMMAND="gh pr merge"
  SKILL_HANDLES="readiness checks (draft/CI/reviews) and a merge-rights verification"
else
  exit 0
fi

if [ "$marker_guard" = "$GUARD_TYPE" ] && [ -n "$marker_ts" ]; then
  delta=$((now - marker_ts))
  if [ "$delta" -ge 0 ] && [ "$delta" -le 60 ]; then
    allowed=true
  fi
fi

if [ "$allowed" = true ]; then
  exit 0
fi

REASON="Raw \`$GH_SUBCOMMAND\` is blocked by git-kit's PR-operations guard. Use the \`$SKILL_NAME\` skill (\`/$SKILL_NAME\`) instead -- it handles $SKILL_HANDLES this raw invocation would skip. If this fired from inside $SKILL_NAME itself, its marker-write step is missing or ran too late -- the marker must be written immediately before this command. If this was a textual mention of the command (a grep/rg search pattern, a heredoc, a doc string) rather than an actual invocation, this guard cannot distinguish the two -- reword the literal or use \`Read\`/\`Grep\` instead of a shell search."

jq -n --arg reason "$REASON" \
  '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $reason}}'
exit 0
