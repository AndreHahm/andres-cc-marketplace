#!/bin/bash
# PreToolUse guard: hard-blocks a raw `gh pr review`, `gh pr comment`, or the
# equivalent `gh api` actions (a reply to a review comment, the REST
# `pulls/*/reviews` endpoint, or any GraphQL call such as the
# `resolveReviewThread` mutation) when the
# call wasn't immediately preceded by collaborating-on-a-pr's,
# explain-pr-changes's, codex-review-recovery's,
# or handling-review-findings's marker handshake. (triaging-dependabot-prs no longer
# uses this guard: it posts and closes only through its own scripts/dependabot_pr_action.py,
# which runs `gh` itself, checks the PR and builds the body in code.) Same mechanism as
# git-guard-raw-pr-ops.sh (see that script's header comment for the full
# marker-handshake rationale). merge-pr also writes this marker (issue #160),
# for the read-only `reviewThreads` lookup its own step 2 uses to count
# unresolved threads and, together with create-pr (step 5) and commit
# (step 16.5), for the SHA-bound Codex-bypass attestation `gh pr comment
# --body-file` (shared protocol: references/git-bypass-attestation-protocol.md
# step 3(c)). This guard has no exemption for that comment, so each of those
# callers writes the marker right before it. None of them calls the reply
# endpoint or the `resolveReviewThread` mutation. This guard can't tell a read-only query
# from a mutation once the marker is present (same accepted limitation as
# the other callers; see this file's own header further below on why a
# query/mutation carve-out was tried and abandoned) -- the narrowing is
# enforced by merge-pr's own SKILL.md instructions, not by this script.
#
# Deliberately narrow: `gh pr view` (read-only) and `gh pr edit` (used for
# non-review metadata edits across several skills) are NOT guarded here --
# only write actions a git-kit skill actually owns. The three `gh api`
# branches (REPLIES_RE/REVIEWS_RE/GRAPHQL_RE) below span-extract each `gh
# api` invocation's own argument range (from `api` up to the next `;`/`&`/`|`
# or end of string, issue #116/#120-style span-bounding) and match the
# endpoint/keyword anywhere WITHIN that span (not "does the endpoint sit
# immediately after `api`") specifically because `gh api` accepts flags
# between `api` and the endpoint, and accepts a leading `/` -- see each
# branch's own inline comment for the reasoning and the reachable-by-accident
# invocations this guards against. Span-bounded, not "does an api call and
# the endpoint text each appear anywhere in the whole command" as two fully
# independent conditions -- that whole-command form was this file's own
# original design and was found to be a live, false-positive-producing bug
# (PR #177): an unrelated benign `gh api` call chained with unrelated later
# text that happened to contain an endpoint substring could combine into a
# false deny. The `gh api graphql` branch denies by
# default for any `gh api graphql` invocation *whose command text this hook
# can actually see* -- an earlier revision of this file tried to carve out a
# narrow "verifiably read-only inline `reviewThreads` lookup, no `mutation`
# keyword, no indirection marker" exception instead, but that carve-out was
# substring matching against the raw command string, and substring matching
# a shell command string for safety is not a defensible security boundary:
# three independent reviewers (a live security-reviewer dispatch, then Codex
# and CodeRabbit on the resulting PR) each found a *different* way to make
# the literal substrings "reviewThreads"/"mutation" say something other than
# what the command actually executes -- `-F query=@file`/`$(cmd)`/backtick/
# `--input <file>` indirection, a plain shell variable holding the query
# (`gh api graphql -f query="$var"`), and adjacent-quote string concatenation
# splitting the literal word "mutation" across a quote boundary
# (`query='mut'"ation ..."`) so it never appears as a contiguous substring.
# Each fix closed one shape and the next reviewer found another -- the
# carve-out was removed rather than patched a fifth time. This means the
# `reviewThreads` read-only lookup now also requires the marker handshake,
# same as the mutation -- see `references/github-api-mechanics.md`'s
# "Resolving a review thread" section for the updated marker-timing guidance.
# **This is not a claim of unconditional coverage.** This file previously
# described a "known, disclosed residual" for a raw `gh api .../pulls/*`
# write call outside the shapes this file guards. Issue #86 narrowed that
# residual: `gh api ... repos/{owner}/{repo}/pulls/{n}/reviews` (the REST
# equivalent of `gh pr review --approve`/`--request-changes`) is now guarded
# too (see REVIEWS_RE below), verb-agnostic (GET-list and POST-submit both
# denied, matching this file's existing REPLIES_RE/GRAPHQL_RE convention --
# a verb-scoped regex is itself a bypassable substring check, and `gh api`
# defaults to POST the moment any `-f`/`-F` param is present, so the
# issue's own repro carries no explicit verb token to match on at all). A
# security-reviewer pass found this reaches further than git-kit's own
# `allowed-tools` grants: `plugin-devkit`'s `rules-extract` skill
# (`Bash(gh:*)`, no git-kit marker grant) read this same endpoint via raw
# `gh api` for its PR-review-mode data collection. Fixed in the same
# change: `rules-extract` migrated to `gh pr view --json reviews` (see
# `plugins/plugin-devkit/skills/rules-extract/references/pr-review-mode.md`'s
# Step P3), which this guard never touches. Verified two ways, not one: an
# instruction-level grep for the literal endpoint string across every
# plugin's actual documented commands (not just its `allowed-tools` grant
# list) found `rules-extract` as the only Claude-Code-executed component
# that actually issued this call -- a broad grant alone doesn't mean a
# conflict, since several other components (`pdk-extract-rules`/`pdk-apply-rules`
# commands, `rules-apply`, git-kit's own `codex-review-recovery`) hold a
# blanket `Bash(gh:*)`/`Bash(gh api *)`/`Bash(gh api:*)` grant reaching this
# endpoint but never instruct a call to it. gh-operations' own quality gate
# separately confirms the write side specifically was already a known,
# deliberately-avoided conflict before this change ("cannot be scoped
# narrower than the merge/review write paths it would also reach").
# **Deliberately still unguarded**, unlike the above: `gh api ...
# repos/{owner}/{repo}/issues/{n}/comments` (the REST equivalent of
# `gh pr comment`, since PRs share the Issues API for comments) -- issue
# #86 also named this endpoint, but both `gh-operations`
# (`Bash(gh api repos/*/issues:*)`, with a documented example using exactly
# this endpoint) and `github-issue-lifecycle`
# (`Bash(gh api repos/*/issues/*:*)`, broader still) already have a
# legitimate, currently-functioning grant reaching it for genuine
# issue-commenting -- and a PR number and an issue number share the same ID
# space, so "commenting on issue #45" and "commenting on PR #45" are
# syntactically identical at this endpoint; no regex can tell them apart.
# Guarding it would break those two skills' existing functionality, not
# just close a gap. Left open by explicit decision (2026-08-28), not an
# oversight -- closing it needs a coordinated fix across those two skills
# (a marker handshake, or switching their raw `gh api` usage to
# `gh issue comment`) before this file can safely guard the endpoint too.
# Out of scope by construction, not by decision: `.github/workflows/
# await-codex-review.yml` also calls the reviews endpoint directly, but a
# `PreToolUse` hook only ever fires on a Claude Code tool call, never on a
# CI job step -- this guard has no way to reach it and none is needed.
# A second residual, previously tracked in issue #85
# alongside the one below, is now fixed: the shared command-word prefix
# class (below, and in this file's other two `gh` matches) is now a
# negated-identifier class (`(^|[^[:alnum:]_.-])`) that recognizes `$(`, a
# backtick, a path-qualified invocation's `/`, and a PowerShell quoted-path
# invocation's closing quote as valid boundaries -- closing the
# `tid=$(gh api graphql -f query=...)` / `` `gh api graphql ...` `` bypass
# this file and the four sibling guard scripts previously shared. One
# residual from issue #85 remains open, tracked there still: a `gh api
# graphql` call reached through a script file this hook never inspects
# (e.g. `bash some-script.sh`, where the script's own body runs `gh api
# graphql` internally) stays invisible to this guard by construction, since
# the tool call's own command text never contains the literal words this
# file matches on -- no regex change can close that gap.
# A third residual, surfaced by a security-reviewer pass on 2026-08-22 while
# adding handling-review-findings's new `gh pr comment` trigger-post call
# (unrelated to the two above): the `git rev-parse --git-dir` check just
# below allows unconditionally when it finds no repository, before any
# subcommand match runs -- but every command this file guards, including
# `gh pr comment -R "<owner>/<repo>"` and the `gh api repos/{owner}/{repo}/...`
# shapes, works fine outside a local git repo, so "not in a git repo --
# nothing to guard" doesn't actually hold for this file's own guarded
# commands. Deliberately left unfixed here: this ordering is shared by the
# sibling guard scripts too, and reordering it deserves its own dedicated
# review rather than a side effect of one skill's narrower feature change.
# A fourth residual (formerly listed here as "fourth and fifth"), surfaced by a security-reviewer
# pass dispatched on this file's own round-5 fixes (round 6, PR #380), is now FIXED (issue #386,
# item 5/M1) after FOUR design attempts, three of which were each defeated by a live-verified bypass
# found on review -- the `api`/`review`/`comment` subcommand word in each prefix regex below
# previously had to appear as a bare, unquoted, unescaped word to match at all, so a quoted
# (`"api"`/`'api'`) or backslash-escaped (`gh \api ...`) subcommand word produced no prefix match and
# silently skipped the whole span-scanning apparatus below. The final design: `gh
# api`/`review`/`comment` detection still requires a bare, unquoted word in the actual scanned text
# (COMMAND_FLAT is never abandoned for a dequoted rendering during span extraction, since that
# destroys the quote-tracking the scanner depends on); a SEPARATE, presence-based check denies
# whenever the command contains any quote/backslash byte at all AND a blunt quote-stripped rendering
# of it contains BOTH a bare `gh api` prefix AND a dangerous endpoint anywhere. See API_SPAN_PREFIX_RE
# and COMMAND_DEQUOTED's own comments, further below, for the full history of why each of the three
# earlier attempts (a scan-target switch; a widened literal-alternation regex; a raw match-count
# comparison) was reverted, and why the final design can't be defeated the same way.
#
# The former fifth residual (scan-time budget/cap sizing) is also now FIXED (issue #386, item
# 6/M2): the old ~2.7s/50KB "one unspecified platform" estimate is superseded by a real measurement
# on Git Bash on Windows (this file's own comments elsewhere already name that as a real target
# platform) showing super-linear, not linear, growth -- 40KB->5.7s, 80KB->16.5s (already past this
# hook's own 15s timeout), 128KB->33.5s. `API_SPAN_MAX_LEN` below is lowered accordingly, and a new
# `allowed=true` short-circuit (right after marker consumption, before this scan even starts) means
# a legitimate marker-authorized call no longer pays this cost at all regardless of size -- see both
# of those code comments for the full detail.
#
# Also disclosed here, not a new residual but a gap in an EXISTING one above: issue #85's own
# residual (two paragraphs up) covers a `gh api graphql` call reached through a script file this
# hook never inspects -- the same construction applies to a user-defined `gh alias set` alias that
# expands to `api .../reviews`-shaped text; the alias invocation's own command text never contains
# the literal words this file matches on, so it's invisible to this guard by the same mechanism.
# A sixth residual, from a security-reviewer pass dispatched on this file's own round-8 fixes (PR
# #380): the endpoint regexes below, plus the round-8 quote/backslash-dequoted check, all match
# against the command's own literal text -- a dangerous endpoint reconstructed only at bash's own
# variable- or command-substitution-expansion time (`EP=repos/o/r/pulls/5/reviews; gh api $EP ...`,
# or `gh api $(printf repos/o/r/pulls/5/revi; printf ews) ...`) is invisible to this guard the same
# way a script-file or alias indirection already is -- no regex over the literal command text can
# reconstruct what a shell variable or a command substitution's own output will evaluate to.
# Accepted residual, not closable by regex -- tracked in issue #386, not silently dropped.
#
# issue #386 also tracked several other items, updated here to their current, real status (not all
# fixed in the same round as the two above):
# - PowerShell typographic quotes (U+2018/2019/201A/201B/201C/201D/201E are real quote characters to
#   PowerShell's own tokenizer but ordinary multi-byte text to this scanner under `LC_ALL=C`), plus
#   the separately-tracked PowerShell block-comment/`--%`/here-string/script-block gaps (see this
#   scanner's own force_deny comment further below) -- still deferred. A live `pwsh` became available
#   in the environment that fixed the two items above, unlike every prior session that deferred these
#   for lack of one, but modeling and verifying four-plus new PowerShell-specific constructs properly
#   is a large enough scope to warrant its own dedicated round rather than being bundled in here.
# - Diagnostics-log hardlink gap (a symlink is rejected via `-L`, but a hardlink to another file the
#   same user owns is not) -- still deferred. A correct, portable fix needs either a GNU-only
#   `stat -c %h` (breaks on BSD/macOS `stat`, which this file's own test suite already treats as a
#   real portability concern elsewhere) or a new script dependency this file doesn't otherwise
#   require (only `jq` is a hard dependency today) -- judged disproportionate to this item's own
#   documented low impact (the appended content isn't attacker-controlled, and anyone who could
#   create a hardlink inside `.git` could already forge the marker file).
# - Diagnostics-log TOCTOU race (between the `-L`/`-e`/`-f` checks and the actual `>>` open) --
#   still deferred, same "already needs .git write access" precondition as the hardlink item above.
# - The round-8 RS-byte (0x1E) early-deny check still runs before marker consumption and the
#   diagnostics start-log write further below, so it still leaves a valid marker unconsumed and
#   produces no diagnostics entry when it denies -- NOT fixed this round (an attempt to relocate it
#   was reverted mid-session rather than risk a rushed edit to this specific check's position;
#   tracked for a follow-up that can give it its own dedicated review). The round-8 CR-byte
#   early-deny check, despite being grouped with RS-byte in the original report, turns out to
#   already run AFTER marker consumption and the diagnostics start-log in the current script (this
#   was a stale detail in the original report, corrected here, not a fix made in this round) -- it
#   does, however, still deny even when a marker is present, which is intentional (see the new
#   `allowed=true` short-circuit's own comment for why that's preserved on purpose).
# - Whether a NUL byte embedded in the JSON command survives `jq -r` intact or gets silently
#   truncated is now RESOLVED, verified benign: `jq -r` correctly decodes an escaped `\u0000`, but
#   bash's own command substitution (`COMMAND=$(jq -r ...)`) silently drops the NUL byte (a
#   well-documented bash behavior, confirmed live here) rather than truncating -- and since a real
#   shell command can never contain an actual NUL byte in argv at the OS level regardless (NUL is
#   the C-string terminator), this was never an exploitable bypass surface. No code change needed.
set -euo pipefail
# Force byte-consistent indexing for extract_api_span/find_api_spans below (issue #365 round-2
# security review, finding C2): grep -boE reports a BYTE offset, but bash's own ${#var}/
# ${text:i:1} are CHARACTER-indexed in a multibyte locale -- one non-ASCII character anywhere
# before a `gh api` match (e.g. an em dash in preceding `echo` text) silently shifts every
# downstream index, truncating the extracted span before the real endpoint. LC_ALL=C makes both
# sides byte-indexed, closing the drift. Verified live: a command containing `echo "done — next";
# gh api repos/o/r/pulls/5/reviews ...` was allowed through before this line was added, denied
# after. Also verified this doesn't change this file's other locale-sensitive behavior in a way
# that weakens it: grep -E's `[[:alnum:]]`/`[[:space:]]` classes become ASCII-only under C, which
# only narrows what counts as an identifier/boundary character -- every regex in this file already
# assumes ASCII command syntax, so this is a no-op in practice for the patterns actually used here.
export LC_ALL=C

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
# trap does close: an ordinary command failure that would otherwise crash the script and let the guarded command
# through with no marker check at all. See issue #83. (The malformed-JSON
# case just below already has its own explicit fail-closed handling; this
# trap is defense-in-depth for any other unexpected crash in this file.)
fail_closed_deny() {
  cat <<'EOF' || true
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "git-kit's reviewer-action guard failed unexpectedly and could not verify the command is safe -- denying by default rather than allowing it through unguarded."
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
    "permissionDecisionReason": "git-kit's reviewer-action guard requires `jq`, which isn't available in this environment -- install jq or this guard cannot verify the command is safe."
  }
}
EOF
  exit 0
fi

# A malformed-JSON failure here must fail closed, not crash-then-warn: under `set -e`, an unguarded
# `jq` failure aborts the script before any explicit-deny path runs, and a crash then lets the guarded command through with only a warning unless the hook is
# registered with "onFailure": "block" (issue #1034) -- the same fail-open shape the missing-jq-binary check above already guards against, just one step later.
INPUT=$(cat)
DENY_MALFORMED='{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "git-kit'"'"'s reviewer-action guard could not parse the tool-call input as JSON -- failing closed rather than letting a malformed-input crash silently allow the command through."
  }
}'
TOOL_NAME=$(jq -r '.tool_name // empty' <<< "$INPUT") || { echo "$DENY_MALFORMED"; exit 0; }
COMMAND=$(jq -r '.tool_input.command // empty' <<< "$INPUT") || { echo "$DENY_MALFORMED"; exit 0; }

if { [ "$TOOL_NAME" != "Bash" ] && [ "$TOOL_NAME" != "PowerShell" ]; } || [ -z "$COMMAND" ]; then
  exit 0
fi

# `extract_api_span`/`find_api_spans` (below) serialize their own return values using a literal
# ASCII RS (0x1E) byte as the field delimiter between the collapsed/raw/force_deny fields. If the
# command text itself contains a literal 0x1E byte (fully legal inside a quoted shell argument,
# e.g. via `$'\x1e'`), it gets copied into the scanner's own "collapsed"/"raw" output alongside the
# real delimiters, and the caller's `${var%%$'\x1e'*}`-style field-splitting stops at whichever 0x1E
# comes first -- the attacker's injected one, not the real one -- truncating both parsed fields
# short of the actual dangerous endpoint text even though real bash still routes it to `gh`
# untouched. Live-verified: `gh api 'a<RS>b<RS>c' repos/o/r/pulls/5/reviews -f event=APPROVE` reaches
# `gh` with the reviews endpoint as its own clean, unmodified argument, but this guard allowed it
# before this check (Codex finding, PR #380 round 8). 0x1E has no legitimate purpose in a real shell
# command; rejecting its mere presence outright, before any span-extraction runs, is fail-closed and
# sidesteps the whole delimiter-injection class rather than trying to make the parser injection-safe.
case "$COMMAND" in
  *$'\x1e'*)
    cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "git-kit's reviewer-action guard detected a literal ASCII record-separator (0x1E) byte in this command -- this guard's own internal parser uses that byte as a field delimiter, so denying outright avoids a delimiter-injection bypass rather than risking a desynced parse."
  }
}
EOF
    exit 0
    ;;
esac

# Consume our own marker on every Bash/PowerShell call, before the subcommand
# match below -- not just on the call that turns out to match. See
# git-guard-raw-destructive-cleanup.sh's header comment for the full rationale
# (consuming only inside the match branch let a marker survive its full 60s
# TTL through any number of intervening non-matching commands). Only a marker
# whose `guard` field is this guard's own type ("gh-pr-review") is touched --
# a marker written for a sibling guard is left alone.
GIT_DIR=$(git rev-parse --git-dir 2>/dev/null) || exit 0 # not in a git repo -- nothing to guard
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
# A named function, not an inline `trap '...' EXIT` string -- ShellCheck's SC2154 ("rc is
# referenced but not assigned") can't track an assignment made inside a trap's own single-quoted
# argument, even though `rc=$?` genuinely runs before `"$rc"` is read there; a real function
# resolves this cleanly since `local rc=$?` and its later use are both ordinary statements in the
# same scope (Codacy, PR #380). `local rc=$?` is still captured FIRST, on its own statement -- a
# command substitution later in the same printf argument list (the `$(date ...)` call) would
# otherwise overwrite `$?` before it's read, silently logging date's own exit status instead of
# this script's real one. The write is wrapped in a `{ ...; }` group before `2>/dev/null` (not
# appended directly to the `printf`), since a failed `>> "$DIAG_LOG"` open reports its own error to
# stderr *before* an inline `2>/dev/null` on the same simple command takes effect -- live-verified:
# an ungrouped `printf ... >> file 2>/dev/null` still leaks "Permission denied" to real stderr on a
# failed open, while `{ printf ... >> file || true; } 2>/dev/null` reliably suppresses it
# (CodeRabbit finding, PR #380).
guard_diag_log_finish() {
  local rc=$?
  if [ ! -L "$DIAG_LOG" ] && { [ ! -e "$DIAG_LOG" ] || [ -f "$DIAG_LOG" ]; }; then
    { printf '%s guard=%s event=finish exit=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$DIAG_GUARD_NAME" "$rc" >> "$DIAG_LOG" || true; } 2>/dev/null
  fi
}
trap guard_diag_log_finish EXIT

now=$(date +%s)
allowed=false

if [ -f "$MARKER" ]; then
  read -r guard ts _skill < "$MARKER" || true
  guard="${guard:-}"  # defensive: a concurrent/partial read under `set -u` must degrade to "no marker", never crash
  if [ "$guard" = "gh-pr-review" ]; then
    case "${ts:-}" in '' | *[!0-9]*) ts="" ;; esac  # digits-only -- never reaches arithmetic otherwise
    if [ -n "$ts" ] && [ "${#ts}" -gt 10 ]; then ts=""; fi  # bound magnitude -- 10 digits covers epoch seconds until year 2286; robustness hardening (bash arithmetic silently wraps an oversized literal rather than erroring), not a bypass fix -- anyone who can write ts already controls the marker file
    if [ -n "$ts" ]; then
      ts=$((10#$ts))  # force base-10 -- a leading-zero epoch would otherwise be misread as octal
      delta=$((now - ts))
      if [ "$delta" -ge 0 ] && [ "$delta" -le 60 ]; then
        allowed=true
      fi
    fi
    # `if ! rm -f ...; then ...` -- not the earlier `rm -f "$MARKER" || true` --
    # so a genuinely failed deletion (e.g. .git becomes read-only/permission-
    # restricted after the marker was written, the marker file itself still
    # readable) withholds authorization instead of trusting a marker we
    # couldn't actually consume. The old `|| true` form let `allowed` stay
    # `true` from the check above while the marker stayed on disk unconsumed,
    # so a later matching command within the remaining TTL could also be
    # authorized by the same once-intended marker -- this exact file/line was
    # Devin's own cited example (SEC finding, PR #177), independently
    # confirmed by Codex on the sibling git-guard-raw-destructive-cleanup.sh. An
    # `if` construct is itself exempt from `set -e`/the ERR trap, so this
    # closes the gap without reopening the session-wide-lockout risk the
    # original `|| true` existed to prevent. See
    # git-guard-raw-destructive-cleanup.sh's own copy of this fix for the fuller
    # rationale and the one residual it explicitly leaves open.
    if ! rm -f "$MARKER"; then
      allowed=false
    fi
  fi
fi

# Short-circuit here, before the expensive per-character span scan further down, once a valid
# marker has already authorized this exact call -- added alongside the #386 cost-model fix below.
# Previously this file computed `allowed` here but only acted on it at the very end (the
# `if [ "$allowed" = true ]; then exit 0; fi` a few hundred lines down), meaning a legitimate,
# marker-authorized call still paid the full extract_api_span/find_api_spans scan cost even though
# its outcome could never change the final decision. Live-measured on this environment (Git Bash on
# Windows -- see API_SPAN_MAX_LEN's own comment below for the numbers): that scan already exceeds
# this hook's own 15s timeout well under the old 131072-byte cap, so an authorized call with a large
# `gh api` argument (a sizeable --input payload or GraphQL query from collaborating-on-a-pr/
# handling-review-findings/codex-review-recovery) was just as much at risk of the timeout-then-
# fail-open failure mode (before issue #1034's `onFailure: "block"`; now timeout-then-block) as an unauthorized one, despite already being safe to
# allow. This is the identical `allowed` value the pre-existing end-of-file check already used --
# same variable, same threshold, same effect -- just read earlier, so the semantics for every
# already-covered case (allow, deny, marker absent/expired/wrong-guard) are unchanged; only the
# marker-authorized case now skips work that could never have changed its own outcome. The RS-byte
# (0x1E) check above this point still runs and still denies unconditionally, regardless of
# `allowed` -- preserved as-is. The lone-CR check, however, sits BELOW this point (it inspects
# COMMAND_FLAT, which isn't computed yet here), so exiting on `allowed` alone at this exact spot
# would let a marker-authorized call skip that check entirely -- a real narrowing of its existing
# "deny regardless of marker" defense-in-depth guarantee that a raw `$COMMAND` scan for any `\r`
# byte here (not just a lone one) closes conservatively: a genuine CRLF pair also contains `\r`, so
# this is broader than the real lone-CR check and skips the fast path in some legitimate
# CRLF-terminated cases it doesn't strictly need to -- a missed optimization, never a missed deny,
# consistent with this file's own fail-safe-over-efficient tradeoff elsewhere (e.g. force_deny's own
# over-approximated span).
if [ "$allowed" = true ] && [[ "$COMMAND" != *$'\r'* ]]; then
  exit 0
fi

# Normalized copy of $COMMAND for every match below (pr review/pr comment, and
# the API_SPANS extraction further down) -- a backslash-continued (Bash) or
# backtick-continued (PowerShell) `gh api ...` invocation is one logical
# command but multiple lines to a line-oriented `grep`, so span extraction via
# `grep -oE` only ever saw the first line, silently missing an endpoint match
# sitting on a later line -- live-verified as a real bypass (a
# `gh api \` + newline + `-X POST \` + newline + `repos/.../reviews \` +
# newline + `-f event=APPROVE` call was allowed through entirely). Found by a
# security-reviewer pass on this same span-scoping fix (PR #177) -- the fix
# ports git-guard-raw-destructive-cleanup.sh's own COMMAND_FLAT normalization
# (issue #116), which that file needed for the identical reason. See that
# file's own COMMAND_FLAT definition for its own two-part rationale
# (CRLF-first stripping, per-shell continuation character). A third point is
# specific to THIS file, not documented on the sibling: bare `grep -q` on raw
# $COMMAND for the `pr review`/`pr comment` checks below was ALSO
# line-oriented and vulnerable to the same continuation-escaping gap, just
# pre-existing rather than introduced by this fix -- not previously disclosed
# anywhere in this file until now.
COMMAND_FLAT="${COMMAND//$'\r\n'/$'\n'}"
# Only a genuine CRLF pair is collapsed above, not every lone CR -- an unconditional blanket strip
# of every CR byte (this file's own earlier form) changes what the scanner sees relative to real
# bash whenever a lone CR (not part of CRLF) sits next to a backslash or a quote: e.g. a backslash
# immediately followed by a real CR is bash's own "escape this literal character" rule, embedding a
# literal CR into the current word with the backslash consumed -- stripping that CR out from under
# the scanner turns `\<CR>'x;y'` into `\'x;y'`, which the scanner reads as an escaped (non-opening)
# quote, so it treats the unquoted `;` right after as a real top-level separator and ends the span
# before a dangerous endpoint that, in real bash, was still part of the very same word/span. Same
# delimiter-desync class as the 0x1E check above, via a different byte. Live-verified: `gh api -H
# \<CR>'x;y' repos/o/r/pulls/5/reviews -f event=APPROVE` reaches `gh` with the reviews endpoint as
# its own clean argument, but this guard allowed it before this check (security-reviewer finding on
# PR #380 round 8's own fixes). A lone CR has no legitimate purpose in a real shell command outside
# a CRLF pair; rejecting its mere presence outright, before any further flattening or span-
# extraction runs, is the same fail-closed choice the 0x1E check above already makes.
case "$COMMAND_FLAT" in
  *$'\r'*)
    cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "git-kit's reviewer-action guard detected a lone carriage-return byte (not part of a CRLF pair) in this command -- this guard's own command-flattening step can only safely collapse a full CRLF pair, so a bare CR is denied outright rather than risking a desynced parse."
  }
}
EOF
    exit 0
    ;;
esac
if [ "$TOOL_NAME" = "Bash" ]; then
  COMMAND_FLAT="${COMMAND_FLAT//$'\\\n'/}"
elif [ "$TOOL_NAME" = "PowerShell" ]; then
  COMMAND_FLAT="${COMMAND_FLAT//$'`\n'/}"
fi
COMMAND_FLAT="${COMMAND_FLAT//$'\n'/;}"
# De-fang redirection operators that contain a `;`/`&`/`|` byte the span
# scanner below would otherwise mistake for a real command separator -- still
# needed after issue #365's tokenizer fix, since that scanner reads one
# character at a time with no operator-level look-ahead, so an un-de-fanged
# `&>` would still hit its lone `&` and terminate the span there. A numbered-
# fd form (e.g. `2>&1`) is still covered -- the substring match below fires
# regardless of a leading digit (security-reviewer pass, PR #380 round 8;
# corrects an earlier version of this comment that named `2>&1` itself as an
# unhandled example, which it never was). Narrows, doesn't close, a distinct
# residual from #365's own (now-closed) one: any OTHER redirection form
# containing one of these bytes that isn't one of the four operators below
# would still be misread the same way -- same operator set and same
# rationale as git-guard-raw-destructive-cleanup.sh's own copy of this fix
# (issue #120); see that file's own comment for the full per-operator
# coverage table.
COMMAND_FLAT="${COMMAND_FLAT//&>/ >}"
COMMAND_FLAT="${COMMAND_FLAT//>&/> }"
COMMAND_FLAT="${COMMAND_FLAT//<&/< }"
COMMAND_FLAT="${COMMAND_FLAT//>|/> }"

# (issue #386, M1) A blunt quote/backslash-stripped rendering of the WHOLE command, used below as a
# fallback prefix check for the `gh pr review`/`gh pr comment` checks ONLY -- same blunt technique
# this file already uses for api_span_dequoted further down (removing every `'`/`"`/`\` byte, not a
# precise bash-quote-removal emulation). Closes a real, live-verified bypass: `gh "pr" "review"
# ...`/`gh \pr \review ...` (quoted/escaped subcommand words) matched neither check, silently
# allowing the call through. Checking this dequoted rendering as a fallback (only when the plain
# rendering finds no match -- see PR_REVIEW_RE/PR_COMMENT_RE's own use below) is safe here because
# these two checks only ever set GH_SUBCOMMAND directly on a match -- there's no further span
# extraction of the dequoted text afterward that could be corrupted by the missing quote context.
#
# NOT used as a scan-target fallback for the `gh api` path below -- three earlier attempts at that
# (switching the whole api-span scan to dequoted text; widening API_SPAN_PREFIX_RE itself with a
# literal-forms alternation; a raw match-COUNT comparison between COMMAND_FLAT and COMMAND_DEQUOTED)
# were each defeated by a security-reviewer pass finding a new bypass. The `gh api` path instead
# checks for PRESENCE, not a count, at API_SPAN_PREFIX_RE's own point of use further below -- see
# that check's own comment for the current design and the full history of why the three earlier
# attempts were reverted.
#
# Strips a leading ANSI-C/locale quote marker (`$'`/`$"`) before stripping the bare quote characters
# below, not just `'`/`"`/`\` -- found via this session's own direct testing (not by review): `gh
# $'api' repos/o/r/pulls/5/reviews ...` still bypassed an earlier version of the fallback check
# without this, since dequoting only removed the `'` but left the `$` immediately before "api",
# which the boundary-based prefix regexes don't recognize as adjacent to "api" the way a bare word
# is. Stripping the `$` together with its quote character (whichever bash quoting form it
# introduces) closes this the same way the other quote-splitting forms are already closed -- this is
# a blunt, unconditional textual substring removal (not scoped to only a real ANSI-C-quote context),
# consistent with this file's existing dequoting technique elsewhere: over-broad is the safe
# direction here, never under-broad.
COMMAND_DEQUOTED="${COMMAND_FLAT//\$\'/}"
COMMAND_DEQUOTED="${COMMAND_DEQUOTED//\$\"/}"
COMMAND_DEQUOTED="${COMMAND_DEQUOTED//\'/}"
COMMAND_DEQUOTED="${COMMAND_DEQUOTED//\"/}"
COMMAND_DEQUOTED="${COMMAND_DEQUOTED//\\/}"

GH_SUBCOMMAND=""
# gh(\.exe)? also catches the literal `gh.exe` invocation PowerShell callers sometimes use.
# The `gh api` branch below span-extracts each invocation (API_SPAN_PREFIX_RE
# + API_SPANS further down) rather than checking a single combined regex,
# because `gh api` accepts flags (`-X POST`, `-H ...`) between `api` and the
# endpoint, and accepts the endpoint with or without a leading `/` or a full
# `https://api.github.com/...` prefix -- unlike `pr review`/`pr comment`
# below, which can safely require the subcommand word to sit immediately
# after `gh`. A single combined regex expecting the endpoint immediately
# after `api` misses all of those, letting a perfectly ordinary
# `gh api -X POST repos/.../replies` invocation fall through unguarded.
# Flag tokens ARE tolerated between `gh` and `api` (re-verified live on gh 2.45.0, 2026-10-08):
# cobra lets a flag valid on the FINAL command sit before the subcommand words, so
# `gh --method=POST api repos/...`, `gh -XPOST api ...` and `gh -f event=APPROVE api ...` all run, and
# the old prefix (`gh` + whitespace + `api`) never saw any of them. `-R`/`--repo` specifically ARE
# rejected before `api` (it does not define them) -- the 2026-08-21 revision of this comment tested
# only those two flags and wrongly concluded no `gh <flag> api ...` invocation exists. An even earlier
# revision widened this prefix on an unverified assumption and regressed its leading boundary (it
# dropped bare-whitespace/`env`-prefixed/indented `gh api ...` as valid prefixes); this widening keeps
# the original leading boundary `(^|[^[:alnum:]_.-])gh` untouched and only inserts the flag group
# (the same one as GH_FLAGS below, written out literally because the unit tests extract this line
# verbatim) between `gh` and `api`. `grep -bo`'s match END is where extract_api_span starts reading the
# argument span. It is NOT guaranteed to be the end of this invocation's own `api`: grep -o returns the
# LONGEST match, so a flag's optional value token can swallow a later `api` word and push the match
# end past the real endpoint (`gh -XPOST api -i repos/o/r/pulls/5/reviews ... -p api`). The caller loop
# therefore also checks each matched prefix's own text against the endpoint regexes (b3r-1) -- see the
# loop just above the span loop.
#
# Deliberately NOT widened to recognize a quoted/escaped `api` word directly (issue #386, M1) --
# two attempts at that were each defeated by a security-reviewer pass:
# - Attempt 1: switch the whole scan to a blunt quote-stripped COMMAND_DEQUOTED whenever the plain
#   rendering had no prefix match at all. Broke extract_api_span's own quote-tracking (a quoted `;`
#   in the dequoted text reads as a real separator, ending the span before a real endpoint after it)
#   and was all-or-nothing (one benign plain `gh api` call earlier in a chained command silently
#   disabled detection of a quoted one later). Both live-verified bypasses.
# - Attempt 2: widen THIS regex itself to a bare-or-quoted-or-escaped alternation
#   (`['"]?api['"]?` plus optional leading `\`). A second review round found bash accepts
#   effectively unbounded OTHER ways to spell the same word via adjacent empty-quote concatenation
#   at arbitrary internal positions (`gh ''api ...`, `gh a''pi ...`, `gh a\pi ...`, `g''h api ...`,
#   ...) that no finite enumeration of "quoted forms" can ever cover -- and separately, the
#   trailing `['"]?` this attempt added could consume an UNMATCHED quote (e.g. `gh api'' -H
#   'x;y' ...`), starting the scanner in a false in-quote state and hiding a real endpoint the same
#   way. Both live-verified as new bypasses of attempt 2.
# A third attempt (compare how many times this SAME narrow, unwidened regex matches in COMMAND_FLAT
# vs. COMMAND_DEQUOTED, denying only if the dequoted count was higher) was also reverted -- a
# security-reviewer pass found "decoy cancellation" defeats a pure count comparison: dequoting can
# REMOVE a match as well as add one (this regex's own leading boundary accepts a `'`/`"`/`\` byte as
# valid, so a decoy match visible only in COMMAND_FLAT because of a stray quote/backslash elsewhere
# in the command disappears after dequoting), and a decoy that exactly offsets a real hidden
# invocation's gain leaves the counts equal with the check never firing. Live-verified bypass.
# Fixed instead (fourth and final design) by dropping the count comparison for PRESENCE: deny
# whenever the command contains any quote/backslash byte at all (COMMAND_FLAT != COMMAND_DEQUOTED)
# AND COMMAND_DEQUOTED contains BOTH a bare `gh api` prefix AND a dangerous endpoint anywhere --
# never depends on relative counts, so a decoy can no longer cancel anything out. See that check's
# own comment, at this regex's own point of use further below, for the full detail and why this also
# avoids attempt 1's span-corruption problem (it never runs extract_api_span on dequoted text at all).
API_SPAN_PREFIX_RE='(^|[^[:alnum:]_.-])gh(\.exe)?['"'"'"]?([[:space:]]+-([^[:space:]"'"'"']|"[^"]*"|'"'"'[^'"'"']*'"'"')*([[:space:]]+([^-[:space:]"'"'"']|"[^"]*"|'"'"'[^'"'"']*'"'"')([^[:space:]"'"'"']|"[^"]*"|'"'"'[^'"'"']*'"'"')*)?)*[[:space:]]+api'
# Boundary classes below are "not alnum/underscore" (leading) and "not alnum/underscore/hyphen"
# (trailing), not the narrower "whitespace or /" used previously -- a quoted endpoint
# (`gh api "repos/.../replies"`, single-quoted, or the trailing `)`/backtick of a `$(...)`/
# backtick command substitution) has a quote/paren/backtick character immediately before or after
# the endpoint text, which the narrower classes didn't treat as a valid boundary, letting a quoted
# invocation bypass both branches entirely despite being a completely ordinary way to write one of
# these commands.
# issue #93 (endpoint match not bound to its own gh api invocation -- a flag value like
# `-f body=graphql` can trigger GRAPHQL_RE even though the real endpoint is benign) is DELIBERATELY
# NOT fixed here, after two independent attempts each reopened a worse bug (a bypass, not a false
# positive) rather than closing the gap cleanly:
# - Attempt 1: exclude `=` from the leading boundary class outright. A security-reviewer pass found
#   this blocked bash parameter-expansion-with-default syntax (`${x:=repos/.../reviews}`), which
#   places the real, clean endpoint argument immediately after a literal `=` too -- live-verified
#   bypass: `gh api ${x:=repos/o/r/pulls/5/reviews} -f event=APPROVE` was allowed through.
# - Attempt 2: re-admit `=` specifically after the literal `${name:=`/`${name=` sequence. A second
#   review round found this only covers that one shape -- `gh api $(x=repos/o/r/pulls/5/reviews;
#   echo $x) -f event=APPROVE` and `gh api -f ${y:=k=repos/o/r/pulls/5/reviews} ${y#*=} -f
#   event=APPROVE` both still place a real, clean endpoint argument right after a literal `=`,
#   through different bash constructs the narrow re-admission didn't anticipate -- both live-verified
#   as new bypasses of attempt 2.
# The pattern across both attempts: bash has an effectively unbounded number of ways to place literal
# text immediately after a literal `=` and have it still evaluate to a genuine positional argument at
# execution time (parameter-expansion defaults, subshell variable assignment, nested expansions,
# ...) -- enumerating "legitimate `=`-preceded shapes" one exception at a time is the same
# unwinnable-by-construction problem this file's own established philosophy already rejects
# elsewhere (see the force_deny comment further below: "rather than implement a real
# case/heredoc/comment parser, deny outright"). Reverted to the ORIGINAL boundary (no `=` exclusion
# at all) rather than continuing to chase this -- #93's false positive stays open, undefended,
# because a false positive (over-denying a benign call) is the acceptable failure direction this file
# has consistently chosen throughout its history; a bypass (under-denying a dangerous one) never is.
# Tracked in issue #93, explicitly not closed by this PR.
REPLIES_RE='(^|[^[:alnum:]_])repos/[^[:space:]]+/pulls/[^[:space:]]+/comments/[^[:space:]]+/replies([^[:alnum:]_-]|$)'
# Known residual (issue #403, Gap 2): GRAPHQL_RE matches the bare word "graphql" anywhere within the
# extracted `gh api` argument span, including inside an unrelated flag's quoted value (e.g. a REST
# `search/issues` call whose `-f q="... graphql ..."` search-query text merely contains the word), not
# only when `graphql` is the actual endpoint being called. Deliberately not narrowed further: a
# positional "is this actually the endpoint token, not buried in a flag value" check would need real
# argument parsing, and this file's own history above (REPLIES_RE/REVIEWS_RE's `=`-boundary saga, the
# `reviewThreads`/`mutation` carve-out removed after three independent bypasses) already establishes
# that substring-based narrowing attempts on these span-scoped regexes get defeated by review, not
# hardened by it. The same false positive also fires earlier, before span extraction even runs: the
# quoted/escaped-invocation fallback check further below (see API_SPAN_PREFIX_RE's own comment) denies
# any command containing a quote/backslash byte whose dequoted form has both a bare `gh api` prefix and
# this word anywhere in it — so a quoted call with "graphql" in unrelated data is caught by either path.
# This false-positive denies a benign call (fails closed), not a bypass — accepted as a disclosed
# tradeoff, matching this file's own stated philosophy (line ~618 above: over-denying a benign call is
# the acceptable failure direction, a bypass never is), not fixed.
GRAPHQL_RE='(^|[^[:alnum:]_])graphql([^[:alnum:]_-]|$)'
# Matches any `gh api ... repos/{owner}/{repo}/pulls/{n}/reviews` call
# regardless of HTTP verb (GET to list, POST to submit an approve/request-
# changes/comment review) -- same unconditional-endpoint-match approach as
# REPLIES_RE/GRAPHQL_RE above, not a verb-specific check: this file's own
# `gh api graphql` branch already established that verb-agnostic matching
# is the safer default here, since a verb check is itself regex-based and
# addable-to the same bypass class this file exists to avoid. See issue #86.
REVIEWS_RE='(^|[^[:alnum:]_])repos/[^[:space:]]+/pulls/[^[:space:]]+/reviews([^[:alnum:]_-]|$)'
# Herestrings (<<<), not `echo ... | grep -q`, for every match below (now against $COMMAND_FLAT/
# $api_span, not raw $COMMAND -- see those variables' own definitions above): under
# `set -o pipefail`, a `grep -q` match found early enough to leave its input partly unread can
# SIGPIPE the `echo` that's still writing it, and pipefail then reports that non-zero exit for the
# pipeline even though grep
# itself matched -- an `if`/`elif` condition is exempt from `set -e` aborting on that, so the guard
# would just silently treat a real match as "no match" and fall through toward `else: exit 0` (allow).
# A herestring feeds the same text without a second process or a pipe, so there's nothing to SIGPIPE.
# Residual: if the herestring redirection itself fails (unwritable/full
# $TMPDIR), grep never runs and the condition reads as "no match" -> allow.
# Not caught by an ERR trap (if-conditions are exempt) -- same class as the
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
# review` ``/`$(gh pr comment)` left a `` ` ``/`)` immediately after the
# subcommand with no trailing whitespace, which the old `([[:space:]]|$)`
# didn't recognize as a boundary.
# Flag tokens tolerated between `gh`, `pr` and the subcommand (live-verified on gh 2.45.0,
# 2026-10-08). cobra lets any flag valid on the FINAL command sit before the subcommand words, not
# only `-R`/`--repo`: `gh -R o/r pr comment`, `gh pr -R o/r comment`, `gh --repo=o/r pr review`,
# `gh pr --body x comment`, `gh --squash=true pr merge` and `gh --json=number pr view` all run, so a
# pattern requiring `pr <subcommand>` to be contiguous let each of them through with no marker check.
# GH_FLAGS is zero or more dash-prefixed tokens, each optionally followed by ONE value token that does
# not itself start with a dash (`--x=v`, `-xV`, `-x v` and a bare `--flag` all fit). It over-matches
# on purpose -- e.g. it also accepts a nonsense `gh -x foo pr merge` -- and over-matching only adds
# denies; a command without any dash-prefixed token before the subcommand matches exactly as before.
# Kept byte-identical to GH_FLAGS in git-guard-raw-pr-ops.sh and to the group written out inside
# API_SPAN_PREFIX_RE above (the guards are standalone scripts);
# tests/git-test-guard-raw-pr-ops.sh fails if the copies drift.
#
# A flag token and its value token are modeled as shell WORDS: a mix of plain characters and
# double- or single-quoted segments, so `--body "looks good"`, `--body="looks good to me"`, `-H"X: a b"`
# and adjacent segments like `"a b"'c d'` are each ONE word, as bash sees them. A plain character
# excludes quotes and a quoted segment must start with its own quote, so every word has exactly one
# parse (no ambiguity for a backtracking grep on another platform). The group is written out
# literally inside API_SPAN_PREFIX_RE above; in the unit tests' verbatim extraction of that line the
# single-quote splices stay unevaluated, which only affects single-quoted segments (the unit cases
# have none) -- the end-to-end tests run the real, bash-parsed pattern.
#
# Known residuals this does NOT close, all out of reach of a text pattern and covered only by this
# guard's policy-guardrail status: a flag value whose source text contains whitespace that bash
# removes at expansion (`-R "$(echo o/r)"`), a value with a backslash-escaped or PowerShell
# backtick-escaped space (`--body a\ b`), an escaped or doubled quote inside a quoted segment
# (`--body "say \"hi\" now"`, PowerShell `'it''s a b'`), an ANSI-C `$'a b'` value, an unbalanced
# quote, variable- or eval-built command words (`gh pr $sub`), user-defined `gh alias set` aliases and
# shell aliases/functions, and PowerShell's `--%`. The older dequoted-fallback check further down still
# misses `gh a''pi "repos/o/r/pulls/$(echo 5)/reviews"` (strict endpoint regexes, no `$(...)`
# collapse; pre-existing, tracked as a follow-up). Also missed, confirmed live (security re-audit
# b3g-1, same follow-up): a quoted flag value containing whitespace COMBINED with a quoted or split
# command word -- `gh pr --body "a b" re''view 5`, `gh -f "body=a b" a''pi repos/.../reviews` -- because
# the flat rendering has no literal subcommand/api word and the dequoted rendering strips the quotes
# but leaves the value's spaces as separate words the flag group cannot join; the same commands
# without the spaced value ARE denied. It needs two obfuscations stacked, so it is not reachable by
# accident. The fix is a second dequoted rendering that keeps word boundaries (replace whitespace
# inside each quoted segment with a placeholder before stripping the quotes). Accepted
# over-match (fail-safe): a flag placed before the subcommand whose VALUE equals a guarded word is read
# as the subcommand (`gh pr --label review list` is denied although gh runs `pr list`). Timing was
# measured on Linux only (about 0.8s at the 32KB command cap); Git Bash on Windows, where the span
# scan was already measured superlinear, is not measured for the new prefix. Re-measured on Linux for
# issue #1034, now that a timeout blocks the call ("onFailure": "block"): the whole-command greps
# against PR_REVIEW_RE, PR_COMMENT_RE and API_SPAN_PREFIX_RE, which run before the API_SPAN_MAX_LEN
# cap, stayed linear (at most 0.22s for a 256KB command of flags, quoted values or near-miss
# `gh ... pr ... revie` text): GNU grep's ERE matcher does not backtrack, and Git Bash ships GNU grep.
# The only slow path is the bash span scan (1.8s at 30KB of a quoted `gh api` value), which that cap
# already bounds; above the cap the guard denies in under 0.25s.
GH_FLAGS='([[:space:]]+-([^[:space:]"'"'"']|"[^"]*"|'"'"'[^'"'"']*'"'"')*([[:space:]]+([^-[:space:]"'"'"']|"[^"]*"|'"'"'[^'"'"']*'"'"')([^[:space:]"'"'"']|"[^"]*"|'"'"'[^'"'"']*'"'"')*)?)*'
PR_REVIEW_RE='(^|[^[:alnum:]_.-])gh(\.exe)?['"'"'"]?'"$GH_FLAGS"'[[:space:]]+pr'"$GH_FLAGS"'[[:space:]]+review([^[:alnum:]_.-]|$)'
PR_COMMENT_RE='(^|[^[:alnum:]_.-])gh(\.exe)?['"'"'"]?'"$GH_FLAGS"'[[:space:]]+pr'"$GH_FLAGS"'[[:space:]]+comment([^[:alnum:]_.-]|$)'
# Checked against both COMMAND_FLAT and COMMAND_DEQUOTED (issue #386, M1 -- see that variable's own
# comment above) so a quoted/escaped subcommand word (`gh "pr" "review"`, `gh \pr \review`) is caught
# the same way the plain form already is.
if grep -qE "$PR_REVIEW_RE" <<< "$COMMAND_FLAT" || grep -qE "$PR_REVIEW_RE" <<< "$COMMAND_DEQUOTED"; then
  GH_SUBCOMMAND="gh pr review"
elif grep -qE "$PR_COMMENT_RE" <<< "$COMMAND_FLAT" || grep -qE "$PR_COMMENT_RE" <<< "$COMMAND_DEQUOTED"; then
  GH_SUBCOMMAND="gh pr comment"
else
  # Span-bound REPLIES_RE/REVIEWS_RE/GRAPHQL_RE to each individual `gh api`
  # invocation's own argument span (from `api` up to the next `;`/`&`/`|` or
  # end of string), not run independently against the whole $COMMAND string.
  # $COMMAND can legally contain multiple chained sub-commands
  # (`&&`/`;`/`|`); the previous form (a "gh ... api" prefix match ANDed with
  # a separate REVIEWS_RE/REPLIES_RE/GRAPHQL_RE match, each run against the
  # whole $COMMAND independently) checked "is there a gh api call
  # anywhere" and "does the endpoint text appear anywhere" as two fully
  # independent conditions against the same whole-string text, so an
  # unrelated, benign `gh api` call chained with unrelated later text that
  # happened to contain one of these endpoint substrings could combine into a
  # false deny -- live-verified: `gh api user; echo
  # repos/acme/project/pulls/12/reviews` (the reviews text sits in an `echo`
  # argument, not a `gh api` call at all) was denied by the old form. Found by
  # Devin's review of PR #177. Mirrors the same span-bounding fix
  # git-guard-raw-destructive-cleanup.sh's own BRANCH_SPANS/WORKTREE_REMOVE_SPANS
  # already use (issue #116) -- each span is checked independently, in a
  # loop, never against a concatenated multi-span blob.
  # Reads $COMMAND_FLAT, not raw $COMMAND -- a backslash/backtick-continued
  # `gh api` call is one logical command but multiple lines to a
  # line-oriented `grep -oE`, which silently missed an endpoint match sitting
  # on a later line -- a real fail-open bypass found by a security-reviewer
  # pass on this exact fix, closed by the COMMAND_FLAT normalization above.
  #
  # Issue #365 (fixed here, round 4 -- rounds 1 through 3 each shipped real regressions caught by
  # a review pass; see git history/PR discussion for the full round-by-round finding list rather
  # than restating it here). The previous span terminator was a
  # character class (`[^;&|]`), which can't distinguish a real shell separator from the same byte
  # sitting inside a quoted argument value or an unquoted nested construct.
  #
  # `extract_api_span`/`find_api_spans` below do a real character-by-character scan. Each nesting
  # depth gets its OWN independent quote context (per-depth `in_squote_stack`/`in_dquote_stack`
  # arrays, indexed by `depth` -- not a single shared flag): a quote opened inside a nested
  # `$(...)` no longer leaks into, or gets confused with, the quote state of the level it returns
  # to. While inside an open double-quote at the CURRENT level, only a closing `"`, a backtick, or
  # the two-character sequence `$(` are structurally special -- a literal `(`, `)`, `;`, `&`, `|`,
  # or `'` inside `"..."` is genuinely just a literal character in real bash, so none of those
  # re-trigger nesting/termination logic while dquoted (a bare `(` inside `"..."` with no `$`
  # prefix does NOT start a subshell in real bash -- treating it as depth-opening was round 2's
  # own root cause). `$((...))`/`<(...)` outside any quote still work via the existing
  # any-bare-`(`-opens-nesting rule (each opens with a literal `(`); only the in-dquote path needs
  # the `$(`-specific check, since process substitution (`<(...)`) is not expanded inside double
  # quotes in real bash at all.
  #
  # Each balanced nested construct is collapsed into a single non-space placeholder (`X`) in a
  # separate "collapsed" output, alongside the true, uncollapsed "raw" span covering the identical
  # boundary -- REPLIES_RE/REVIEWS_RE/GRAPHQL_RE are checked against BOTH below, denying on either
  # match. The collapsed form closes the case where a nested construct's own internal spaces (e.g.
  # `$(gh pr view --json number | jq -r .number)`) would otherwise break `[^[:space:]]+`'s
  # requirement between fixed path segments; the raw form is what finds a quoted literal placed
  # before the endpoint, or an endpoint sitting entirely inside an unrelated substitution's own
  # text (e.g. `gh api $(echo repos/o/r/pulls/5/reviews) -f event=APPROVE` -- the collapsed form
  # alone would replace the whole `$(...)` with a single `X`, silently discarding the real endpoint
  # text the raw form still finds intact).
  #
  # Escaping is shell-aware, not a blanket rule -- each shell's own escape character only escapes
  # in that shell's own context, never the other's:
  # - `TOOL_NAME=Bash`: `\` escapes. Outside any open double quote, it escapes any following
  #   character; inside one, it only escapes `"`, `\`, `$`, or a backtick (real bash's own
  #   narrower double-quote escape set) -- anything else, the backslash is literal and the
  #   double-quote's own close-detection still runs on the very next character, so an escaped
  #   quote correctly keeps the string open instead of getting silently skipped past. (Round 2's
  #   own regression: applying this rule universally, to Bash and PowerShell alike, broke a real
  #   double-quote-close detection and, separately, broke PowerShell -- live-verified via
  #   `printf '%s\n'`-based bash arg-parsing tests to reproduce the exact desync the fix needed
  #   to close.)
  # - `TOOL_NAME=PowerShell`: a backtick escapes, unconditionally, in both quoted and unquoted
  #   contexts (PowerShell has no backtick command substitution at all, so a backtick there is
  #   never a substitution delimiter the way it is in Bash). Missing this was a real, live-verified
  #   bypass found by Codex during this fix's own cross-model-review: `gh api -H X:`$`;
  #   repos/.../reviews ...` as a PowerShell call was allowed through, because the unconditional
  #   Bash-style handling opened backtick-substitution state on the first backtick, consumed the
  #   escaped `;` as ordinary substitution content, then a later real separator ended the span
  #   before the endpoint.
  #
  # `export LC_ALL=C` near the top of this file keeps `grep -boE`'s byte offsets and this
  # scanner's own `${text:i:1}` character indexing in agreement (a multibyte character anywhere
  # before the `gh api` match otherwise silently shifts every downstream index) -- see that line's
  # own comment. The same change also keeps this scan close to linear cost (empirically measured:
  # ~2.7s for a 50KB quoted payload), which is what API_SPAN_MAX_LEN below is sized against.
  #
  # Verified via the persisted regression suite at `tests/git-test-guard-raw-pr-review.sh` (58 cases as
  # of round 4: unit-level function tests plus end-to-end tests against this script's own
  # PreToolUse JSON contract) before landing here, covering every prior round's cases plus each
  # round's own new ones (round 3: the per-depth quote-context bug, both a Bash- and a
  # PowerShell-shaped repro, a case cross-checked against real bash's own
  # `for a in ...; do printf ...` argument parsing rather than hand-traced assumption, and the
  # size-cap's own oversized-payload case; round 4: the PowerShell backtick-escape bypass above) --
  # not shipped on read-through confidence alone. The enumerated redirection operator set
  # (`&>`/`&>>`/`>&`/`<&`/`>|`) is still de-fanged by the COMMAND_FLAT step above, before this span
  # is ever extracted.
  extract_api_span() {
    local text="$1" start="$2" tool_name="$3"
    local i="$start" len="${#text}"
    local depth=0 c nc out=""
    local -a in_squote_stack=(0)
    local -a in_dquote_stack=(0)
    # Bash ANSI-C quoting (`$'...'`): unlike a plain `'...'` string, `\'` inside it is an escaped
    # quote and does not close the string -- the plain in_squote_stack handling below didn't make
    # that distinction (round 5 finding, CodeRabbit + Codex independently). Live-verified bypass:
    # `gh api -H $'x\'; ' repos/o/r/pulls/5/reviews -f event=APPROVE` -- real bash passes `x'; ` as
    # a single argument and never runs a second command, but the old scanner closed the quote at
    # the escaped `'`, saw the real `;` as a depth-0 separator, and stopped the span before the
    # reviews endpoint ever appeared in it, silently allowing the call through.
    #
    # `in_ansiq_stack` is tracked per depth, set only when a `'` is immediately preceded by a
    # GENUINELY UNCONSUMED `$` (Bash only -- PowerShell has no equivalent construct). This must be
    # scanner STATE, not a raw textual lookback at `${text:i-1:1}` -- round 5's own first attempt
    # used the textual form and shipped a fresh, live-verified bypass of its own (round 6 finding,
    # security-reviewer): `\$'a\' 'pre;post-marker' ...reviews...` is, in real bash, one ordinary
    # argument `\$` (literal `$`, backslash-escaped) immediately followed by one ordinary plain
    # `'a\'` string (closes normally at its own real `'`) -- NOT ansi-c at all, since the `$` was
    # already consumed by the backslash escape. A raw lookback still sees "`$` right before `'`"
    # and wrongly marks it ansi-c anyway; the scanner then treats the plain string's own real
    # closing `'` as an escaped (non-closing) quote, stays "in quote" through the following space
    # and into the NEXT real string's OPENING `'`, mistakes that for its own close, and from there
    # treats the next real string's own content as unquoted -- so a literal `;` genuinely inside
    # that later real string (harmless in actual bash) reads as a real depth-0 separator, ending
    # the span before the reviews endpoint that follows in the very same real invocation.
    # `$$'` (the `$$` PID special parameter immediately followed by a plain quote) has the same
    # failure shape: real bash consumes `$$` as one complete 2-character token, so the following
    # `'` opens an ordinary plain string, not ansi-c -- a raw lookback can't tell the two `$`s
    # apart. `bash_ansiq_pending` below is set ONLY in the dedicated `$` case's own one-step
    # lookahead (never by a later textual reread), so it reflects an actually-fresh, unconsumed `$`
    # and consumes `$$` as a unit before it can ever be mistaken for one.
    local -a in_ansiq_stack=(0)
    local bash_ansiq_pending=0
    # `${...}` parameter expansion is a depth-opening construct too (round 6 finding, security-
    # reviewer): an unquoted `;`/`&`/`|` inside `${var:-...}` is literal content, not a real
    # separator -- e.g. `${v:-a;b}` -- and real bash also lets a NESTED `"..."` open freely inside
    # `${...}` even from within an already-open outer `"..."`, e.g. `"${v:-"a;b"}"`, both live-
    # verified. The old scanner had no `{`/`}` handling at all, so a `;` in either shape ended the
    # span before an endpoint that came after it in the same real invocation. Closed by `}`, not
    # `)` -- and a `$(...)`'s own `)` must not be satisfied by a stray `}` inside it, or vice versa
    # (a bare `)` is literal content inside `${...}`, e.g. `${v:-x)y}`, and a bare `}` is literal
    # inside `$(...)`) -- so nesting type is tracked per depth alongside the existing quote stacks,
    # and each closer only pops when it matches the type that opened the current depth.
    local -a nest_type_stack=("")
    local in_backtick=0
    # Fail-closed guard for constructs this scanner does not (and, short of a real shell parser,
    # cannot cheaply) model correctly: a bare `)` inside a `case` pattern (`x) ...;; esac`), a `#`
    # comment, or a `<<`/`<<-` heredoc, each nested inside a `$(...)`/`(...)` substitution. Live-
    # verified (round 6, security-reviewer): `$(case hi in hi) echo matched;; esac)` -- the `)`
    # right after `hi` is a case-pattern terminator in real bash, not this substitution's own
    # close, but the old scanner's naive "every bare `)` decrements depth" treated it as one,
    # returning to depth 0 early and letting a later real separator end the span before an
    # endpoint that (in real bash) was still safely inside the still-open substitution. Rather
    # than implement a real `case`/heredoc/comment parser, deny outright the moment any of these
    # markers appears while genuinely unquoted at depth > 0 -- a false deny in the rare legitimate
    # case one of these words/markers is nested this way, never a bypass.
    local force_deny=""
    # A PowerShell-specific set of markers (`<# ... #>` block comments, `@'...'@`/`@"..."@`
    # here-strings, the `--%` stop-parsing token) were considered for the same fail-closed
    # treatment here (round 6, security-reviewer) -- deliberately deferred, not shipped, since this
    # environment has no live `pwsh` to verify any of them against. Tracked as a follow-up.
    while [ "$i" -lt "$len" ]; do
      c="${text:$i:1}"
      if [ "$depth" -gt 0 ] && [ "${in_squote_stack[$depth]}" -eq 0 ] && [ "${in_dquote_stack[$depth]}" -eq 0 ] && [ "$in_backtick" -eq 0 ]; then
        if [ "$c" = '#' ] \
          || { [ "$c" = '<' ] && [ "$((i + 1))" -lt "$len" ] && [ "${text:$((i + 1)):1}" = '<' ]; } \
          || [ "${text:$i:4}" = "case" ]; then
          force_deny="nested case/comment/heredoc construct, not fully modeled by this scanner"
          # Over-approximate the raw span to the REST of the command (not just up to this point)
          # -- the caller then denies only if a dangerous endpoint (REPLIES_RE/REVIEWS_RE/
          # GRAPHQL_RE) actually appears anywhere in that extended raw text, rather than
          # unconditionally denying every `gh api` call that merely contains one of these unmodeled
          # constructs. A benign call (e.g. `gh api repos/o/r/issues/1/comments -f
          # body="$(cat <<'EOF' ... EOF)"`, exactly what `handling-review-findings` posts routinely)
          # was live-verified to be wrongly denied before this change (CodeRabbit, PR #380 round 7)
          # -- still fail-closed: a dangerous endpoint anywhere after the construct is still caught.
          printf '%s\x1e%s\x1e%s' "$out" "${text:$start}" "$force_deny"
          return 0
        fi
      fi
      if [ "${in_squote_stack[$depth]}" -eq 1 ]; then
        if [ "${in_ansiq_stack[$depth]}" -eq 1 ] && [ "$c" = "\\" ] && [ "$((i + 1))" -lt "$len" ]; then
          if [ "$depth" -eq 0 ]; then out+="$c${text:$((i + 1)):1}"; fi
          i=$((i + 2))
          continue
        fi
        if [ "$c" = "'" ]; then in_squote_stack[$depth]=0; in_ansiq_stack[$depth]=0; fi
        if [ "$depth" -eq 0 ]; then out+="$c"; fi
        i=$((i + 1))
        continue
      fi
      if [ "$in_backtick" -eq 1 ]; then
        # Only reachable for Bash (only Bash sets in_backtick=1, below). Real bash lets a backslash
        # escape a nested backtick/backslash/dollar inside an old-style backquoted substitution --
        # POSIX: "within the backquoted style of command substitution, backslash shall retain its
        # literal meaning, except when followed by '$', '`', or '\'". Without this, an escaped
        # nested backtick (`` `echo \`printf x\`` ``) was misread as closing the OUTER substitution
        # at the first (escaped) backtick, absorbing the real closing backtick(s) and any separator
        # after them as ordinary scanned content instead of the genuinely separate command that
        # follows in real bash (Codex finding, round 5, live-verified).
        if [ "$c" = "\\" ] && [ "$((i + 1))" -lt "$len" ]; then
          nc="${text:$((i + 1)):1}"
          case "$nc" in
            '`'|"\\"|'$')
              if [ "$depth" -eq 0 ]; then out+="$c$nc"; fi
              i=$((i + 2))
              continue
              ;;
          esac
        fi
        if [ "$c" = '`' ]; then
          in_backtick=0
          if [ "$depth" -eq 0 ]; then out+='X'; fi
        fi
        i=$((i + 1))
        continue
      fi
      # PowerShell (cross-model-review finding F1): a backtick is ALWAYS an escape character
      # there -- PowerShell has no backtick command substitution at all, unlike Bash -- so it
      # must never open `in_backtick` state. Checked before the dquote/unquoted split below
      # since PowerShell's own escape rule is uniformly broad in both contexts (unlike Bash's
      # narrower double-quote-specific backslash rule), so one check covers both. Live-verified:
      # `gh api -H X:` + backtick + `$` + backtick + `; repos/.../reviews ...` as a PowerShell call
      # was allowed before this check existed (the unconditional Bash-style backtick handling
      # opened substitution state, consumed the escaped `;` as ordinary content, then the *next*
      # real separator ended the span before the endpoint) and is denied after.
      if [ "$tool_name" = "PowerShell" ] && [ "$c" = '`' ] && [ "$((i + 1))" -lt "$len" ]; then
        nc="${text:$((i + 1)):1}"
        if [ "$depth" -eq 0 ]; then out+="$c$nc"; fi
        i=$((i + 2))
        continue
      fi
      if [ "${in_dquote_stack[$depth]}" -eq 1 ]; then
        if [ "$tool_name" = "Bash" ] && [ "$c" = "\\" ] && [ "$((i + 1))" -lt "$len" ]; then
          nc="${text:$((i + 1)):1}"
          case "$nc" in
            '"'|"\\"|'$'|'`')
              if [ "$depth" -eq 0 ]; then out+="$c$nc"; fi
              i=$((i + 2))
              continue
              ;;
          esac
          # Falls through: a backslash before any other character is literal inside double quotes
          # in real bash -- handled one character at a time by the default case below.
        fi
        case "$c" in
          '"')
            in_dquote_stack[$depth]=0
            if [ "$depth" -eq 0 ]; then out+="$c"; fi
            ;;
          '`')
            # Only reachable for Bash here -- a PowerShell backtick was already consumed as an
            # escape pair above, unless it was the very last character in the string (no next
            # char), in which case it falls through to this default-literal branch instead.
            if [ "$tool_name" = "Bash" ]; then
              in_backtick=1
            else
              if [ "$depth" -eq 0 ]; then out+="$c"; fi
            fi
            ;;
          '$')
            nc=""
            if [ "$((i + 1))" -lt "$len" ]; then nc="${text:$((i + 1)):1}"; fi
            if [ "$nc" = "(" ] || [ "$nc" = "{" ]; then
              if [ "$depth" -eq 0 ]; then out+="X\$$nc"; fi
              depth=$((depth + 1))
              if [ "$nc" = "(" ]; then nest_type_stack[$depth]="paren"; else nest_type_stack[$depth]="brace"; fi
              in_squote_stack[$depth]=0
              in_dquote_stack[$depth]=0
              in_ansiq_stack[$depth]=0
              i=$((i + 1))
            else
              if [ "$depth" -eq 0 ]; then out+="$c"; fi
            fi
            ;;
          *)
            if [ "$depth" -eq 0 ]; then out+="$c"; fi
            ;;
        esac
        i=$((i + 1))
        continue
      fi
      if [ "$tool_name" = "Bash" ] && [ "$c" = "\\" ] && [ "$((i + 1))" -lt "$len" ]; then
        nc="${text:$((i + 1)):1}"
        if [ "$depth" -eq 0 ]; then out+="$c$nc"; fi
        i=$((i + 2))
        continue
      fi
      case "$c" in
        "'")
          in_squote_stack[$depth]=1
          if [ "$bash_ansiq_pending" -eq 1 ]; then in_ansiq_stack[$depth]=1; fi
          bash_ansiq_pending=0
          if [ "$depth" -eq 0 ]; then out+="$c"; fi
          ;;
        '"')
          in_dquote_stack[$depth]=1
          if [ "$depth" -eq 0 ]; then out+="$c"; fi
          ;;
        '`')
          # PowerShell backticks are consumed as an escape pair above before reaching this
          # dispatch, unless trailing with no next character -- see that check's own comment.
          if [ "$tool_name" = "Bash" ]; then
            in_backtick=1
          else
            if [ "$depth" -eq 0 ]; then out+="$c"; fi
          fi
          ;;
        '(')
          if [ "$depth" -eq 0 ]; then out+='X'; fi
          depth=$((depth + 1))
          nest_type_stack[$depth]="paren"
          in_squote_stack[$depth]=0
          in_dquote_stack[$depth]=0
          in_ansiq_stack[$depth]=0
          ;;
        ')')
          # Only pops a depth actually opened by `(` (bare or `$(`) -- a bare `)` inside a `${...}`
          # (e.g. `${v:-x)y}`) is literal content there, not this call's own closer (round 6).
          if [ "$depth" -gt 0 ] && [ "${nest_type_stack[$depth]}" = "paren" ]; then
            depth=$((depth - 1))
          fi
          ;;
        '{')
          # Bare `{` alone (command grouping, not `${...}`) isn't modeled -- out of scope for the
          # C2 finding this depth-opener fixes, which is specifically `${...}` parameter expansion,
          # reached via the `$` case below, not this one. A bare `{` is unaffected: same as any
          # other unmatched character, just appended at depth 0 (falls to default below).
          #
          # A PowerShell `{...}` script-block argument has the same "own `;` isn't a real
          # separator" shape and was considered for the same fix here (round 6, security-reviewer)
          # -- deliberately deferred, not fixed, since this environment has no live `pwsh` to
          # verify it against, unlike every other fix in this file's history. Tracked as a
          # follow-up rather than shipped unverified.
          if [ "$depth" -eq 0 ]; then out+="$c"; fi
          ;;
        '}')
          # Mirror of `)` above -- only pops a depth actually opened by `${`. A `}` while inside a
          # `$(...)`/`(...)` (nest type "paren") is literal content there, not this call's closer.
          if [ "$depth" -gt 0 ] && [ "${nest_type_stack[$depth]}" = "brace" ]; then
            depth=$((depth - 1))
          elif [ "$depth" -eq 0 ]; then
            out+="$c"
          fi
          ;;
        '$')
          # A genuinely fresh, unconsumed `$` (this branch is unreached for one already eaten by
          # the backslash-escape check above). Four lookaheads matter here: a following `'` marks
          # the NEXT iteration's quote-open as ansi-c (see in_ansiq_stack's own comment above); a
          # following `$` is the complete 2-character `$$` (PID) token, consumed as a unit so its
          # own second `$` can never be mistaken for a fresh one by a later `'`; a following `(` is
          # still opened by the existing bare `(` case above on its own next iteration, unaffected
          # by this case at all; a following `{` opens a `${...}` depth right here (round 6 finding
          # -- see nest_type_stack's own comment above), consuming both characters together the
          # same way `$(` is consumed by the dquote branch's mirror of this case. Any other
          # following character (a name, end of string, ...) is unaffected -- just appends the
          # literal `$` and falls through one character at a time, same as the default case.
          if [ "$tool_name" = "Bash" ] && [ "$((i + 1))" -lt "$len" ] && [ "${text:$((i + 1)):1}" = "'" ]; then
            bash_ansiq_pending=1
            if [ "$depth" -eq 0 ]; then out+="$c"; fi
            i=$((i + 1))
            continue
          elif [ "$tool_name" = "Bash" ] && [ "$((i + 1))" -lt "$len" ] && [ "${text:$((i + 1)):1}" = '$' ]; then
            if [ "$depth" -eq 0 ]; then out+='$$'; fi
            i=$((i + 2))
            continue
          elif [ "$((i + 1))" -lt "$len" ] && [ "${text:$((i + 1)):1}" = '{' ]; then
            if [ "$depth" -eq 0 ]; then out+='X${'; fi
            depth=$((depth + 1))
            nest_type_stack[$depth]="brace"
            in_squote_stack[$depth]=0
            in_dquote_stack[$depth]=0
            in_ansiq_stack[$depth]=0
            i=$((i + 2))
            continue
          fi
          if [ "$depth" -eq 0 ]; then out+="$c"; fi
          ;;
        ';'|'&'|'|')
          if [ "$depth" -eq 0 ]; then
            printf '%s\x1e%s\x1e' "$out" "${text:$start:$((i - start))}"
            return 0
          fi
          ;;
        *)
          if [ "$depth" -eq 0 ]; then out+="$c"; fi
          ;;
      esac
      i=$((i + 1))
    done
    printf '%s\x1e%s\x1e' "$out" "${text:$start}"
  }
  # Fail closed on an oversized command containing a `gh api` prefix, rather than let the scan
  # itself risk running long enough to hit the hook's own timeout -- which failed OPEN before
  # issue #1034 and now blocks the call under onFailure: "block" (see this file's `fail_closed_deny`/ERR-trap comment near the top).
  #
  # RE-MEASURED (issue #386, item 6/M2), superseding the old ~2.7s/50KB "one unspecified platform"
  # estimate this cap was previously sized against: live-measured on Git Bash on Windows -- this
  # file's own comments elsewhere already name that as a real target platform -- the actual cost is
  # super-linear, not the ~linear extrapolation previously assumed:
  #   40,000 bytes ->  5.7s
  #   80,000 bytes -> 16.5s  (already past this hook's own 15s timeout)
  #  128,000 bytes -> 33.5s
  # The OLD 131072-byte cap was therefore never actually safe on this platform -- a legitimate
  # `gh api` call with an argument in roughly the 60-130KB range would silently exceed the timeout
  # and fail OPEN (before issue #1034; now it would block), on ordinary, non-adversarial input. Lowered to 32768 bytes,
  # extrapolating from the measured curve to ~4.2s worst case on this same (slowest-measured)
  # platform -- roughly 3.5x margin under the 15s timeout, leaving room for slower machines,
  # concurrent load, and the jq/process-startup overhead this measurement didn't isolate out.
  #
  # This cap now matters far less in practice than it used to: the new `allowed=true` short-circuit
  # added above (see its own comment, right after marker consumption) means a legitimate,
  # marker-authorized call -- collaborating-on-a-pr/handling-review-findings/codex-review-recovery's
  # own large --input payloads or GraphQL queries included -- never reaches this cap at all,
  # regardless of size. This cap now only bounds the cost of scanning an UNAUTHORIZED `gh api` call
  # (no valid marker) before deciding deny-or-allow -- exactly the case where a slow-then-fail-open
  # scan is most dangerous, and where denying fast on an oversized, unauthorized input is the
  # correct, fail-safe outcome regardless of whether that specific input happened to be dangerous.
  API_SPAN_MAX_LEN=32768
  # A command well under API_SPAN_MAX_LEN bytes can still pack in thousands of short `gh api $(`-
  # shaped prefix matches, each independently triggering its own extract_api_span scan below. In
  # the worst case (an unmatched `(` that never returns depth to 0), a single such scan runs all
  # the way to the end of the string -- already the accepted per-scan cost the length cap above is
  # sized against. But find_api_spans starts one of those scans per prefix match, so the SUM across
  # many matches grows roughly quadratically in match count: e.g. ~14,000 short matches packed into
  # a 131072-byte command extrapolate to tens of thousands of scan-seconds, far past the hook's 15s
  # timeout, which failed OPEN before issue #1034 (CodeRabbit finding, PR #380, live-estimated
  # against this file's own measured ~2.7s/50KB scan rate). api_span_budget_exceeded bounds the SUM
  # of every match's own worst-case cost (its remaining string length) to the same per-invocation
  # budget the length check already uses, regardless of how many matches there are or how they're
  # distributed -- a match whose remaining length alone would exhaust what's left of the budget is
  # denied without ever starting that scan.
  api_span_budget_exceeded() {
    local text="$1" prefix_re="$2" budget="$3"
    local line off matched start remaining
    while IFS= read -r line; do
      if [ -z "$line" ]; then continue; fi
      off="${line%%:*}"
      matched="${line#*:}"
      start=$((off + ${#matched}))
      remaining=$((${#text} - start))
      if [ "$remaining" -gt "$budget" ]; then
        return 0
      fi
      budget=$((budget - remaining))
    done < <(grep -boE "$prefix_re" <<< "$text" || true)
    return 1
  }
  # (issue #386, M1 -- fourth and final design, after three prior attempts were each defeated by a
  # security-reviewer pass; see API_SPAN_PREFIX_RE's own comment above for attempts 1 and 2's full
  # history) find_api_spans/extract_api_span always scan COMMAND_FLAT -- the real, quote-intact
  # command -- never a dequoted rendering, avoiding attempt 1's span-corruption bypass (a quoted
  # separator in dequoted text reads as a real one). Detecting a QUOTED/ESCAPED invocation that
  # COMMAND_FLAT's own (deliberately unwidened -- see attempt 2) prefix regex can't see is handled
  # here instead, via presence rather than a precise count:
  # - Attempt 3 compared how many times API_SPAN_PREFIX_RE matched in COMMAND_FLAT vs.
  #   COMMAND_DEQUOTED, denying only if the dequoted count was HIGHER. A security-reviewer pass found
  #   this defeatable by "decoy cancellation": dequoting doesn't only ADD matches (by revealing a
  #   hidden invocation), it can also REMOVE one -- API_SPAN_PREFIX_RE's own leading boundary accepts
  #   a `'`/`"`/`\` byte right before `gh` as valid, so a decoy match that only exists in COMMAND_FLAT
  #   because of a stray quote/backslash in that position (e.g. inside an unrelated flag value
  #   elsewhere in the same command) disappears after dequoting, and if its loss exactly offsets a
  #   real hidden invocation's gain, the counts end up equal and the check never fires. Live-verified
  #   bypass: `gh a''pi repos/o/r/pulls/5/reviews -f event=APPROVE -f body="x\gh api"` -- flat count 1
  #   (the decoy `\gh api` inside the quoted body value), dequoted count 1 (the real `gh api` prefix,
  #   revealed; the decoy's own boundary-providing backslash is gone) -- 1 is not greater than 1, and
  #   the real invocation was allowed through.
  # Fixed by dropping the count comparison entirely: deny whenever the command contains ANY quote or
  # backslash byte at all (COMMAND_FLAT != COMMAND_DEQUOTED -- true for nearly every real `gh api`
  # call, which almost always quotes at least one flag value, so this is a coarse, deliberately
  # broad gate, not a precise detector on its own) AND COMMAND_DEQUOTED contains BOTH a `gh api`
  # prefix AND a dangerous endpoint (REPLIES_RE/REVIEWS_RE/GRAPHQL_RE) ANYWHERE -- not a
  # precisely-extracted span (checking the whole dequoted text this bluntly, rather than trying to
  # find exactly where in it the hidden invocation's own span is, is what avoids attempt 1's
  # span-corruption problem: there's no dequoted-text span extraction to corrupt, only two whole-text
  # substring checks). This can no longer be defeated by a decoy, since it never depends on relative
  # counts -- only on whether the fully-dequoted text, taken as a whole, contains both signals at
  # once. Same "over-approximate, deny only if a dangerous endpoint is actually found" shape as
  # force_deny's own already-established pattern further above in extract_api_span; same accepted
  # false-deny-over-bypass tradeoff as issue #93 (a benign quoted `gh api` call chained with unrelated
  # dangerous-looking text elsewhere in the same command can now be denied too). Live-verified against
  # every repro from all three prior attempts' review rounds, via the persisted regression suite
  # (search that file for "decoy" or "hidden invocation").
  #
  # Also strips $'/$"  (ANSI-C/locale quoting) via COMMAND_DEQUOTED's own definition above, closing a
  # separate gap the same review round found: `gh $'api' ...`/`gh pr $'review' ...` hid the
  # subcommand word from both the flat regex and a plain quote-strip, since dequoting originally left
  # the `$` in place. NOT covered by any of this, disclosed as residuals rather than chased further:
  # a subcommand word reconstructed via command/variable substitution (`gh a$()pi ...`,
  # `gh a${_unset}pi ...`, `G=gh; $G api ...`) -- the same class of gap this file's own sixth residual
  # already accepts for the endpoint position, just now also true of the subcommand-word position, no
  # regex over literal text can resolve what a substitution will evaluate to; an ANSI-C hex/octal
  # escape spelling out the letters themselves (`gh $'\x61pi' ...`) -- decoding this correctly needs
  # real ANSI-C string-literal parsing, not a blunt substring strip; and PowerShell-specific
  # subcommand-hiding constructs (a backtick-escaped letter, a `('a'+'pi')` expression) -- grouped
  # with this file's other already-deferred PowerShell-specific gaps.
  if [ "$COMMAND_FLAT" != "$COMMAND_DEQUOTED" ] \
    && grep -qE "$API_SPAN_PREFIX_RE" <<< "$COMMAND_DEQUOTED" \
    && grep -qE "$REPLIES_RE|$REVIEWS_RE|$GRAPHQL_RE" <<< "$COMMAND_DEQUOTED"; then
    GH_SUBCOMMAND="gh api (quoted/escaped invocation revealed by dequoting, denied without a precise span)"
  fi
  API_SCAN_TEXT="$COMMAND_FLAT"
  if [ -n "$GH_SUBCOMMAND" ]; then
    : # already denied via the quoted/escaped-invocation fallback check above; skip the normal scan
  elif [ "${#API_SCAN_TEXT}" -gt "$API_SPAN_MAX_LEN" ] && grep -qE "$API_SPAN_PREFIX_RE" <<< "$API_SCAN_TEXT"; then
    GH_SUBCOMMAND="gh api (oversized command, denied without scanning)"
  elif api_span_budget_exceeded "$API_SCAN_TEXT" "$API_SPAN_PREFIX_RE" "$API_SPAN_MAX_LEN"; then
    GH_SUBCOMMAND="gh api (too many scan spans, denied without full scan)"
  else
    # One extracted span per `gh api` prefix match in $1, via `grep -boE`'s byte-offset output --
    # handles multiple independent `gh api` invocations in one command the same way the old
    # API_SPANS loop did (issue #116/#177-style span-bounding), including a nested `gh api` call
    # inside another invocation's own `$(...)`, which gets its own independent span and match
    # check. Each line is "collapsed<RS>raw" (RS = ASCII 0x1E record separator) -- the caller
    # splits on it and checks both halves, per this section's own header comment above.
    find_api_spans() {
      local text="$1" prefix_re="$2" tool_name="$3"
      local line off matched start
      while IFS= read -r line; do
        if [ -z "$line" ]; then continue; fi
        off="${line%%:*}"
        matched="${line#*:}"
        start=$((off + ${#matched}))
        extract_api_span "$text" "$start" "$tool_name"
        printf '\n'
      done < <(grep -boE "$prefix_re" <<< "$text" || true)
    }
    # The prefix now includes a flag group, and GNU grep -o returns the LONGEST match, so a flag's
    # optional value token can swallow a later `api` word (`gh -XPOST api -i repos/o/r/pulls/5/reviews
    # -f event=APPROVE -p api` matches all the way to the trailing `api`): find_api_spans then starts
    # the span at the end of the string, and the real endpoint sits INSIDE the matched prefix text,
    # where no span scan looks (security review of this change, b3r-1; reproduced before this check
    # existed). So check each matched prefix itself -- the region the span skips -- against the same
    # endpoint regexes, raw and quote/backslash-removed. This only adds denies, and a plain
    # `gh api ...` prefix match contains no endpoint, so it stays silent there. It is a separate loop,
    # not extra output from find_api_spans, because the unit tests parse that function's output as-is.
    # The strict endpoint regexes need a space-free path segment between `pulls/` and `/reviews`, and
    # the prefix text is NOT collapsed the way extract_api_span collapses a `$(...)`, so an endpoint
    # written with a substitution containing a space (`pulls/$(echo 5)/reviews`) would slip past them
    # here (security re-audit b3f-1). Region-wide loose forms are used on the prefix text only -- it is
    # the part of the command that should hold nothing but `gh` and flags, so a false deny is rare and
    # in the accepted direction (e.g. `gh --hostname graphql.example api user` is denied because a flag
    # value before `api` contains the word graphql).
    API_PREFIX_LOOSE_RE='pulls/.*(reviews|comments/.*replies)|graphql'
    while IFS= read -r api_prefix_line; do
      api_prefix_matched="${api_prefix_line#*:}"
      api_prefix_dequoted="${api_prefix_matched//\'/}"
      api_prefix_dequoted="${api_prefix_dequoted//\"/}"
      api_prefix_dequoted="${api_prefix_dequoted//\\/}"
      if grep -qE "$REPLIES_RE|$REVIEWS_RE|$GRAPHQL_RE|$API_PREFIX_LOOSE_RE" <<< "$api_prefix_matched
$api_prefix_dequoted"; then
        GH_SUBCOMMAND="gh api (dangerous endpoint inside the flags before api)"
        break
      fi
    done < <(grep -boE "$API_SPAN_PREFIX_RE" <<< "$API_SCAN_TEXT" || true)
    while IFS= read -r api_span_combined; do
      if [ -z "$api_span_combined" ]; then continue; fi
      api_span_collapsed="${api_span_combined%%$'\x1e'*}"
      api_span_rest="${api_span_combined#*$'\x1e'}"
      api_span_raw="${api_span_rest%%$'\x1e'*}"
      api_span_force_deny="${api_span_rest#*$'\x1e'}"
      # A quote-removed/backslash-removed rendering of the raw span, alongside collapsed/raw below --
      # the endpoint regexes match the span's own literal text, but bash removes quote marks and
      # escaping backslashes before `gh` ever sees the argument, so `graph''ql` and `gr\aphql` both
      # reconstruct to the literal string `graphql` in real bash while neither collapsed nor raw
      # contains that contiguous substring for GRAPHQL_RE to match. Live-verified: both forms reached
      # `gh` with `graphql` as a clean, single argument, but this guard allowed both before this check
      # (security-reviewer finding, PR #380 round 8). Blunt on purpose: removing every `'`/`"`/`\`
      # byte, not a precise bash-quote-removal emulation, is a strict widening of what gets checked
      # (a spurious match here only over-denies, never under-denies) -- the same "false deny in a rare
      # legitimate case, never a bypass" tradeoff this file's force_deny logic already accepts.
      api_span_dequoted="${api_span_raw//\'/}"
      api_span_dequoted="${api_span_dequoted//\"/}"
      api_span_dequoted="${api_span_dequoted//\\/}"
      if [ -n "$api_span_force_deny" ]; then
        # Only deny if the (now end-of-string) raw span actually reaches a dangerous endpoint --
        # an unmodeled construct with no dangerous endpoint after it is not itself a reason to
        # deny (CodeRabbit, PR #380 round 7; see extract_api_span's own force_deny comment above).
        if grep -qE "$REPLIES_RE|$REVIEWS_RE|$GRAPHQL_RE" <<< "$api_span_raw
$api_span_dequoted"; then
          GH_SUBCOMMAND="gh api ($api_span_force_deny)"
          break 2
        fi
        continue
      fi
      for api_span in "$api_span_collapsed" "$api_span_raw" "$api_span_dequoted"; do
        if grep -qE "$REPLIES_RE" <<< "$api_span"; then
          GH_SUBCOMMAND="gh api .../comments/{id}/replies"
          break 2
        elif grep -qE "$REVIEWS_RE" <<< "$api_span"; then
          GH_SUBCOMMAND="gh api .../pulls/{n}/reviews"
          break 2
        elif grep -qE "$GRAPHQL_RE" <<< "$api_span"; then
          # Unconditional deny-by-default -- no read-only carve-out. See this file's header comment
          # for why: a substring-matching carve-out here was tried and independently defeated by 3
          # different reviewers using 4 different techniques, so every `gh api graphql` call is
          # guarded now, including a genuine read-only `reviewThreads` lookup.
          GH_SUBCOMMAND="gh api graphql"
          break 2
        fi
      done
    done < <(find_api_spans "$API_SCAN_TEXT" "$API_SPAN_PREFIX_RE" "$TOOL_NAME")
  fi
  if [ -z "$GH_SUBCOMMAND" ]; then
    exit 0
  fi
fi

if [ "$allowed" = true ]; then
  exit 0
fi

REASON="Raw \`$GH_SUBCOMMAND\` is blocked by git-kit's reviewer-action guard. Use whichever of \`collaborating-on-a-pr\`, \`explain-pr-changes\`, \`codex-review-recovery\`, \`handling-review-findings\`, \`merge-pr\` (its step 2 unresolved-review-thread check and step 4(b) bypass-attestation comment), or \`create-pr\`/\`commit\` (their bypass-attestation comment only) matches what you're doing instead -- each writes the marker this guard requires immediately before running the same command. If this fired from inside one of those skills, its marker-write step is missing or ran too late -- the marker must be written immediately before this command. If this was a textual mention of the command (a grep/rg search pattern, a heredoc, a doc string) rather than an actual invocation, this guard cannot distinguish the two -- reword the literal or use \`Read\`/\`Grep\` instead of a shell search."

jq -n --arg reason "$REASON" \
  '{hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: $reason}}'
exit 0
