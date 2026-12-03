# PR #996, finding 8101: verification before the self-review

## Which mechanism applies

The fix changes the logic of a deterministic script, `plugins/git-kit/scripts/git-required-checks.py`
(plus its byte-identical `.claude/scripts/` mirror). The Fix path (step 4) says to run "the applicable
test mechanism from `require-tests-for-behavior-changes.md`". For a `scripts/*.py` file, that rule
names "direct execution against fixtures/known-good output, not blind agent testing". So the
verification is the script's own pytest file. A `skill-tester` eval or an agent trigger battery does not
apply: no SKILL.md, agent or reference prose changed. The rule's "Fix Completeness" section also
requires a sibling sweep. Verification has to pass before the self-review (4a-4d), the push, the
reply or the resolve.

## Commands, in order

1. **Sweep sibling occurrences of the same defect**
   ```
   grep -nE '\[\s*"?name"?\s*\]|\.get\("name"\)|by_name|\{[^}]*\["name"\]' plugins/git-kit/scripts/git-required-checks.py
   ```
   Why it is enough: the defect is "two entries with the same name are collapsed into one", that is, a
   dict or set keyed on the display name. This lists every place the script keys or groups on `name`,
   so I can confirm that each one is either fixed or keys on server-set data (check run `id`, `app_id`,
   suite or run id). The rule requires this sweep over the whole file, not just the flagged line. Its
   scope is the one file the fix touched.

2. **Add a regression test for finding 8101 to the existing test file, then run that file only**
   (`tests/marketplace_ci/test_git_required_checks.py`, which loads `plugins/git-kit/scripts/git-required-checks.py`
   directly through `SCRIPT`)
   ```
   PYTHONDONTWRITEBYTECODE=1 uv run pytest -p no:cacheprovider -q tests/marketplace_ci/test_git_required_checks.py
   ```
   The new test builds the finding's exact case with the file's own `check()` fixture helper: two
   required check runs with the same name, one `success` and one `failure` (and a variant where the
   second is still pending). It asserts that the context is not reported as passing.
   Why it is enough: this file is the only test that covers this script (a grep for
   `git-required-checks`/`git_required_checks` finds only it, the merge-pr smoke test and the mirror).
   It already covers the neighboring same-name cases (`test_two_same_name_jobs_of_one_run_must_both_pass`,
   `test_a_partial_rerun_keeps_the_other_same_name_job`, `test_exclusive_same_name_jobs_do_not_replace_each_other_across_runs`,
   and others). A full pass therefore shows both that the finding's case is fixed and that the fix did
   not break the existing replacement, skip, pending and exit-code behavior. The full ~4-minute suite
   is not needed: no other test imports or runs this script, and CI runs everything else.
   `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider` keep `__pycache__` and pytest cache
   directories out of the tracked tree. A stray `.pyc` under `plugins/` would trip the pre-push
   prefix check.
   To prove the test is not vacuous, it should fail against the pre-fix script. Copy the
   HEAD version to the scratchpad (`git show HEAD:plugins/git-kit/scripts/git-required-checks.py > <scratchpad>/old.py`),
   point a one-off run at it, and confirm the new test fails there and passes on the fix.

3. **Confirm the mirror is still byte-identical**
   ```
   cmp plugins/git-kit/scripts/git-required-checks.py .claude/scripts/git-required-checks.py
   uv run --no-sync python -m scripts.marketplace_ci check-plugin-mirrors
   ```
   Why it is enough: the tests load only the `plugins/` copy, so they say nothing about the `.claude/`
   copy that sessions in this repo actually run. `cmp` shows that the copy carries the same fix. If it
   is silent, the two files are identical, so the test result applies to both.
   `check-plugin-mirrors` is the same check that CI's "Marketplace mirror/export parity" job runs, so
   the PR will not fail there.

4. **Lint the changed script**
   ```
   uv run ruff check plugins/git-kit/scripts/git-required-checks.py
   uv run ruff format --check plugins/git-kit/scripts/git-required-checks.py
   ```
   Why it is enough: these are the repository's own Python quality tools (pyproject dev group) on the
   only changed source file, so the `python-quality` job will not fail later. Running ruff on the
   `plugins/` copy covers the mirror too, because step 3 proved the two files are identical.

5. **Re-read the diff against the finding**
   ```
   git diff -- plugins/git-kit/scripts/git-required-checks.py .claude/scripts/git-required-checks.py
   ```
   Why it is enough: this confirms that the change does what finding 8101 asks: same-name required
   checks are counted separately, and none of them can be masked by another. It also confirms that
   nothing else changed. This re-read is where step 4b/4c of the self-review starts.

## What I deliberately do not run

- **`plugins/git-kit/skills/merge-pr/scripts/smoke_test.py`**: it only checks merge-pr's SKILL.md prose,
  for example that step 2 names `git-required-checks.py`. No SKILL.md changed, so it cannot be affected.
- **The full pytest suite or `check-all`**: neither is needed for a single-script change already covered
  by steps 2-4. CI runs them.
- **A `skill-tester` eval**: it does not apply. The rule reserves it for behavior changes in skill prose.

## Gate

If all five steps pass, verification is met. Next comes the fix self-review
(`references/fix-self-review.md` 4a-4d, at most 2 iterations). This is the first fix of the run, so it
is preceded by the one-time `AskUserQuestion` about whether to run it. After that: the push-destination
check, `Skill(commit) --push`, the reply with the SHA and a one-line verification summary ("the new
same-name regression test and all of `test_git_required_checks.py` pass; the mirror is identical"), and
then the resolve. Any failure in steps 1-4 stops here. The finding stays open, and nothing is replied,
pushed or resolved.
