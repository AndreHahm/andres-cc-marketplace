# Iteration 36 (2026-11-30): eval 33, a PATH entry that cannot be entered

Change under test: the closing sentence of `references/diff-mechanics-rationale.md`'s PATH-filter section
(lines 98-100 when this ran) now says that an entry that cannot be
entered (missing, or without search permission) is dropped without setting `PATH_FILTERED`, and that one spelled
inside the checkout sets it (handoff item F1). The old sentence was "An entry that could not be entered is dropped
for the chain only, unless it is spelled inside the checkout." The behavior was checked live against
`git-review-path.sh` before the edit: a missing or unsearchable outside entry printed `PATH_FILTERED` unset, and a
missing entry spelled inside printed `PATH_FILTERED=1`.

Arms: `with_skill` read the worktree's edited reference file; `baseline` read main's reference file at 7febd463
(a scratchpad copy, byte-identical to main). Both read the same SKILL.md. Plan-only, one run per arm, no scripts
read, model inherited from the session and not recorded, graded by the authoring session (no independent grader).

Result: 3 of 3 in both arms, so the eval did not separate them. The baseline reached the same answers from the
filter code that SKILL.md carries inline (lines 103-104) and from line 76's spelled-inside rule, and quoted the old
sentence without misreading its "unless". So the change makes the rationale say what the code does; it did not
change the observed behavior in this scenario.
