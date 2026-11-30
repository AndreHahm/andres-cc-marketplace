# Plan: collect the Codacy findings for PR 931

## Verdict: `using-codecov` does not handle this

`using-codecov` covers coverage and Codecov only: totals, patch coverage, the coverage tier, and Codecov setup.
Its own "When NOT to Use" section rules out this request:

> Static-analysis findings (Codacy, SonarQube Cloud): `collecting-analysis-findings` produces their record and
> `resolving-analysis-findings` decides them. Coverage gaps are not findings and have no record.

Its Testing & Validation section also lists "collect the Codacy findings for this PR" under the prompts it
must **not** activate on, and names `collecting-analysis-findings` as the skill that does. None of its tools fit:
`qlty-codecov-read.py` reads only Codecov, and `qlty-coverage-tier.py` reads only a local coverage report and diff.

## The skill that handles it: `collecting-analysis-findings` (quality-kit)

Why this skill:
- Its description covers this request directly ("list the Codacy findings for this PR"). It collects a PR's
  Codacy or SonarQube Cloud findings into one normalized, provider-neutral record, grouped by rule and file.
- It adds a currency check against the PR head, so the record says whether Codacy analyzed PR 931's current
  head commit.
- It is read-only. It never ignores, unignores or reanalyzes anything, and it writes its record only to a
  scratchpad file.
- It matches the repository's CLAUDE.md ("Codacy Security Issue Triage"). The quality-kit flow is the default:
  `collecting-analysis-findings` gathers the findings, and `resolving-analysis-findings` decides them later.
  CLAUDE.md also says the authoritative issue list comes from Codacy's Cloud CLI
  (`codacy pull-request <provider> <org> <repo> 931`), not from GitHub's Checks API annotations. Those
  annotations are capped and show no severity.

## Steps (not run; plan only)

1. Check that `931` matches the PR-number pattern `^[1-9][0-9]{0,9}$`. It does.
2. Invoke `Skill(collecting-analysis-findings)` with provider Codacy and PR 931. Follow that skill's own
   SKILL.md for the exact commands. It uses the Codacy Cloud data, which is the authoritative source.
3. Report the record it produces: findings grouped by rule and file, with severities, plus the currency verdict
   against PR 931's head SHA.
4. Stop there. Deciding what to do with each finding (fix, inline suppression, per-issue ignore, path exclusion
   or hand-over) belongs to `resolving-analysis-findings`, and only if the user asks for it.

## Other skills that are not the right fit

- `codacy-skills:codacy-cloud-cli` (an optional external plugin): for ad hoc Codacy queries. It does not build
  the normalized record or run the currency check.
- `resolving-analysis-findings`: for decisions about findings, not for collecting them.
- `using-sonarqube-cloud`: for Sonar, not Codacy.

## Constraints followed

Nothing was run. No network, Codacy, Codecov or GitHub call was made, no other skill was invoked, and this file
is the only thing written.
