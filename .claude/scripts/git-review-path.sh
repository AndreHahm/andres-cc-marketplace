#!/usr/bin/env bash
# Drop PATH entries inside the repository under review (issue #697).
#
# Sourced first, before any program runs, by cross-model-review's shell helpers. The skill's own
# chain carries the same lines, because it may run nothing from the working tree before the user
# approves it. Only shell built-ins, /usr/bin/readlink and, on Git Bash, /usr/bin/cygpath are used. An entry is dropped when its directory, or one above
# it, is the checkout, another worktree of the same repository (its `.git` names the same common git
# directory, or that directory records it under `worktrees/*/gitdir`, dot-prefixed names included,
# with globbing forced on for that loop and the caller's glob options restored, so a recorded
# worktree whose `.git` is gone still counts; as git reads a record, trailing white space (a CR
# too) is trimmed and the worktree is the record minus its `/.git`, and a record that is empty,
# unreadable, over 8192 characters, holds a control character or names no `.git` keeps no entry,
# and so does an entry folder that cannot be searched or a `worktrees/` that cannot be read or
# lists nothing (git removes an empty one; a caller's GLOBIGNORE is lifted for the loop), and so
# does a record that is a link not leading to a regular file (a missing record, or a plain folder
# or FIFO, is skipped, as git skips it). On Windows Git Bash a recorded `C:/` worktree is converted
# with /usr/bin/cygpath -u and resolved with `cd -P` before it is compared, and one whose worktree
# folder exists without its `.git` keeps no entry, as does one the conversion fails on. A drive-letter
# value counts as absolute only where /usr/bin/cygpath exists, where a drive-relative record (`C:wt/.git`,
# `C:wt\.git`) or one with a root but no drive (`/x/wt/.git`, `\x\wt\.git`; `//server/...` is kept,
# a `//?/` or `//./` device path is not)
# keeps no entry (#955), as Git for Windows writes neither; elsewhere it is joined to its folder as git
# does. The filter holds no double backslash: through `bash -c` it arrived as one (#945). A `commondir` that exists but is not a regular file keeps no entry, as git dies on
# it; a file swapped for a FIFO after its check is not guarded here (Python guards it; #952); the main
# checkout is one) or that git directory, compared by identity for the entry as
# spelled and as resolved, and when it is empty, relative or cannot be entered, or holds a control
# character as spelled or as resolved. It is dropped too
# when one of the programs named below, also with `.exe`, `.com`, `.cmd` or `.bat`, is a link there
# that leads inside or passes through (each step is checked), or one that takes more than 32 file links where the system
# resolves that many (Linux; macOS stops at 32 itself; on Git Bash, where Cygwin's `[ -e ]` stops at 10
# links but Windows follows up to 63 and runs the program, every program link is followed, #945), that
# /usr/bin/readlink cannot read or that leads to
# a name holding a control character. Every captured path keeps its trailing newlines (the `echo x`
# sentinel) and `.git`/`commondir` are read up to a NUL, with only one final line feed removed, and
# rejected over 8192 characters (no metadata read is unbounded; `HEAD` is cut at 255). A
# carriage return is kept on purpose, so the control-character check below treats it as inside:
# stricter than git, so a CRLF `.git` or `commondir` in the checkout stops the chain. A checkout at
# `/`, another worktree of this repository at `/`, or a git directory at `/` keeps no entry (the
# walk tests `/` as its own last step, since stripping a name from `/usr` leaves ""). A folder that
# can be `/` loses its trailing slash before a join, so no join adds a `//` (UNC under Git Bash); a
# `//` spelled in PATH, a gitdir or a link is still looked up. An entry spelled under the checkout,
# its common git directory (resolved once with `cd -P`) or, when that directory is named `.git`, the
# folder holding it (the main checkout) is dropped by its text before any lookup, so no link in it is
# followed; an entry reaching them by another spelling, an entry under another linked worktree or
# under a main checkout whose common git directory has another name (a separate git dir, a
# submodule), both of them when that `cd -P` fails, and a program link's target are still resolved
# (a git directory spelled with a control character is never resolved). A checkout
# or git directory path holding a control character keeps no entry, and a folder whose git
# directory path holds one counts as inside. An unreadable or empty `.git` file or `commondir`
# is treated the same way, and so is a checkout path that cannot be read at all (`pwd -P` failed),
# and a `.git` git would not accept (for example a folder missing `objects/` or `refs/` or with a
# `HEAD` git would not accept, a file without the `gitdir: ` prefix, a file naming a folder with
# such a `HEAD` or whose common directory lacks `objects/` or `refs/`, or a dangling link; this is close
# to git's own check, not identical), which also drops every PATH folder below it. `HEAD` is
# accepted as git's `validate_headref` does: a link whose target starts with `refs/`, or a file
# whose first 255 bytes are `ref:` and optional spaces, tabs, LFs or CRs (git's own white space)
# before `refs/`, or start with 40 hex digits; the shell counts characters, the same for ASCII.
# A rejected `.git` never reaches the `commondir` step.
# The worktree records are read and resolved once per run, not once per folder checked (#965: on
# Git Bash each `cygpath`/`cd -P` costs a process start), so a record added or changed while the
# filter runs is seen by the next run only. An entry listed twice is decided once (found by string
# equality, never as a pattern), and an entry whose resolved path is spelled as in PATH is walked once.
# On Git Bash, Windows reads `..` in a link target by its text while Cygwin goes through any folder
# link before it, so the two can reach different folders (#945). There `_rv_win` also resolves each
# entry and each program link above as Windows does: every link, file or folder, is read and its
# target joined and `..` collapsed by text, at most 32 links, each step checked as above. An entry
# whose Windows folder is not the one `cd -P` reached keeps no entry, nor does a target holding a
# backslash or a `..` above a drive or mount (`/c/..`, `/tmp/..`), where the two path spaces differ,
# nor a UNC (`//server/share`) entry or target or a drive-letter target, which it does not model.
# A link to any other program, a hard link, an entry whose own folder link passes through (outside
# Git Bash), and a PATHEXT suffix beyond the four above (`.ps1`, `.vbs`, ...) are not caught.
# shellcheck disable=SC1003,SC1007,SC2034  # a quoted single backslash is meant; an empty CDPATH is meant; PATH_FILTERED is for the skill's chain
# >>> path filter
_rv_common() { C=; if [ -d "${G%/}/.git" ]; then C=${G%/}/.git; K=$C; _rv_head && [ -d "$C/objects" ] && [ -d "$C/refs" ] || C=$'\x01'; elif [ -f "${G%/}/.git" ]; then Q=${G%/}/.git; N=8193; _rv_read; C=$U; [ "${#C}" -le 8192 ] || C=; case $C in "gitdir: "*) C=${C#gitdir: };; *) C=;; esac; C=${C%$'\n'}; [ -n "$C" ] || C=$'\x01'; case $C in *[[:cntrl:]]*) ;; *) F=$C; _rv_abs || C=${G%/}/$C; K=${C%/}; _rv_head || C=$'\x01';; esac; elif [ -e "${G%/}/.git" ] || [ -L "${G%/}/.git" ]; then C=$'\x01'; fi; case $C in ""|*[[:cntrl:]]*) ;; *) Q=${C%/}/commondir; if [ -e "$Q" ] || [ -L "$Q" ]; then N=8193; U=$'\x01'; [ ! -f "$Q" ] || _rv_read; D=$U; [ "${#D}" -le 8192 ] || D=; D=${D%$'\n'}; [ -n "$D" ] || D=$'\x01'; F=$D; if _rv_abs; then C=$D; else C=${C%/}/$D; fi; fi; case $C in *[[:cntrl:]]*) ;; *) [ -d "${C%/}/objects" ] && [ -d "${C%/}/refs" ] || C=$'\x01';; esac;; esac; }; _rv_head() { E=; if [ -L "$K/HEAD" ]; then E=$(/usr/bin/readlink -- "$K/HEAD" 2>/dev/null && echo x) && E=${E%?x} || E=; case $E in refs/*) return 0;; esac; return 1; fi; [ -f "$K/HEAD" ] || return 1; Q=$K/HEAD; N=255; _rv_read; E=$U; case $E in ref:*) E=${E#ref:}; E=${E#"${E%%[!$' \t\n\r']*}"}; case $E in refs/*) return 0;; esac; return 1;; esac; E=${E:0:40}; case ${#E}:$E in 40:*[!0123456789abcdefABCDEF]*) return 1;; 40:*) return 0;; esac; return 1; }; _rv_wt() { case $OWN in ""|*[[:cntrl:]]*) return 0;; esac; if [ "${WK-}" != "x$OWN" ]; then WK=x$OWN; WF=; WY=(); V=; if [ -n "${ZSH_VERSION-}" ]; then setopt localoptions nullglob glob; else case $- in *f*) V=f; set +f;; esac; if shopt -q nullglob; then V=${V}n; else shopt -s nullglob; fi; if shopt -q failglob; then V=${V}F; shopt -u failglob; fi; S=${GLOBIGNORE-}; case ${GLOBIGNORE+x} in x) V=${V}G; unset GLOBIGNORE;; esac; fi; Z=; if [ -d "${OWN%/}/worktrees" ] && { [ ! -r "${OWN%/}/worktrees" ] || [ ! -x "${OWN%/}/worktrees" ]; }; then WF=1; fi; for X in "${OWN%/}"/worktrees/* "${OWN%/}"/worktrees/.[!.]* "${OWN%/}"/worktrees/..?*; do Z=1; if [ -z "$WF" ] && [ -d "$X" ] && [ ! -x "$X" ]; then WF=1; fi; if [ -z "$WF" ] && [ -L "$X/gitdir" ] && [ ! -f "$X/gitdir" ]; then WF=1; fi; if [ -z "$WF" ] && [ -f "$X/gitdir" ]; then X=$X/gitdir; Q=$X; N=8193; _rv_read; Y=$U; [ "${#Y}" -le 8192 ] || Y=; Y=${Y%"${Y##*[!$' \t\n\r']}"}; case $Y in ""|*[[:cntrl:]]*) WF=1;; *) case $Y in [A-Za-z]:/*|[A-Za-z]:'\'*|//[!?.]*) ;; [A-Za-z]:*|/*|'\'*) [ ! -x /usr/bin/cygpath ] || WF=1;; esac; F=$Y; _rv_abs || Y=${X%/gitdir}/$Y; case $Y in [A-Za-z]:*) while :; do case $Y in ?:/|?:'\') break;; */|*'\') Y=${Y%?};; */.|*'\'.) Y=${Y%??};; *) break;; esac; done; case $Y in */.git|*'\'.git) Y=${Y%?????}; case $Y in ?:) Y=$Y/;; esac; if [ -x /usr/bin/cygpath ]; then M=$(/usr/bin/cygpath -u "$Y" 2>/dev/null && echo x) && Y=${M%?x} || WF=1; if [ -z "$WF" ] && M=$(CDPATH= builtin cd -P -- "$Y" >/dev/null 2>&1 && builtin pwd -P && echo x); then Y=${M%?x}; fi; if [ -z "$WF" ] && [ -d "$Y" ] && [ ! -e "$Y/.git" ] && [ ! -L "$Y/.git" ]; then WF=1; fi; else WF=1; fi;; *) WF=1;; esac;; *) while :; do case $Y in */) Y=${Y%/};; */.) Y=${Y%/.};; *) break;; esac; done; case $Y in */.git) Y=${Y%/.git};; *) WF=1;; esac;; esac; if [ -z "$WF" ]; then WY+=("$Y"); fi;; esac; fi; done; if [ -z "$Z" ] && [ -d "${OWN%/}/worktrees" ]; then WF=1; fi; if [ -z "${ZSH_VERSION-}" ]; then case $V in *f*) set -f;; esac; case $V in *n*) ;; *) shopt -u nullglob;; esac; case $V in *F*) shopt -s failglob;; esac; case $V in *G*) GLOBIGNORE=$S;; esac; fi; fi; if [ -n "$WF" ]; then IN=1; else for Y in ${WY[@]+"${WY[@]}"}; do if [ "${Y:-/}" -ef "${W:-/}" ]; then IN=1; break; fi; done; fi; }; _rv_abs() { case $F in /*) return 0;; [A-Za-z]:/*|[A-Za-z]:'\'*) [ -x /usr/bin/cygpath ] && return 0;; esac; return 1; }; _rv_read() { U=; if [ -n "${ZSH_VERSION-}" ]; then { IFS= read -r -k "$N" -u 0 U < "$Q"; } 2>/dev/null || true; U=${U%%$'\0'*}; else { IFS= read -r -d '' -n "$N" U < "$Q"; } 2>/dev/null || true; fi; }; _rv_lex() { LX=; while [ -n "$LS" ]; do LE=${LS%%/*}; case $LS in */*) LS=${LS#*/};; *) LS=;; esac; case $LE in ""|.) ;; ..) case $LX in /*/*) LX=${LX%/*};; *) LX=; LF=1;; esac;; *) LX=$LX/$LE;; esac; done; }; _rv_win() { WR=; LF=; WH=0; case $WS in //*) return 0;; esac; LS=$WS; _rv_lex; WS=$LX; while [ -z "$LF" ] && [ -z "$IN" ]; do WP=; WT=$WS/; WN=; while [ -n "$WT" ]; do WE=${WT%%/*}; WT=${WT#*/}; [ -n "$WE" ] || continue; WP=$WP/$WE; if [ -L "$WP" ]; then WN=1; break; fi; done; if [ -z "$WN" ]; then WR=${WS:-/}; return 0; fi; WH=$((WH+1)); [ "$WH" -le 32 ] || return 0; WE=$(/usr/bin/readlink -- "$WP" 2>/dev/null && echo x) && WE=${WE%?x} || return 0; case $WE in ""|*[[:cntrl:]]*|*'\'*|//*|[A-Za-z]:*) return 0;; /*) LS=$WE/$WT;; *) LS=${WP%/*}/$WE/$WT;; esac; _rv_lex; WS=$LX; W=$WS; _rv_inside; done; }
_rv_inside() { while [ -n "$W" ] && [ -z "$IN" ]; do G=$W; _rv_common; case $C in *[[:cntrl:]]*) IN=1;; esac; if [ -z "$IN" ] && { [ "$W" -ef "$ROOT" ] || { [ -n "$OWN" ] && { [ "$W" -ef "$OWN" ] || [ "${C:-/dev/null}" -ef "$OWN" ]; }; }; }; then IN=1; fi; [ -n "$IN" ] || _rv_wt; W=${W%/*}; done; [ -n "$IN" ] || { G=; _rv_common; case $C in *[[:cntrl:]]*) IN=1;; esac; if [ -z "$IN" ] && [ -n "$OWN" ] && { [ / -ef "$OWN" ] || [ "${C:-/dev/null}" -ef "$OWN" ]; }; then IN=1; fi; [ -n "$IN" ] || _rv_wt; }; }; CWD=$(builtin pwd -P && echo x) && CWD=${CWD%?x} || CWD=; ROOT=$CWD; while [ -n "$ROOT" ] && [ ! -e "${ROOT%/}/.git" ] && [ ! -L "${ROOT%/}/.git" ]; do ROOT=${ROOT%/*}; done; [ -n "$ROOT" ] || if [ -e /.git ] || [ -L /.git ]; then ROOT=/; else ROOT=$CWD; fi; G=$ROOT; _rv_common; OWN=$C; case $OWN in *[[:cntrl:]]*) ;; /*|[A-Za-z]:/*|[A-Za-z]:'\'*) T=$(CDPATH= builtin cd -P -- "$OWN" >/dev/null 2>&1 && builtin pwd -P && echo x) && OWN=${T%?x};; esac; MAIN=; case $OWN in ?*/.git) MAIN=${OWN%/.git};; esac; PATH_FILTERED=; KEPT=; REST=$PATH:; case $ROOT$OWN in *[[:cntrl:]]*) REST=;; esac; [ -n "$ROOT" ] || REST=; case $ROOT in /) [ -e /.git ] || [ -L /.git ] && REST=;; esac
WK=; WF=; WY=(); DK=(); DD=(); while [ -n "$REST" ]; do D=${REST%%:*}; REST=${REST#*:}; P=$D; R=; IN=; I=; for J in ${DK[@]+"${DK[@]}"}; do if [ "$J" = "$P" ]; then I=k; break; fi; done; for J in ${DD[@]+"${DD[@]}"}; do if [ "$J" = "$P" ]; then I=d; break; fi; done; case $I in k) KEPT=$KEPT:$P; continue;; d) PATH_FILTERED=1; continue;; esac; case $P in "$ROOT"|"${ROOT%/}"/*) [ "$ROOT" = / ] || IN=1;; esac; case $P in "$OWN"|"${OWN%/}"/*) [ -z "$OWN" ] || IN=1;; esac; case $P in "$MAIN"|"$MAIN"/*) [ -z "$MAIN" ] || IN=1;; esac; case $D in /*) [ -n "$IN" ] || { R=$(CDPATH= builtin cd -P -- "$D" >/dev/null 2>&1 && builtin pwd -P && echo x) && R=${R%?x} || R=; };; esac; case $P$R in *[[:cntrl:]]*) IN=1;; esac; case $P in /*) W=$P; _rv_inside;; esac; case $R in "$P") ;; /*) W=$R; _rv_inside;; esac; if [ -z "$IN" ] && [ -n "$R" ] && [ -x /usr/bin/cygpath ]; then WS=$P; _rv_win; if [ -z "$WR" ] || ! [ "$WR" -ef "$R" ]; then IN=1; fi; fi; for A in git bash sh env python3 node codex grep find mktemp basename dirname realpath cat cp mv rm date touch cygpath gh; do for B in "$A" "$A.exe" "$A.com" "$A.cmd" "$A.bat"; do if [ -n "$R" ] && [ -z "$IN" ] && [ -L "${R%/}/$B" ] && { [ -e "${R%/}/$B" ] || [ -x /usr/bin/cygpath ]; }; then L=${R%/}/$B; H=0; while [ -z "$IN" ] && [ -L "$L" ]; do H=$((H+1)); [ "$H" -le 32 ] || IN=1; T=$(/usr/bin/readlink -- "$L" 2>/dev/null && echo x) && T=${T%?x} || T=; case $T in ""|*[[:cntrl:]]*) IN=1;; /*) L=$T;; *) L=${L%/*}/$T;; esac; W=$L; _rv_inside; T=$(CDPATH= builtin cd -P -- "${L%/*}/" >/dev/null 2>&1 && builtin pwd -P && echo x) && T=${T%?x} || IN=1; case $T in *[[:cntrl:]]*) IN=1;; esac; L=${T%/}/${L##*/}; W=$L; _rv_inside; done; if [ -z "$IN" ] && [ -x /usr/bin/cygpath ]; then WS=${R%/}/$B; _rv_win; [ -n "$WR" ] || IN=1; [ -n "$IN" ] || { W=$WR; _rv_inside; }; fi; fi; done; done; if [ -n "$IN" ]; then PATH_FILTERED=1; DD+=("$P"); else case $R in /*) KEPT=$KEPT:$P; DK+=("$P");; esac; fi; done; PATH=${KEPT#:}
# <<< path filter
[ -n "$PATH" ] || { echo "git-review-path.sh: no PATH entry outside the repository (a broken .git above them, or a worktree record under the git directory's worktrees/ that cannot be read or is empty, over 8192 characters, names no .git, holds a control character or is a link not leading to a regular file, or a worktrees/ folder that lists nothing or cannot be read, drops them too; git worktree prune removes a stale record)" >&2; exit 2; }
