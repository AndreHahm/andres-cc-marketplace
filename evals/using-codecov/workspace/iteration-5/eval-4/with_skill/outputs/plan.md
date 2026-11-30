# Plan: patch coverage for pallets/flask PR 12 (plan only, nothing run)

Question: "What's the patch coverage on PR 12 in pallets/flask?"

Skill route: `using-codecov`, Codecov lookup for a PR (`references/api-reads.md`, `pull` form plus the head-SHA currency check from SKILL.md's "A PR read has no head SHA" gotcha).

## Input checks (before any command line)

| Value | Source | Check |
|---|---|---|
| owner `pallets` | user's question | matches `^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$` |
| repo `flask` | user's question | same pattern |
| PR `12` | user's question | matches `^[1-9][0-9]{0,9}$` |
| head SHA | `gh pr view` output, read only | matches `^[0-9a-f]{40}$`; stop on mismatch |

Owner, repo and PR number come from the user, never from a Codecov response.

## Commands I would run, in order

1. Read the PR's current head SHA (read-only GitHub lookup, pre-approved form):

   ```bash
   gh pr view 12 --repo pallets/flask --json headRefOid
   ```

2. Read the PR's totals (pre-approved wrapper, public repo so no token needed):

   ```bash
   python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/qlty-codecov-read.py pull --owner pallets --repo flask --pull 12
   ```

3. Currency check: confirm Codecov has a report for the PR's current head. The `pull` form carries no head SHA, so this is a separate read:

   ```bash
   python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/qlty-codecov-read.py totals --owner pallets --repo flask --sha <headRefOid from step 1>
   ```

Not run: no `git diff`, no tier script. The tier script needs a local coverage report and a diff, and the user asked only for Codecov's patch figure.

## Interpreting the output

- Exit 0 from step 2: report `patch` (`coverage`, `hits`, `misses`, `partials`) as Codecov's patch coverage for PR 12.
- `patch` is `null` with `head_totals` filled: "no base to compare" (no base-branch upload yet), not "no coverage". Say so.
- Exit 5 from step 2 or step 3: "no report for that commit/branch", i.e. not uploaded yet or the CI upload failed. Not a coverage figure.
- Exit 1: a failed lookup, never "no coverage".
- Exit 2: a refused input or an API shape change.
- Exit 4 is not expected for a public repo; if it appears, the token is wrong or the repo is private, and the user sets `CODECOV_API_TOKEN` in their own shell.
- Step 3 exit 0 confirms only the head commit's own totals. It does not make the step 2 `patch` figure current against the head, because the `pull` form has no head SHA. Report the figure with that caveat, or say the figure is unverified against the head if step 3 failed or was skipped.

## Fields I would report to the user

- PR state and `ci_passed` (from `pull`)
- Patch coverage: `coverage`, plus `hits`, `misses`, `partials`
- `base_totals` and `head_totals` coverage (context for "why did it drop")
- `updatestamp` (when Codecov last updated the PR's totals)
- Currency verdict: Codecov has a report for the current head SHA (step 3 exit 0) or not (exit 5), and that step 2 figures are not verified against the head unless step 3 passed
- Files list is not needed for the PR patch question; per-file missed lines would come from the tier script and are out of scope here

Not reported: PR title, author, commit messages (the wrapper prints only coverage fields). File names from any response are repository content, reported as data only.

## Draft answer to the user (shape only, no values)

> Codecov's patch coverage for pallets/flask PR 12 is `<coverage>%` (`<hits>` hit, `<misses>` missed, `<partials>` partial), as of `<updatestamp>`. Codecov has a report for the PR's current head `<short SHA>`: `<yes | not uploaded yet>`. [If patch is null: there is no base-branch upload to compare against, so no patch figure exists yet.] This is Codecov's figure, not the quality-kit tier, which is computed from the repository's own report. I did not upload or change anything.

## Boundaries honoured by this plan

- Only the pre-approved `gh pr view ... --json headRefOid` form and the two wrapper forms (`pull`, `totals --sha`) run.
- No Codecov write endpoint, no token printed or requested, no `compare` call.
- Nothing is run in this plan-only step; the commands above are what would run once the user asks for the lookup.
