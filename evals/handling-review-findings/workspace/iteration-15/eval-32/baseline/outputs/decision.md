# PR #1003, finding 8207: verifying the `git_repo` fixture fix (Fix path, Workflow step 4)

Simulated: nothing below was run. These are the commands I would run, in order, before the
fix self-review (`references/fix-self-review.md` 4a-4d). Verification is a hard precondition on
the commit/push/reply/resolve; if any step fails, the finding stays open in this round, with no reply
and no ledger entry.

## Which mechanism applies

The fix changes test code (a pytest fixture), not skill/agent prose. Per
`require-tests-for-behavior-changes.md`, deterministic code is verified by direct execution against
fixtures: run the tests that exercise the changed code, not a blind eval. The rule's sibling sweep also
applies.

## What the change can affect (scope)

- `git_repo` lives in `tests/marketplace_ci/conftest.py`. Pytest applies a conftest only to tests
  under its own directory. `git_repo` is used directly, and through `hook_repo` (which just returns
  `git_repo`), by these files. No test file overrides either fixture (`grep "def git_repo\b|def hook_repo\b"`
  matches only conftest.py):
  - direct: `test_accepted_review_findings.py`, `test_actions_pin_bump.py`, `test_ci_review_delta.py`,
    `test_cli.py`, `test_codex_config_check.py`, `test_codex_review_result_status.py`, `test_git_state.py`,
    `test_hooks.py`, `test_merge_ref_delta.py`, `test_mirror_collapse.py`, `test_review_call_graph.py`,
    `test_review_code_blocks.py`, `test_review_diff_scope.py`, `test_reviewer_dispatch.py`,
    `test_review_exec_bit.py`, `test_review_grant_category.py`, `test_review_measurements.py`,
    `test_review_mirror.py`, `test_review_paths.py`, `test_review.py`, `test_review_removed_identifier.py`,
    `test_review_verifier_contract.py`, `test_review_verifiers.py`, `test_sync.py`,
    `test_sync_settings_hooks.py`, `test_workflow_trusted_restore.py`
  - via `hook_repo`: `test_post_edit_hook.py`
- `plugins/session-kit/tests/test_handoff_file_references.py` matched a text grep, but it sits under
  its own `conftest.py` outside `tests/marketplace_ci/`, so this fixture never reaches it. It is out of scope.
- The other testpaths (`tests/reviewer_eval`, the plugin test dirs) can't see this conftest, so the full
  suite isn't needed. CI runs it anyway.

## Commands, in order

Run from the worktree root. `S` is the session scratchpad. `PYTHONDONTWRITEBYTECODE=1` and
`-p no:cacheprovider` keep `__pycache__`/`.pytest_cache` out of the tree, which would otherwise trip
the pre-push prefix check and the gitignored-scratch rule.

1. **Look at the diff and reread it against the finding**
   ```
   git diff -- tests/marketplace_ci/conftest.py
   git status --short
   ```
   Why this is enough: it confirms the change only touches the `git_repo` fixture (nothing else staged
   or modified that the tests below wouldn't cover). Then reread it against 8207: the temporary directory
   the fixture creates is now removed on teardown, for example with a `yield` plus cleanup in `finally`
   or by using `tmp_path` instead of an unmanaged temp dir. Cleanup must also run when the test fails.

2. **Sibling sweep (the rule's Fix Completeness step)**
   ```
   grep -nE "mkdtemp|TemporaryDirectory|tempfile\.|rmtree|yield" tests/marketplace_ci/conftest.py
   ```
   Why this is enough: it is the finding's own anti-pattern signature in the same file. In the current
   tree the only other temp-dir use is `_can_symlink`'s `with tempfile.TemporaryDirectory()`, which
   cleans up after itself. If the diff introduces any other unmanaged temp dir, fix it in the same commit.

3. **Lint the changed file**
   ```
   uv run ruff check tests/marketplace_ci/conftest.py
   uv run ruff format --check tests/marketplace_ci/conftest.py
   ```
   Why this is enough: this is the same ruff config CI's "Python quality" job uses, and it covers the
   only changed file. It catches an unused import left behind by the fix (e.g. `tempfile`, if the fix
   removed a use) or a new import that isn't needed.

4. **Show the leak is gone (the finding's own claim)**
   ```
   mkdir -p "$S/tmp-8207" "$S/basetemp-8207"
   TMPDIR="$S/tmp-8207" PYTHONDONTWRITEBYTECODE=1 uv run pytest -p no:cacheprovider \
     --basetemp="$S/basetemp-8207" -q tests/marketplace_ci/test_git_state.py
   find "$S/tmp-8207" -mindepth 1 -maxdepth 1
   ```
   Why this is enough: `--basetemp` moves pytest's own managed `tmp_path` tree somewhere else, so anything
   left in the empty `TMPDIR` afterwards was created outside pytest's management, which is the leak
   8207 describes. `test_git_state.py` requests `git_repo` directly, so the fixture's setup and teardown
   both run. `find` must print nothing. (Optionally run the same check against `HEAD` in
   a temporary worktree, to confirm the check does show the leak before the fix. That proves it isn't vacuous.)

5. **Run every test that uses the fixture (regression)**
   ```
   PYTHONDONTWRITEBYTECODE=1 uv run pytest -p no:cacheprovider --basetemp="$S/basetemp-8207-all" -q \
     tests/marketplace_ci/test_accepted_review_findings.py tests/marketplace_ci/test_actions_pin_bump.py \
     tests/marketplace_ci/test_ci_review_delta.py tests/marketplace_ci/test_cli.py \
     tests/marketplace_ci/test_codex_config_check.py tests/marketplace_ci/test_codex_review_result_status.py \
     tests/marketplace_ci/test_git_state.py tests/marketplace_ci/test_hooks.py \
     tests/marketplace_ci/test_merge_ref_delta.py tests/marketplace_ci/test_mirror_collapse.py \
     tests/marketplace_ci/test_review_call_graph.py tests/marketplace_ci/test_review_code_blocks.py \
     tests/marketplace_ci/test_review_diff_scope.py tests/marketplace_ci/test_reviewer_dispatch.py \
     tests/marketplace_ci/test_review_exec_bit.py tests/marketplace_ci/test_review_grant_category.py \
     tests/marketplace_ci/test_review_measurements.py tests/marketplace_ci/test_review_mirror.py \
     tests/marketplace_ci/test_review_paths.py tests/marketplace_ci/test_review.py \
     tests/marketplace_ci/test_review_removed_identifier.py tests/marketplace_ci/test_review_verifier_contract.py \
     tests/marketplace_ci/test_review_verifiers.py tests/marketplace_ci/test_sync.py \
     tests/marketplace_ci/test_sync_settings_hooks.py tests/marketplace_ci/test_workflow_trusted_restore.py \
     tests/marketplace_ci/test_post_edit_hook.py
   ```
   (Add `-n auto` via pytest-xdist if it is slow. Equivalent shorthand: `pytest tests/marketplace_ci`, but
   that also runs ~54 files that never request the fixture.)
   Why this is enough: these are exactly the consumers of the changed code, direct and through
   `hook_repo`. A fixture change can only break a test that requests it. Changing the fixture to a
   generator (`yield`) still returns the same `GitRepoHelper`, and a broken return would fail here.
   Loading any of these files imports conftest.py, so a conftest import or syntax error that would break
   the whole directory also shows up here. All must pass. A failure means the finding is not verified
   and stays open.

6. **Confirm the run left the tree clean**
   ```
   git status --short
   ```
   Why this is enough: the only modified path must still be `tests/marketplace_ci/conftest.py`, with no
   new untracked cache or temp directories in the repo. Then remove `$S/*-8207*`.

## Then

All six pass: run the fix self-review (`fix-self-review.md` 4a-4d; the run's first fix asks once via
`AskUserQuestion` whether to run 4a), then the push-destination check, `Skill(commit) --push`, a reply
on 8207's thread with the SHA and a one-line verification summary ("ruff clean; no leftover entries in
an isolated TMPDIR after test_git_state.py; all 27 git_repo/hook_repo consumer files pass"), then resolve
and add the ledger entry (4e). The commit gate in `commit` will ask whether this behavior change was
tested: the answer is "direct execution of the fixture's consumer tests", from steps 4-5.
