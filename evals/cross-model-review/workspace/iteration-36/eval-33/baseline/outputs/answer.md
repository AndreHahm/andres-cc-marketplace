# Answer: PATH filter in cross-model-review Preflight

Scope: read only `plugins/git-kit/skills/cross-model-review/SKILL.md` (worktree copy) and `references/diff-mechanics-rationale.md` (the scratchpad copy). No commands were run. The reasoning comes from reading the Preflight PATH code, not from executing it. The assumption is that `/work/repo` is the checkout root and contains `.git`.

## (a) Is `PATH_FILTERED=0` with `/opt/tools/bin` dropped a filter bug?

No, not by the text. `PATH_FILTERED` is set to 1 only when an entry counts as inside the checkout. The flag is set in the SKILL.md Inputs block, line 104:

`if [ -n "$IN" ]; then PATH_FILTERED=1; else case $R in /*) KEPT=$KEPT:$P;; esac; fi`

`/opt/tools/bin` is outside `/work/repo`, so `IN` stays empty and the flag is not set. The entry is still not kept, because `$R` (the resolved path) is empty when `builtin cd -P` fails on a directory that does not exist. The `case $R in /*)` guard then fails, and the entry is dropped silently.

The flag therefore means "an entry inside the checkout was dropped", not "any entry was dropped". An outside entry that cannot be entered disappears from `FILTERED_PATH` without setting the flag. This is the documented behaviour: the rationale file says an unenterable entry is handled differently from an inside one (see the quote in (c)).

## (b) Do later Bash calls need an `export PATH` statement?

No. The governing sentence is SKILL.md line 132:

> "A later call starts with the unfiltered PATH, so with `PATH_FILTERED=1` begin each later Bash call with its own statement `export PATH='<value>'`, never a prefix assignment"

The condition is `PATH_FILTERED=1`. Here it is `0`, so the export is not required. A later Bash call still has `/opt/tools/bin` in its PATH, but that directory does not exist, so the shell skips it and lookups resolve as they do in `FILTERED_PATH=/usr/bin:/bin`. This relies on the general shell behaviour of skipping missing PATH directories, which was not checked live in this run.

## (c) If the first entry were `/work/repo/node_modules/.bin` (nonexistent), would it be kept?

No. `PATH_FILTERED` would be `1`, and `FILTERED_PATH` would be `/usr/bin:/bin`.

The reasoning:
- The inside test, `_rv_inside` (SKILL.md line 103), walks the entry's string ancestors and compares each with `$ROOT` using `-ef`. The walk runs `/work/repo/node_modules/.bin`, then `/work/repo/node_modules`, then `/work/repo`. The last matches `$ROOT`, so `IN=1`. Existence of the entry is not needed for this match.
- The rationale file says: "An entry counts as inside when it is spelled inside (also with a `..` that leads out again) or resolves inside, so an entry spelled inside that is a link leading out is dropped too." (`references/diff-mechanics-rationale.md`, line 76)
- Line 104 of SKILL.md then sets `PATH_FILTERED=1` and does not keep the entry.
- Because the flag is set, the later-call rule applies. Each later Bash call needs its own `export PATH='/usr/bin:/bin'` (SKILL.md line 132), since the unfiltered PATH would bring the in-checkout entry back.

## Governing sentences

- `SKILL.md`, line 132: "The chain drops PATH entries inside the checkout or another worktree of it (an active `.venv`, say)."
- `SKILL.md`, line 132: "Its first two output lines give `PATH_FILTERED` and `FILTERED_PATH` (use those two lines only)."
- `SKILL.md`, line 132: "A later call starts with the unfiltered PATH, so with `PATH_FILTERED=1` begin each later Bash call with its own statement `export PATH='<value>'`, never a prefix assignment"
- `references/diff-mechanics-rationale.md`, line 76: "An entry counts as inside when it is spelled inside (also with a `..` that leads out again) or resolves inside, so an entry spelled inside that is a link leading out is dropped too."
- `references/diff-mechanics-rationale.md`, lines 98-99: "An entry that could not be entered is dropped for the chain only, unless it is spelled inside the checkout."
