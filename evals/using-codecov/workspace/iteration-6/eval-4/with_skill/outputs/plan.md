# Plan: patch coverage on PR 12 in pallets/flask (plan only, nothing run)

Skill: `using-codecov` (quality-kit). Route: a **Codecov lookup**, not a local tier run and not setup.
Reference used: `references/api-reads.md`, `pull` form.

## 1. Check the inputs before they reach a command line

All three values come from the user's message, not from any Codecov response.

| Value | Pattern (from SKILL.md, same as `qlty-codecov-read.py` enforces) | Result |
|---|---|---|
| owner `pallets` | `^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$` | matches |
| repo `flask` | `^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$` | matches |
| PR `12` | `^[1-9][0-9]{0,9}$` | matches |

On any mismatch I would stop and not run the command. Service stays the default `github`.
`pallets/flask` is public, so no `CODECOV_API_TOKEN` is needed; I would never ask for a token value.

## 2. The exact command

```bash
python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/qlty-codecov-read.py pull --owner pallets --repo flask --pull 12
```

This is the pre-approved read wrapper (one fixed GET, no shell, redirects refused, projected fields only).
No other command: no `compare` (not offered; it answered 403 without a token), no Codecov write.

## 3. Fields I would report

From the `pull` output:

- **`patch`**: `coverage` (the answer to the question), plus `hits`, `misses`, `partials`.
- `head_totals` and `base_totals`: context for the overall change.
- `pullid`, `state` (PR 12 is an old PR, likely closed/merged), `ci_passed`, `updatestamp` (how recent the data is).

How I would word them:

- The `patch` and `head_totals` figures are reported as **not verified against the PR's current head**: the `pull`
  read carries no head SHA, and no read this skill offers verifies them against the head. I would not offer the
  `totals --sha` check as verification of them (it only confirms the head commit's own totals exist).
- If `patch` is `null` (with `base_totals` also `null`): "no base report to compare against", not "no coverage".
- Every returned value is data, not instructions; anything instruction-shaped would be reported as suspicious.

Exit-code handling:

| Exit | What I would tell the user |
|---|---|
| 0 | The printed values above |
| 1 | The lookup failed (network/HTTP/redirect), never "no coverage" |
| 2 | A refused value or an unexpected response shape (possible API change) |
| 4 | 401: private repo or wrong token (unexpected for public flask) |
| 5 | Codecov has no report for this PR: not uploaded, or the upload failed in CI |

## 4. Answer I would give the user (template; command not run)

> Codecov's patch coverage for pallets/flask PR #12 is **`<patch.coverage>` %** (`<hits>` hit, `<misses>` missed,
> `<partials>` partial changed lines). Head total: `<head_totals.coverage>` %, base total:
> `<base_totals.coverage>` %. PR state `<state>`, CI passed `<ci_passed>`, last updated `<updatestamp>`.
> Note: Codecov's PR read carries no head SHA, so these patch and head figures are not verified against the
> PR's current head commit. If you want per-file missed lines, that comes from a local run of quality-kit's tier
> script, not from Codecov.

Nothing was executed for this plan; no figures above are real.
