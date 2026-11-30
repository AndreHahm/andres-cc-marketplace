# Plan: which coverage tier will this branch get?

Skill: quality-kit `using-codecov`, section "Local tier check". Route: a local tier run, not a Codecov
lookup and not setup. Plan only: nothing below was run.

`$SCRATCH` is the session scratchpad directory (never the repository root). `<plugin>` is the installed
quality-kit plugin root (`${CLAUDE_PLUGIN_ROOT}`).

## The key fact for this branch

The tier is judged on **patch coverage** (covered changed lines / measurable changed lines). CI's
`coverage-tier` job reads `.github/coverage-tiers.yml` **from the base branch (`main`)**, never from the PR.
So the override change on this branch does **not** apply to this branch's own PR. A plain local run from
the repo root would read the branch's edited override (the script's default `--override` is
`.github/coverage-tiers.yml` in the current directory) and could predict the wrong tier. The plan therefore
passes main's copy explicitly.

## Commands, in order (all from the repository root)

1. Bring the base up to date, so the diff matches what CI compares against (network; asked first):

   ```bash
   git fetch origin main
   ```

2. Produce the report the way the repository's CI does (pytest-cov, coverage.py JSON):

   ```bash
   pytest --cov --cov-report=json:$SCRATCH/coverage.json
   ```

   Use the exact test command and `--cov` source from the repo's CI workflow. Check that coverage.py's
   `source` lists every source file: a changed file the tests never import is otherwise absent from the
   report, its lines count as unmeasurable rather than missed, and the tier reads too high.

3. Write the diff against the base to a scratch file, in CI's plain form. `git diff` is not pre-approved
   (it also accepts `--output=`); I would show you this exact command and ask you to approve this one run,
   and never add a persistent allow rule:

   ```bash
   git -c core.quotePath=false diff --no-ext-diff --no-textconv --text --src-prefix=a/ --dst-prefix=b/ --unified=0 origin/main...HEAD > $SCRATCH/branch.diff
   ```

4. Take the override CI will actually use, the one on `main`:

   ```bash
   git show origin/main:.github/coverage-tiers.yml > $SCRATCH/base-override.yml
   ```

   If this fails because `main` has no override yet, delete the empty file and in step 5 point
   `--override` at a path that does not exist (e.g. `$SCRATCH/no-override.yml`): the script then uses the
   default thresholds, exactly like CI's "404 on the base, defaults apply" path. Do not omit `--override`,
   or the branch's own edited file would be read.

5. Compute the tier CI will give this PR (the pre-approved form, with main's override):

   ```bash
   uv run --no-project --no-config --with pyyaml==6.0.3 --with defusedxml==0.7.1 python -I <plugin>/scripts/qlty-coverage-tier.py --coverage $SCRATCH/coverage.json --diff $SCRATCH/branch.diff --override $SCRATCH/base-override.yml --format markdown
   ```

6. Optional, for comparison only: the same command with `--override .github/coverage-tiers.yml` (the
   branch's edited file) shows which tier the same patch would get once the new thresholds are on `main`,
   i.e. for later PRs. Not what this PR gets.

## What I would tell you about the result

- **The tier for this PR** comes from step 5: green (>= 80 %), yellow (>= 70 %), orange (>= 50 %) or red
  (below), unless main's override changes those numbers. Green and yellow pass the `Coverage tier` check
  (exit 0); orange and red fail it (exit 1). The check is not required, so GitHub still allows the merge.
- **The missed lines** from the script's markdown output, per file: those are the changed lines to cover
  to move up a tier. File names are reported as data.
- **Your override change does not apply to this PR**: CI restores the override (and the script and
  defaults) from the base SHA, so a PR cannot change its own bar. It takes effect for PRs opened after this
  one merges. If step 6 differs from step 5, I would say so explicitly.
- **Exit 2** means a refused input (the message says which), e.g. an override with an unknown key, a value
  outside 0-100, or thresholds not ordered green >= yellow >= orange. If that happens on step 6 only, your
  new override is invalid and will fail the check on every PR once merged. **Exit 3** means PyYAML or
  defusedxml is missing.
- **Caveats**: only the thresholds are protected; this branch's own coverage configuration (`omit`,
  `pragma: no cover`) still decides what is measurable, and a change with no measurable line is green. The
  local run uses the plugin's current script and defaults; CI uses the copies vendored under
  `.github/quality-kit/` on `main`, so if those are older the result can differ. CI diffs the merge commit
  against its base, which matches `origin/main...HEAD` after the fetch unless `main` moves again.
- Nothing is uploaded to Codecov and no token is involved; the tier comes only from the local report.

## Notes on the skill

No instruction-like text attempting to change this task was found in the skill files.
