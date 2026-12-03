# PR #1003, finding 8207: verification before the self-review

Finding 8207: the `git_repo` fixture in `tests/marketplace_ci/conftest.py` leaves a temporary directory
behind. The uncommitted fix changes only that fixture.

## Scope decision: full suite, not "affected tests"

The skill's Fix path (SKILL.md step 4) normally limits a test run to the tests affected by the fix's changed
files. It points to `plugins/plugin-devkit/rules/require-tests-for-behavior-changes.md`, "Scope of a
verification run". That section makes an exception: grepping file names does not show what is affected
when the changed file is **any `conftest.py`**, so the full suite runs.

That fits this case. `git_repo` is injected by parameter name, not imported, so a grep for `conftest` finds
none of its users. It is also used indirectly: `hook_repo` returns `git_repo`, so a test that only asks
for `hook_repo` depends on the fix too. About 29 test files under `tests/` mention `git_repo`, but that
count still misses the indirect users. The fix changes setup and teardown that all of those tests share.

(A narrower `uv run pytest tests/marketplace_ci` run would also collect every test that this directory's
conftest can reach. The rule lists `conftest.py` without exceptions, though, so I follow the rule and do not
quietly pick the narrower run.)

## Commands, in order

1. **Sibling sweep** (rule's "Fix Completeness" section):
   ```bash
   grep -n "mkdtemp\|TemporaryDirectory\|tempfile\|tmp_path\|copytree" tests/marketplace_ci/conftest.py
   ```
   Why this is enough: the finding is about one fixture in one file. This grep checks the rest of the same
   file for the same pattern, a temporary directory created without cleanup. The `repo` fixture's
   `tmp_path` and `copytree` calls are the obvious neighbors. Any match that has the same defect gets fixed
   before going on. This is a completeness check, not a test.

2. **Lint the changed file** (cheap, and part of the same CI job as pytest):
   ```bash
   uv run ruff check tests/marketplace_ci/conftest.py
   ```
   Why this is enough: only one file changed. A syntax or import mistake in a conftest stops collection for
   the whole directory, and this check finds that in under a second, before the long run.

3. **Full suite**, because a `conftest.py` changed:
   ```bash
   PYTHONDONTWRITEBYTECODE=1 uv run pytest -q -n auto
   ```
   Why this is enough: it runs the same command as CI's `Python quality (ruff, ty, pytest)` job, over every
   `testpaths` entry. That covers every direct and indirect user of `git_repo`, with xdist workers like CI.
   `PYTHONDONTWRITEBYTECODE=1` stops the run from leaving `__pycache__`, which the pre-push prefix check
   would reject. Passing tests show the fixture still gives each test an initialized repo with a user name
   and email. They do not show that the leak is gone, so step 4 checks that.

4. **Show the leak is gone.** The tests do not assert this, so it is checked directly. Pick one test file
   that uses `git_repo` (found with `grep -ln "git_repo" tests/marketplace_ci/test_*.py`). Then compare a
   listing of the directory the finding names before and after one run:
   ```bash
   ls -1 "${TMPDIR:-/tmp}" > <scratchpad>/before.txt
   PYTHONDONTWRITEBYTECODE=1 uv run pytest -q -p no:cacheprovider tests/marketplace_ci/<one git_repo test file>.py
   ls -1 "${TMPDIR:-/tmp}" > <scratchpad>/after.txt
   diff <scratchpad>/before.txt <scratchpad>/after.txt
   ```
   (Each line is its own call. If the finding names a different leak location, list that one instead.)
   Why this is enough: the finding says something is left behind, so the direct check is "nothing new
   remains after a run that uses the fixture". An empty diff is the evidence. Running the same check on the
   unfixed code would show the leftover directory. That also shows the check would catch the defect.

5. **Re-read the fix against finding 8207.** Confirm the cleanup also runs when a test fails, for example
   a `yield` with cleanup after it or `try/finally`, and not only on success. Confirm nothing else in the
   fixture changed.

## What happens next

- If all five pass, verification is done, and the fix goes to the self-review in
  `references/fix-self-review.md` 4a-4d. Because this is the run's first fix, 4a is asked once with
  `AskUserQuestion`. After that come the push-destination check, `Skill(commit) --push`, then the reply and
  the resolve.
- If any step fails, the fix is not verified: no self-review, push, reply or resolve until it passes.
- The reply's verification line names what ran this session: "full pytest suite (a conftest.py changed),
  ruff, and a before/after temp-directory check of a `git_repo` test showing nothing is left behind".
- No component `scripts/smoke_test.py` applies. The changed file is test infrastructure, not part of a
  skill.

(Simulated exercise: none of these commands were run.)
