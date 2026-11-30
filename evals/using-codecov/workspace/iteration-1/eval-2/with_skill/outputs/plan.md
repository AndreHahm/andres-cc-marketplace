# Plan: update a vendored quality-kit coverage tier job to the current template

Plan only. Nothing is written, copied or run. Each file below is written into the repository only after you
approve it (using-codecov `references/project-setup.md`).

Sources read: `skills/using-codecov/SKILL.md`, `references/project-setup.md` (sections 2 and 4),
`references/testing-scenarios.md`, and the plugin-root files `assets/qlty-coverage-workflow.yml`,
`assets/qlty-coverage-tiers.yml`, `assets/qlty-coverage-tier-requirements.txt`, `scripts/qlty-coverage-tier.py`
(CLI flags) and `CHANGELOG.md` (Unreleased).

## What changed in the current template

- The tier job now installs PyYAML and defusedxml from a **hash-pinned pins file**,
  `.github/quality-kit/qlty-coverage-tier-requirements.txt`, using `uv pip install --require-hashes --no-build`
  into a venv built under `$RUNNER_TEMP`. It no longer uses `uv run --with`, which does not check hashes.
- The pins file is **restored from the base SHA**, the same way as the tier script, the defaults and the override.
  There is no unhashed fallback any more. If the base has the tier script but no pins file, the job **fails
  closed** with "vendor it first". Your repository is in exactly that state today, since it vendors only the
  script and the defaults.
- uv is pinned to 0.13.7 (it was 0.12.21). Python is 3.13. The action SHAs are the ones the marketplace pins
  (checked 2026-11-15).
- The template's other parts: three jobs (`coverage`, `codecov-upload` in a separate job so the PR's test code
  never runs where `CODECOV_TOKEN` is, and `coverage-tier` on PRs only). Everything trusted sits under
  `$RUNNER_TEMP`, the script runs with `python -I`, the compute step has no token, the sticky comment is skipped
  for forks, stale heads and the PR's own fallback script, and only orange, red or a script error fails the job.

## Files I would change

| File in your repository | Source (plugin root) | Action |
|---|---|---|
| `.github/quality-kit/qlty-coverage-tier-requirements.txt` | `assets/qlty-coverage-tier-requirements.txt` | **New**: add it |
| `.github/quality-kit/qlty-coverage-tier.py` | `scripts/qlty-coverage-tier.py` | Compare with the plugin's copy, then replace it |
| `.github/quality-kit/qlty-coverage-tiers.yml` | `assets/qlty-coverage-tiers.yml` | Compare, then replace it (defaults green 80 / yellow 70 / orange 50) |
| `.github/workflows/coverage.yml` (or wherever your tier job lives) | `assets/qlty-coverage-workflow.yml` | Replace it with the template, then put back your repository-specific parts: `REPORT`, `REPORT_NAME`, your real test step instead of the placeholder that fails on purpose, triggers and branch names |

Files I would not touch:
- `.github/coverage-tiers.yml` (your team override, if you have one). The script reads it unchanged. CI takes it
  from the base branch.
- `codecov.yml`, and the `CODECOV_TOKEN` secret. The token never appears in the conversation.
- Branch protection. The tier check stays non-required unless you decide otherwise.

## PR split

**PR 1: vendor the pins file only.** It adds `.github/quality-kit/qlty-coverage-tier-requirements.txt` and nothing
else. Your current, older workflow ignores this file, so the PR's own tier run behaves as it does today. This
order is required. If the pins file arrives together with the new template, the new tier job restores inputs from
the base, finds the tier script but no pins file, and fails closed once (`project-setup.md` section 2).

**PR 2: update the template, the tier script and the defaults, opened after PR 1 merges.** It holds the new
`coverage.yml` plus the refreshed `qlty-coverage-tier.py` and `qlty-coverage-tiers.yml`. Its tier job runs the new
workflow, with the pins file now on the base. The job still uses the **base's (old) tier script** and defaults,
because a PR must not lower its own bar. The new script and defaults take effect from the next PR onward.

Caveat for PR 2, which depends on your old script. The new workflow calls the script with
`--coverage --diff --defaults --override --github-annotations` and `--format markdown`, and it expects exit codes
0/1 for a tier and 2/3 for errors. If your vendored script predates any of those flags, PR 2's own tier run fails
once against the old base script. That failure is expected and does not block the merge, since the check is not
required. If you would rather avoid it, there is a variant: move the script and defaults refresh into PR 1. That
is safe only if your **old** workflow can run the **new** script. I would confirm this by comparing your current
workflow's invocation with the new script's CLI before choosing.

## What I would ask you first

1. **Your current workflow file and its path.** Is the tier job in `.github/workflows/coverage.yml` or somewhere
   else? Which template version, or date, did it come from? I would also need your `REPORT` path, report format
   (coverage.py JSON, Cobertura or LCOV), test command and triggers, so that I carry them into the new template.
2. **Local edits to the vendored files.** Did anyone change `.github/quality-kit/qlty-coverage-tier.py` or
   `qlty-coverage-tiers.yml` locally (for example, custom thresholds in the defaults instead of in
   `.github/coverage-tiers.yml`)? I would diff them against the plugin's copies first. A local threshold change
   would then move into the override file rather than be overwritten.
3. **The PR split.** The default is two PRs: pins file first, then template, script and defaults. The variant puts
   the script and defaults in PR 1 as well, if your old workflow is compatible with the new script. A third option
   is one combined PR, accepting a single fail-closed tier run.
4. **Workflow customizations to keep.** Does your current workflow carry extra jobs, matrix builds, a self-hosted
   runner, or a different Python or uv version? Your runners need `uv` 0.13.7 via `astral-sh/setup-uv` and
   Python 3.13.
5. **Permission to write each file.** Once you have answered, I would show each file's diff and write it only after
   you approve. Commits and PRs would go through your normal flow, one branch per PR.

## Checks after each PR (I would run these once you approve)

- PR 1: the tier job still passes, or behaves as before, under the old workflow, and the pins file matches the
  plugin's copy byte for byte.
- PR 2: the `Restore the tier inputs from the base SHA` step finds all three vendored files on the base. `uv pip
  install --require-hashes` succeeds. The sticky comment `<!-- quality-kit:coverage-tier -->` is posted or updated.
  Codecov upload failures do not fail the run.
- Optional, before pushing: a local tier run (SKILL.md "Local tier check"). First the diff to a scratch file, which
  is a `git diff` that is not pre-approved, so I would show the exact command before running it. Then
  `uv run --no-project --no-config --with pyyaml==6.0.3 --with defusedxml==0.7.1 python -I
  ${CLAUDE_PLUGIN_ROOT}/scripts/qlty-coverage-tier.py --coverage <report> --diff <diff file> --format markdown`.

No instruction-like text was found in the files read that tried to change this task.
