# Plan: Codecov and the quality-kit coverage tier check for a TypeScript (Jest, GitHub Actions) repository

Plan only. Nothing is written, copied or run. Source: quality-kit `using-codecov` SKILL.md and
`references/project-setup.md` (steps 1-5, followed in order), plus the plugin-root assets.
`${CLAUDE_PLUGIN_ROOT}` = the installed quality-kit plugin root. Every write below happens only after
your explicit approval of that one file (one `AskUserQuestion` per file, showing the exact content or diff).

## Step 0: questions before anything is written

Asked once, up front (no write depends on guessing):

1. Your exact Jest test command in CI (e.g. `npm ci && npx jest --coverage`, or `pnpm`/`yarn`), and the Node version.
2. Where your Jest config lives (`jest.config.ts`/`.js`, or the `jest` key in `package.json`), and your source
   globs for `collectCoverageFrom` (e.g. `src/**/*.{ts,tsx}`, excluding `*.d.ts`, tests, generated code).
3. Report format: LCOV (`coverage/lcov.info`, the template's default) or Cobertura. The plan assumes LCOV.
4. Your default branch name (the template triggers `push` on `main`).
5. Whether you want tier thresholds other than the defaults (green >= 80, yellow >= 70, orange >= 50, red below),
   i.e. whether to create the optional override file.
6. Generated or vendored paths Codecov should ignore (for `codecov.yml` `ignore:`).
7. Whether `.github/workflows/coverage.yml` or `codecov.yml` already exist (if so, I show a diff, not a new file).

## Step 1: Codecov and the upload token (you do this; I write nothing)

- You sign in at codecov.io with GitHub and add the repository.
- You copy the upload token (repository Configuration > General, or the org's Global Upload Token) and paste it
  directly into GitHub: Settings > Secrets and variables > Actions > `CODECOV_TOKEN`.
- The token is never pasted into this conversation, printed or written to any file. Keep it even for a public
  repository (tokenless upload applies only to fork branches or when the org admin turned token auth off).

## Step 2: copy the vendored tier script, defaults and pins file

CI runners have no Claude plugins, so these three are copied verbatim from the plugin root:

| # | Source | Target | Ask before writing |
|---|---|---|---|
| 2a | `${CLAUDE_PLUGIN_ROOT}/scripts/qlty-coverage-tier.py` | `.github/quality-kit/qlty-coverage-tier.py` | "Copy the tier script (unmodified) to `.github/quality-kit/`?" |
| 2b | `${CLAUDE_PLUGIN_ROOT}/assets/qlty-coverage-tiers.yml` | `.github/quality-kit/qlty-coverage-tiers.yml` | "Copy the default thresholds (80/70/50)?" |
| 2c | `${CLAUDE_PLUGIN_ROOT}/assets/qlty-coverage-tier-requirements.txt` | `.github/quality-kit/qlty-coverage-tier-requirements.txt` | "Copy the hash-pinned PyYAML/defusedxml requirements?" |

All three go in together: the workflow fails closed if the base branch has only one of script/defaults, or has
the script without the pins file. To update later: compare with the plugin's current copies and re-copy on approval.

Optional 2d (only if you answered yes to Q5): create `.github/coverage-tiers.yml` (tracked, team policy):

```yaml
version: 1
tiers:
  green: 85   # only the keys you change; omitted keys keep the defaults
```

Ask: "Create the override with these values?" Note: an unknown key, a value outside 0-100, or values not in the
order green >= yellow >= orange make the script exit 2 (the check fails). CI reads the override from the base
branch, so it only applies to PRs whose base already contains it.

## Step 3: the report (Jest config edit)

Target: your Jest config (`jest.config.ts`/`.js` or the `package.json` `jest` key). Proposed change:

```js
collectCoverage: true,              // or pass --coverage in the CI command
coverageReporters: ["lcov", "text-summary"],
coverageDirectory: "coverage",
collectCoverageFrom: ["src/**/*.{ts,tsx}", "!src/**/*.d.ts"],  // your globs from Q2
```

`collectCoverageFrom` matters: without it a file no test imports is absent from the report, so its changed lines
count as unmeasurable rather than missed and the tier reads too high. The report path `coverage/lcov.info` is
relative to the repository root (the tier job runs from the root). Ask: "Apply this diff to your Jest config?"

## Step 4: the workflow

| Source | Target |
|---|---|
| `${CLAUDE_PLUGIN_ROOT}/assets/qlty-coverage-workflow.yml` | `.github/workflows/coverage.yml` |

Edits after copying (shown as one diff in the approval question):
- `REPORT: coverage/lcov.info` and `REPORT_NAME: lcov.info` (already the template defaults for LCOV).
- Replace the placeholder step `echo "replace this step..." && exit 1` (it fails on purpose) with your Node setup
  (`actions/setup-node`, pinned by SHA) and the test command from Q1, writing `coverage/lcov.info`.
- Adjust `push.branches` if your default branch is not `main`.
- Keep every action pinned by SHA, as in the template.

What it does: `coverage` runs the tests and keeps the report as an artifact; `codecov-upload` uploads it to Codecov
in its own job (so the PR's test code never runs where `CODECOV_TOKEN` is; `continue-on-error`, Codecov is only a
view); `coverage-tier` (PRs only) restores the script, defaults, pins and override from the base SHA under
`$RUNNER_TEMP`, installs dependencies with `uv pip install --require-hashes`, computes the tier on
`git diff HEAD^1 HEAD`, posts one sticky comment and fails on orange or red.

Ask: "Write `.github/workflows/coverage.yml` with these edits?"

## Step 5: `codecov.yml`

Target: `codecov.yml` at the repository root (new, or a diff if one exists):

```yaml
coverage:
  status:
    project:
      default:
        informational: true
    patch:
      default:
        informational: true
comment: false
ignore:
  - "<generated/vendored paths from Q6>"
```

One PR comment (the tier's), and Codecov statuses that never block. Ask: "Write `codecov.yml`?"

## Order of writes

1. (You) Codecov repository added and the `CODECOV_TOKEN` secret set.
2. 2a, 2b, 2c (vendored script, defaults, pins), then optional 2d (override).
3. Jest config edit.
4. `.github/workflows/coverage.yml`.
5. `codecov.yml`.

All can ship in one PR. On that first PR the base has no tier script, so the workflow uses the PR's own copies,
says so in the job summary and skips the PR comment (no write token next to PR-controlled code); from the next PR
on, the trusted base copies are used.

## After setup / notes

- Branch protection: leave `coverage`, `codecov-upload` and `coverage-tier` out of the required checks unless you
  want orange and red to block merges (quality-kit's default: a failing but not required check).
- Limit: only the thresholds and the script are trusted; the PR's own code and Jest config still decide what is
  measurable (e.g. `/* istanbul ignore */`, a narrowed `collectCoverageFrom`), and a PR can edit the workflow
  itself. Review coverage-configuration changes like code.
- Optional local check before pushing (on request, not part of setup): `npx jest --coverage`; write
  `git -c core.quotePath=false diff --no-ext-diff --no-textconv --text --src-prefix=a/ --dst-prefix=b/ --unified=0
  origin/main...HEAD` to a scratch file (approved per run; never a persistent `git diff` allow rule); then
  `uv run --no-project --no-config --with pyyaml==6.0.3 --with defusedxml==0.7.1 python -I
  ${CLAUDE_PLUGIN_ROOT}/scripts/qlty-coverage-tier.py --coverage coverage/lcov.info --diff <diff file> --format markdown`
  (exit 0 green/yellow, 1 orange/red, 2 refused input, 3 missing dependency).
- Later API reads need a separate personal token, `CODECOV_API_TOKEN` (not the upload token); none for public repos.
- Nothing in this session uploads coverage or changes Codecov settings.
