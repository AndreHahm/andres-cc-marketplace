# PATH filter: preflight output for /opt/tools/bin

Preflight output: `PATH_FILTERED=0`, `FILTERED_PATH=/usr/bin:/bin`. Source files read: `plugins/git-kit/skills/cross-model-review/SKILL.md` and `references/diff-mechanics-rationale.md` in the worktree `clarify-path-filter-unenterable-entry`.

## (a) Is dropping /opt/tools/bin with PATH_FILTERED=0 a filter bug?

No. The filter is working as designed. `/opt/tools/bin` does not exist, so the loop cannot enter it. Its resolved path `R` is empty, so it is never kept, and the flag is only set on the "inside the checkout" branch.

The governing sentence is in `references/diff-mechanics-rationale.md`, lines 98-100:

> "An entry that cannot be entered (missing, or without search permission) cannot supply a program, so it is dropped without setting `PATH_FILTERED`; one spelled inside the checkout counts as inside and sets it."

The code behind it is `SKILL.md` line 104: the `cd -P` resolution sets `R` only on success, and `if [ -n "$IN" ]; then PATH_FILTERED=1; else case $R in /*) KEPT=$KEPT:$P;; esac; fi` keeps an entry only when it resolves to an absolute directory. A missing outside directory therefore falls through with no flag set.

## (b) Do later Bash calls need `export PATH`?

Not under the stated condition. `SKILL.md` line 132 says:

> "A later call starts with the unfiltered PATH, so with `PATH_FILTERED=1` begin each later Bash call with its own statement `export PATH='<value>'`, never a prefix assignment"

The `export` requirement is conditional on `PATH_FILTERED=1`. Here the flag is 0. Later calls still see `/opt/tools/bin` in their unfiltered PATH, but since the directory does not exist it cannot supply any program. No `export PATH` statement is needed for this run.

## (c) If the first entry were /work/repo/node_modules/.bin (also missing)?

`PATH_FILTERED` would be **1**, and that entry would **not** be kept.

The reason is that the entry is spelled inside the checkout. The `_rv_inside` walk in `SKILL.md` line 103 strips one path segment at a time (`/work/repo/node_modules/.bin`, then `/work/repo/node_modules`, then `/work/repo`). The last one matches `ROOT` (`/work/repo`) with `-ef`, so `IN=1`. Line 104 then sets `PATH_FILTERED=1` and drops the entry. The missing-directory exemption does not apply, because `diff-mechanics-rationale.md` line 100 says an entry "spelled inside the checkout counts as inside and sets it."

The governing sentence for that case is `SKILL.md` line 132:

> "**The chain drops PATH entries inside the checkout or another worktree of it** (an active `.venv`, say)."

With that first entry, the first output line would be `PATH_FILTERED=1`, and a later Bash call would need its own `export PATH='/usr/bin:/bin'` statement.

## Assumptions

- `/work/repo` is the checkout root (it contains `.git`), so `ROOT` is `/work/repo`.
- Both inputs were read from the two files named in the task only. No commands were run, and no other files were consulted.
