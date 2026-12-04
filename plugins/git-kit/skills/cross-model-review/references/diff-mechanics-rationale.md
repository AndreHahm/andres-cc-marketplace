# Why the diff-construction mechanics work the way they do

Extracted from SKILL.md's Inputs section per plugin-rulebook's R13 (SKILL.md grew past the 500-line
Critical threshold). SKILL.md keeps the actual commands and the one-line pointers to each rationale
below; this file holds the fuller explanations.

## Why the diff uses the merge-base as a single ref, never `$BASE...HEAD`

`git diff A...B` only shows *committed* differences between the merge-base and `B`; it never includes
staged or unstaged working-tree changes. Since this skill's own stated purpose is reviewing "the current
diff" / "the local working diff" (see SKILL.md's intro and "When to Use"), a two-dot diff would silently
skip any uncommitted work-in-progress — including the common case of reviewing before the first commit
is even made. A single-ref `git diff <merge-base>` includes the working tree (index and unstaged changes
both) on top of the merge-base.

The command is built as an **argv array**, not a string, so a `$SCOPE` containing spaces or glob
characters survives intact.

## Why untracked files must be intent-added before diffing

A brand-new file that was never `git add`ed shows up in `git status` as `??` but produces *no* output
from `git diff` in any ref form, single or two-dot — Git only diffs tracked content. Verified
empirically: an isolated untracked file yields nothing from `git diff "$MERGE_BASE" -- <file>` until
`git add -N` (intent-to-add) records it in the index with an empty placeholder blob, after which the
same diff command shows its full content as an addition. Without this, an all-untracked change set
(the common case right after `git init` or creating a wholly new file) reports "nothing to review"
despite genuinely having something to review.

## Why a deletion-only `$SCOPE` passes while any other intent-add failure stops the review

A deletion-only `$SCOPE` pathspec matches nothing on disk, so `git add -N` fails outright against it,
although `git diff "$MERGE_BASE" -- "$SCOPE"` shows the deletion correctly on its own. The helper
therefore lists the untracked files first and exits 0 when there are none to add.

Every other failure exits 2, git's own included (issue #697: an index lock made `git add` exit 128, which
the chain then took for the deletion case). The chain treats any non-zero exit, a missing helper's 127
too, as a refusal: no untracked file can be trusted to have reached the diff.
That sets `$INTENT_ADD_REFUSED=1` (issue #637: a refusal here used to vanish behind a bare `|| true`).
The chain still continues so its closing `echo` runs, then Preflight step 1 stops the review: the diff
can't be trusted. A refused run directory is refused by the index helper too, so the throwaway index
stays empty and every tracked file reads as deleted. A refusal by this helper alone leaves untracked
files out, and an untracked-only change then gives an empty diff that looks like nothing to review.

## Why `$UNTRACKED_FILES` matters beyond the Preflight chain

Codex never runs `git diff` itself at all — Phase 1 and Phase 2 both embed diff content directly into
Codex's instruction file instead (a Codex-run diff of a large change failed every time on a real
Windows machine while the embedded diff succeeded, issue #78). The diff
they embed is the batch's `.codex.diff` files, not Claude's `.diff` files — scoped to eligible paths
only (Preflight step 2).
Once an untracked file is intent-added, `git diff` shows its **full real content** as an addition, not
an empty placeholder (verified empirically: intent-adding a two-line untracked file and diffing it
shows both lines, not a contentless add) — so an untracked file inside `$SCOPE` normally already
appears in full in whatever diff includes it.

Phase 1 and Phase 2 still name the batch's untracked files in an `<untracked_files>` block, because Codex's
own subprocess never sees intent-added files in the index. Since issue #697 the block holds only eligible
paths: a file dropped from `$TARGET_PATHS` (odd characters, a symlink, a sensitive name) is never listed
as untracked either, and stays in Claude's own review only.

## Why the chain drops PATH entries inside the checkout

The chain and the helpers run `git`, `bash`, `python3` and others by name. An absolute PATH entry inside the
repository under review (an activated virtualenv, direnv) would let the repository supply one of them, before
the `PLANNER_TOUCHED` question. Refusing such a PATH would stop every session with an active `.venv`, so the
entries are dropped instead, before any program found through PATH runs. The lines are the same as `git-review-path.sh`, which the
shell helpers source first; a test compares the two. The chain still stops on an empty or relative entry.
An entry counts as inside when it is spelled inside (also with a `..` that leads out again) or resolves
inside, so an entry spelled inside that is a link leading out is dropped too. An entry spelled under the checkout's
path (as `pwd -P` gives it), its common git directory (resolved once with `cd -P`, since a linked worktree's
`commondir` is relative, `../..`) or, when that directory is named `.git`, the folder holding it (the main checkout,
taken by name even when it is not a checkout, which only drops more) is dropped by its text before any lookup, so a
link committed inside the checkout or the main checkout is not followed for that entry (on Git Bash a link to `//host/share` would otherwise reach that host). Still resolved first: an entry
that reaches one of them through another spelling, an entry under another linked worktree or under a main checkout
whose common git directory has another name (a separate git dir, a submodule), an entry under the git directory or the
main checkout when that `cd -P` fails (the spelling with `../..` is then kept), and the target of a program link
outside that is spelled inside the checkout. A git directory spelled with a control character is not resolved, so the
chain still stops on it. A chain of folder links that only passes
through the checkout, from an entry outside to a target outside, is not followed. Another worktree of the
repository, the main checkout included, counts as inside: either the folder's own `.git` names the same common git
directory, or the common git directory records the folder as a linked worktree (`worktrees/*/gitdir`, dot-prefixed
record names included, absolute or relative to its own record folder; as git reads it, trailing space, tab, LF and CR
are trimmed (`strbuf_rtrim`, so a CRLF record works) and the worktree is the record minus its `/.git`, or `\.git` for
a drive-letter record, after a trailing `/` or `/.` is dropped; a record not naming a `.git` keeps no entry), so a
worktree whose `.git` is gone, or altered to name another directory, is still recognized while git keeps its record.
The glob runs with globbing on and unmatched patterns dropped whatever the caller's `set -f`, `failglob` or zsh
`noglob` say, which are restored after. The Python helpers' `checkout_root` reads the same records the same way,
and like the shell it fails closed on a record that is empty or only white space, unreadable, over the size limit,
holding a control character (C0, DEL and C1, as `[[:cntrl:]]` matches in a UTF-8 locale) or not naming a `.git`, on
a drive-relative record such as `D:wt\.git`, on a record it cannot inspect (its entry folder cannot be searched), on
a `worktrees/` it cannot list (the shell also on one it cannot search), on a `worktrees/` that lists nothing (git
removes an empty one when it prunes; this also covers Git Bash, whose permission bits may not reflect a denying ACL),
and also on a record it cannot decode. The shell lifts a caller's `GLOBIGNORE` for its loop, as it does `set -f`. Python
opens `HEAD`, `.git`, `commondir` and each record without blocking and checks the open file is regular, so one swapped
for a FIFO after its type check is refused, not waited on (PR #943 round 8). The shell has no portable non-blocking
open (`<>` creates a missing file and fails on a read-only one), so there a file swapped for a FIFO between the check
and the read still makes the read block; that needs write access to the git directory and is not guarded (issue #952). On those fallbacks Python adds `EVERY_PATH`, a
root no file can be, to the roots it found, and `inside` reads it as every path on every drive, which matches the
shell keeping no entry. A real checkout or worktree at a drive root is compared by identity like any other root, so
on Windows only paths on its own drive count, as in the shell (round 9; before, any drive root counted as every drive). On POSIX (no `/usr/bin/cygpath`), a drive-letter-looking record is
relative to its record folder, as git and Python read it (round 11): `C:/x/wt/.git` names a worktree there, and
`C:\x\wt\.git` names no `.git` and keeps no entry, as Python refuses it. A
`worktrees/*/gitdir` record that is missing, a plain folder or a FIFO, and a `worktrees/` entry that is a file, are
skipped in both, as git skips them; a record that is a link not leading to a regular file (to nothing, a loop, a folder,
a target that cannot be inspected) keeps no entry in both. Python also rejects an empty `commondir`, as the shell
does, and both reject a `commondir` that exists but is not a regular file (a folder, a FIFO, a dangling link), which
git dies on, rather than skip it as absent (round 8). On Windows Git Bash, a record git writes as `C:/...` did not
match the `/c/...` spelling with `-ef` in CI, so the shell converts a drive-letter record with `/usr/bin/cygpath -u`,
and keeps no entry when that program is missing or the conversion fails (round 8, issue #945). The shell
then resolves the folder with `cd -P` and `pwd -P`, the form the walk compares for the resolved PATH entry, and a
drive-letter record whose worktree folder still exists without its `.git` keeps no entry (round 9; a record whose
folder is gone protects nothing and is still compared; `git worktree prune` clears a stale one). Probes on the Windows
job showed `cygpath` and `-ef` work there (round 10) and an xtrace found the real cause (round 11): passed to Git Bash
through `-c`, the filter's bracket `[/\\]` arrived as `[/\]`, which never closes, so `C:/...` never matched as a drive
path. The filter now spells a backslash as a quoted single one (`'\'`) and holds no double backslash, which a test
checks. These steps are checked only by the informational Windows job; issue #955 tracks checking every Windows change
on a Windows machine. The Python helpers compare `C:/` natively with `samefile`. Each `cygpath` and `cd -P` is a
process start, which costs tens of milliseconds on Git Bash, so the shell reads and resolves the records once per run
and then only compares each folder against the stored result (issue #965: redoing it for every folder checked took a
Windows run about 18 minutes, now about 5 seconds). A record added or changed while the filter runs is seen by the next
run only, as Python, which also collects the records once, already does. A folder whose `.git` or `commondir` content holds a control character counts as inside, and a record
that holds one, or is empty, unreadable, over 8192 characters or not naming a `.git`, keeps no entry; the empty-PATH
message names both
and points at `git worktree prune`. A `gitdir:`, `commondir` or
worktree-record value counts as a Windows drive path only as a letter, a colon and a slash or backslash, and only
where `/usr/bin/cygpath` exists (Git Bash); elsewhere it is joined to the `.git` file's or record's folder as git
joins it, so `x:1/...` and `C:/x` stay relative on POSIX (round 11, `_rv_abs`); a `gitdir:` or `commondir` value must still pass the `HEAD`,
`objects/` and `refs/` checks, and a record can only add a folder that counts as inside. A checkout at `/`, another worktree of this repository at `/`, or a git directory at `/` keeps no entry, since every folder is inside it: stripping the last name from `/usr` leaves an empty string, not `/`, so the walk up from an entry tests `/` and its `.git` as a separate last step. No join adds a `//`,
which Git Bash reads as a network (UNC) path: a folder that can be `/` drops its trailing slash first (`${G%/}/.git`),
and a test checks this with strace where strace runs. A `//` spelled in a PATH entry, a `gitdir:` or `commondir` line,
or a link target is still looked up as written. A folder outside is dropped too
when one of the programs the review runs by name is a link in it that leads inside or passes through.
Built-ins cannot read a file link, so `/usr/bin/readlink` does, by absolute path and one step at a time. A link
it cannot read (no such program, as on NixOS) drops the folder, which can leave no PATH and stop the chain, and so
does a chain of more than 32 file links where the system resolves that many (Linux allows 40; macOS stops at
32 itself, so there such a link cannot run and is skipped). Git Bash is the exception: Cygwin's `[ -e ]` gives
up after 10 links while Windows follows up to 63 and runs the program, so there every program link is followed
whether `[ -e ]` resolves it or not (#945). Folder links resolved by `cd -P` are not counted.
A shell's `$(...)` drops trailing newlines, so a folder or link target whose name ends in one would be checked
under a different name than the one PATH keeps: each capture appends `x` and strips it again, and an entry
or link step whose path holds a control character is dropped. `.git`, `commondir` and worktree records are read
up to a NUL for the same reason, and only one final line feed is removed; no read is unbounded (`HEAD` is cut at
255 characters as git cuts it, the others are rejected over 8192 characters, so they fail closed, in the shell and
Python alike; the shell counts characters, Python bytes). Python cuts a worktree record at a NUL too, and rejects a
`.git` or `commondir` holding one. Whether bash 3.2 (macOS) stops `read -d '' -n` at a NUL was not checked. A carriage return is kept on purpose so the control-character
check treats it as inside; that is stricter than git, which also drops a final CR, so a CRLF `.git` or `commondir`
in the checkout stops the chain. A checkout or git directory path holding one keeps no entry, so the chain stops, and a folder whose
git directory path holds one counts as inside. An unreadable or empty `.git` file or `commondir` is treated the
same way, and so is a working directory whose path cannot be read (`pwd -P` fails, as in a deleted folder); the
path is read once and reused, so a second call cannot skip the walk. So is a `.git` that git itself would not
accept, for example a folder missing `objects/` or `refs/` or with a `HEAD` git would not accept (git skips it and
walks on), a `.git` file without the `gitdir: ` prefix, or one naming no folder, a folder with such a `HEAD`, or a
folder whose common directory (after `commondir`) lacks `objects/` or `refs/` (git stops with an error), or a
dangling link.
`HEAD` is accepted as git's `validate_headref` does: a link whose target starts with `refs/`, or a file whose first
255 bytes are `ref:` and optional spaces, tabs, LFs or CRs (git's own white space set, which leaves out `\v`, `\f` and
the Unicode spaces a shell's `[[:space:]]` would match) before `refs/`, or start with 40 hex digits (a SHA-256 id
starts with them too); the shell counts characters, which is the same for ASCII. The check is close to git's, not
identical: a `.git` folder with a `commondir` but no `objects/` or `refs/` of its own is rejected (stricter than git,
so it fails closed). The Python helpers in `git_review_common.py` apply the same `HEAD` and prefix checks, and trim
only trailing CRs and LFs, as git does, so a CRLF `.git` passes there but stops
the shell chain. A rejected `.git` never reaches the `commondir` step, so a `commondir` planted beside it cannot swap
in another directory: the search for the checkout stops at the first
`.git`, so without this the real checkout above would not count as inside. This fails closed: a stray broken `.git`
above a PATH folder drops that folder, and one above the working directory keeps no entry, which the empty-PATH
message names as a possible cause. Not
caught: a link to a program outside that list, and a hard link. Each name is also checked with `.exe`, `.com`,
`.cmd` and `.bat`, the suffixes Windows tries for a bare name (npm installs Codex as `codex.cmd`), as `safe_path`
does for `codex`, `node` and `git` (other PATHEXT suffixes such as `.ps1` are not checked); checked on Windows
Git Bash in #945. Windows reads `..` in a link target by its text, while Cygwin goes through any folder link
before it, so the two can reach different folders. On Git Bash the filter therefore also resolves each PATH
entry and each program link as Windows does (`_rv_win`: every file or folder link read, its target joined and
`..` collapsed by text, at most 32 links, each step checked for the repository). An entry whose Windows folder
is not the one `cd -P` reached is dropped, as is a target holding a backslash or a `..` above a drive or mount
(`/c/..`, `/tmp/..`), where Git Bash's path space and Windows' differ. On one Windows machine's real PATH (97
entries) the filter kept the same 84 entries as before, about 0.2 s slower (#945). A worktree record with a root but no
drive (`/x/wt/.git`) is refused there too, as Git for Windows writes a drive path or a relative one. If nothing is left, the chain stops: an empty PATH would make the shell look in the current
directory. `builtin` keeps a user's own `cd` function out of it. Each Bash call is a fresh shell, hence the
`export PATH` statement on later calls. An entry that cannot be entered (missing, or without search permission)
cannot supply a program, so it is dropped without setting `PATH_FILTERED`; one spelled inside the checkout counts
as inside and sets it.
