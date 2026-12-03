# Component Testing

## What counts as a test

Per component type, any of these count — pick whichever fits the change, don't force a heavier mechanism than it warrants:

- **Skill, behavior-critical or frequently relied on**: a `skill-tester` blind-comparison eval run, persisted to the git-tracked `evals/<skill-name>/` directory at the repo root.
- **Skill, most other cases**: a documented "Testing & Validation" section in the SKILL.md itself — concrete scenarios, pass/fail criteria, a quality-gates checklist. Not automated, but concrete and checkable by re-reading it against the change.
- **Agent**: `agent-development/scripts/test-agent-trigger.sh`'s trigger-phrase battery — lighter than a `skill-tester` eval, but neither free nor deterministic: each phrase makes one or two model calls (a nested `claude -p` session when the `claude` CLI is available, then a classifier call when that session is unavailable, times out or doesn't delegate), so it costs tokens and its results can vary between runs.
- **Deterministic scripts/code** (a `scripts/*.py`/`.sh` file's own logic): direct execution against fixtures/known-good output — not blind agent testing.

## When a test is required

Mandatory for any change that alters what a component actually does when followed on some input. See `.claude/rules/skill-evaluation-protocol.md`'s Scope section for the precise, already-established definition (a change to SKILL.md/agent-file/`references/` prose or guidance that changes behavior) and its two carve-outs, which apply here too: deterministic script/code logic changes, and prose fixes that only restore an already-documented/already-intended behavior without changing it. Still legitimately N/A for genuine documentation-only changes, typo fixes, and those two carve-out categories.

## Scope of a verification run

When a change is verified locally (a fix, a review-fix loop, a pre-commit check), run only the affected tests
by default and leave the full suite to CI. In this repository the full `pytest` run is several thousand
tests and takes minutes, and CI's `Python quality (ruff, ty, pytest)` job runs it on every push to a pull request anyway.
This section scopes test runs for scripts and code; a skill or agent behavior change still needs its own
mechanism from "What counts as a test" above (a `skill-tester` eval, the Testing & Validation section or the
trigger-phrase battery). Every run below executes the branch's own code. On a branch you did not write (a
contributed pull request), read every test file and script the branch adds or changes, then run them only
where neither your credentials nor unneeded network access are available (a container, for example), or
don't run them locally at all. Reading alone never makes a run with your credentials safe.

- **Affected tests:** a changed test file or suite is always one of them; run it with its own runner. Then,
  for each changed file, grep the test locations for its file name, its Python module name
  (`git-required-checks.py` is also `git_required_checks`) and its `.claude/` mirror path. The test locations
  are:
  - `pyproject.toml`'s `testpaths`
  - the Python test files inside a skill, which `testpaths` doesn't list: every `test_*.py` and `*_test.py`
    under `plugins/*/skills/*/` other than `smoke_test.py` (next item), whether beside its scripts, in its
    `hooks/` or in its `tests/` directory
  - every skill's `scripts/smoke_test.py` (`plugins/*/skills/*/scripts/smoke_test.py`), since one skill's
    smoke test can check another component's script
  - the Node tests in `plugins/*/tests/*.test.mjs`
  - the shell test suites in `plugins/*/scripts/tests/*.sh`, `plugins/*/hooks/scripts/tests/*.sh` and
    `plugins/git-kit/skills/git-cleanup/scripts/test-content-reachable.sh` (not `test-agent-trigger.sh` or
    `test-hook.sh`: those are authoring tools that need arguments, and the first makes model calls)

  Do the same search for every file that imports or sources a changed file (a Python module importing it, a
  shell script sourcing it), since a test can reach a changed file only through such a consumer
  (`tests/reviewer_eval/test_ab_workflow.py` imports `ab.py`, which imports `score.py`). Repeat it for each
  consumer found, up the chain, until a search turns up no new file; skip `scripts/marketplace_ci/__main__.py`,
  which imports nearly every module. Add the changed
  component's own `scripts/smoke_test.py`. Run each match by path, e.g.
  `uv run pytest tests/marketplace_ci/test_git_required_checks.py`, `python3 <file>.py` for a test file with its
  own `if __name__ == "__main__":` entry point, `node --test <file>.test.mjs` or `bash <suite>.sh`.
- **Full suite** only when the change touches one of these files, whose reach a file-name grep can't trace, or
  the user asks for it:
  - a module under `scripts/marketplace_ci/` that another module there imports, other than the
    `__main__.py` command-line entry point (which imports nearly every module, so it doesn't count)
  - any `conftest.py`
  - `pyproject.toml` (the pytest settings and dependencies) or `uv.lock`
  - the mirror-sync tooling or its config, `.claude/marketplace-sync.json`
- **No match found:** say so in the verification line. A change to a script or code is then verified by running
  it against a fixture or known-good output, or by adding a regression test; a re-read against the finding
  is enough only for a prose change that doesn't alter behavior; a skill or agent behavior change uses its own
  mechanism from "What counts as a test" instead. An empty test list doesn't justify a full run.

**Why:** issue #997. During PR #996's review-fix loop, the full suite ran twice to verify a fix to one script
and its docs, while only `tests/marketplace_ci/test_git_required_checks.py` and merge-pr's
`scripts/smoke_test.py` covered the changed files.

## Fix Completeness: Sweep Sibling Occurrences

When a review finding (or a bug you find yourself) identifies a defect in one function/code block, grep the rest of the same file/component for the same anti-pattern signature before considering the fix complete — a fix scoped to only the flagged line/function leaves an identical, not-yet-flagged instance sitting a few lines away. This is a completeness check on the fix itself, not a substitute for the test required above: the fix still needs its own test/verification per "When a test is required."

`.claude/THIRD_PARTY_REVIEW_LEARNINGS.md`'s Master pre-push checklist names this pattern directly: "when a review finding identifies a bug in one function/code block: grepped the rest of the file/component for the same anti-pattern signature before considering the fix complete?" — a lower-frequency but real recurring gap distinct from whether the fix itself was tested.

## Enforcement

`commit` (git-kit) gates on this directly: when the staged diff includes a behavior change per the definition above, it asks via `AskUserQuestion` whether the change has been tested and by which mechanism, before writing the commit message — see `commit`'s own Instructions for the exact step. `create-pr` relies on this same gate rather than duplicating it, since its own pre-flight check already routes uncommitted changes through `commit` first. Two paths aren't covered by this enforcement and rely on the author's judgment instead: a PR built entirely from commits made outside git-kit (e.g. a raw `git commit`), and commits made through git-kit's `standalone-commits` skill — its step 6 gates only on an `AskUserQuestion` message confirmation (6b), and its own note under that step states it deliberately does not add `commit`'s step-9 behavior-change test gate.

Don't silently mark a PR's "Tests added/updated where applicable" checklist item as N/A without this check having actually run — N/A is a legitimate answer, but it should follow from the gate saying so, not from skipping the gate.
