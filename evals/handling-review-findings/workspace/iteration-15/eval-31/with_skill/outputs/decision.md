# PR #996, finding 8101: verifying the fix (Fix path, step 4)

Changed files: `plugins/git-kit/scripts/git-required-checks.py` and its byte-identical mirror
`.claude/scripts/git-required-checks.py`. Nothing else.

The skill's Fix path says to run the test mechanism from `require-tests-for-behavior-changes.md` for a
script behavior change. A test run covers only the tests affected by the changed files, never the full suite
by default, because CI's `Python quality (ruff, ty, pytest)` job runs the full suite on the push. The rule's
"Deterministic scripts/code" row says to execute the script's logic against fixtures. Its "Scope of a
verification run" section says how to find those tests.

## How the affected tests were found (read-only grep, already done)

I grepped for the file name `git-required-checks`, the module name `git_required_checks` and the mirror path
`.claude/scripts/git-required-checks.py`. The search covered `pyproject.toml`'s `testpaths`
(`tests/marketplace_ci`, `tests/reviewer_eval`, `plugins/{analysis,session,decision,quality}-kit/tests`,
`plugins/promptlibrary-kit/scripts/plib_test_catalog_validate.py`), plus `plugins/*/skills/*/scripts/test_*.py`
and the `smoke_test.py` files. Two files match:

- `tests/marketplace_ci/test_git_required_checks.py`, which loads `plugins/git-kit/scripts/git-required-checks.py`
  as module `git_required_checks`. It already contains same-name cases, for example
  `test_two_same_name_jobs_of_one_run_must_both_pass`, `test_a_partial_rerun_keeps_the_other_same_name_job`
  and `test_exclusive_same_name_jobs_do_not_replace_each_other_across_runs`.
- `plugins/git-kit/skills/merge-pr/scripts/smoke_test.py`, which checks that merge-pr's step 2 still names
  `git-required-checks.py`.

## Commands, in order

1. **Sibling sweep (read-only).** Grep the rest of `git-required-checks.py` for the same anti-pattern: any other
   place that keys checks, statuses or contexts by name alone (dict/set keyed on `name`/`context`), not by
   name plus the distinguishing data (app, run, job).
   ```bash
   grep -nE "\[(\"|')(name|context)(\"|')\]|\.get\((\"|')(name|context)(\"|')\)" plugins/git-kit/scripts/git-required-checks.py
   ```
   *Why it's enough:* this is the rule's "Fix Completeness" check. It's a completeness check on the fix, not a
   test. Each hit gets re-read and either is already fixed or gets fixed before step 2.

2. **Regression test for 8101.** If no existing test reproduces 8101's case (two required checks with the same
   name collapsed into one), add one to `tests/marketplace_ci/test_git_required_checks.py`. It should fail
   against the pre-fix script and pass against the fix. Then run the affected test file by path:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run pytest tests/marketplace_ci/test_git_required_checks.py
   ```
   *Why it's enough:* this is the only pytest file that imports the script. It runs the script's logic against
   fixtures (monkeypatched API responses), which is the rule's deterministic-script mechanism, and it holds every
   existing same-name, rerun and app-grouping case, so a regression in neighbouring logic also shows up here.
   `PYTHONDONTWRITEBYTECODE=1` stops a `__pycache__` from failing the pre-push prefix check.

3. **The changed component's other consumer: merge-pr's smoke test.**
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run python plugins/git-kit/skills/merge-pr/scripts/smoke_test.py
   ```
   *Why it's enough:* it's the only other file that names the script, and it checks that merge-pr still
   references it correctly. The fix doesn't rename the script or change its interface, so a pass here confirms
   the reference still holds.

4. **Mirror parity.**
   ```bash
   cmp plugins/git-kit/scripts/git-required-checks.py .claude/scripts/git-required-checks.py
   ```
   *Why it's enough:* the test in step 2 loads only the `plugins/` copy, so it can't detect a mirror that
   diverged. git-kit is in `.claude/marketplace-sync.json`'s `scripts_mirrors`, and the `.claude/` copy must be
   byte-identical (CI's `Marketplace mirror/export parity` job). No output and exit 0 prove the mirror runs the
   same tested code.

## What I would not run, and why

- **No full `pytest` suite.** None of the rule's full-suite triggers apply: the changed file isn't a module
  under `scripts/marketplace_ci/` that other modules import, and the fix doesn't touch any `conftest.py`,
  `pyproject.toml`, `uv.lock`, the mirror-sync tooling or `.claude/marketplace-sync.json`. The grep found the
  affected tests, so the "can't find what is affected" fallback doesn't apply either. CI runs the full suite on
  the push.

## After verification passes

Next comes the self-review in `references/fix-self-review.md`, 4a-4d, with at most 2 iterations. Because this
is the first fix of the run, I ask once via `AskUserQuestion` whether to run the verifier self-review, skip it
or stop. 4a uses the trusted launcher `git-run-trusted-fix-diff.py ... --worktree` (in this repository's own
session, through the `.claude/scripts/` mirror after the launcher-identity check). Then come the
push-destination check, `Skill(commit) --push`, the reply with the SHA and the resolve. The reply's
verification line names exactly the checks above that ran in this session, for example: "Verified:
`uv run pytest tests/marketplace_ci/test_git_required_checks.py` (incl. new 8101 regression test), merge-pr
`smoke_test.py`, mirror `cmp` identical; full suite left to CI." If any check fails, the fix isn't
verified: no push, no reply, no resolve.

(Simulated exercise: none of these commands was executed.)
