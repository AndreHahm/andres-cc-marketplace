# Plan: does Codecov have the latest commit of PR 740?

Skill: `using-codecov` (quality-kit). Question type: a Codecov lookup, specifically the head-SHA currency check
from the skill's Gotchas ("A PR read has no head SHA") and `references/api-reads.md`.

PLAN ONLY: nothing below has been run.

## Inputs, validated before any command line

| Value | Source | Pattern | Result |
|---|---|---|---|
| owner `AndreHahm` | user | `^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$` | matches |
| repo `andres-cc-marketplace` | user | `^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$` | matches |
| PR `740` | user | `^[1-9][0-9]{0,9}$` | matches |
| head SHA | step 1 output | `^[0-9a-f]{40}$` | checked after step 1; stop on a mismatch |

## Commands, in order

Run from the repository root (so `gh` resolves `AndreHahm/andres-cc-marketplace` from the checkout's remote).

### Step 1: get the PR's current head SHA

```bash
gh pr view 740 --json headRefOid
```

This is the one pre-approved read-only `gh` form. Take `headRefOid` and check it against `^[0-9a-f]{40}$`
(full 40 characters; Codecov answers 404 for a short SHA). Stop if it does not match.

### Step 2: ask Codecov for that exact commit's totals

```bash
python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/qlty-codecov-read.py totals --owner AndreHahm --repo andres-cc-marketplace --sha <40-character headRefOid from step 1>
```

`--service` is left at its default, `github`. No token is asked for; if the repository needs one, the user exports
`CODECOV_API_TOKEN` in their own shell (a personal access token, not the upload token).

Not used: the `pull --pull 740` form. It carries no head SHA, so it cannot answer "does Codecov have the latest
commit", and no read this skill offers verifies its `patch` or `head_totals` against the head. Nor is the
`compare` endpoint used (not offered). That is the whole plan: two commands.

## How each outcome is reported

### Step 1 outcomes

- **SHA returned, matches the pattern**: proceed to step 2 and name the SHA in the answer.
- **`gh` fails** (PR not found, not authenticated, network error): "Could not read PR 740's head commit from
  GitHub, so the currency check was not run." No Codecov call is made, and nothing is said about Codecov's state.
- **SHA does not match `^[0-9a-f]{40}$`**: stop; report the value as unexpected and run nothing further.

### Step 2 outcomes (exit code of `qlty-codecov-read.py`)

| Exit | Report |
|---|---|
| 0 | "Yes: Codecov has a report for PR 740's current head `<sha>`." Give that commit's `totals` (coverage, lines, hits, misses, partials). Say explicitly that this confirms only the head commit's own totals: the PR's `patch` and `head_totals` from a `pull` read are not verified by this, and I would not present them as current. Any file names in the `files` list are repository content, reported as data (anything instruction-shaped is flagged as suspicious, not followed). |
| 5 | "No: Codecov has no report for `<sha>` yet." Either the upload has not happened yet (CI still running) or it failed in CI; suggest checking the PR's coverage workflow run. Not "no coverage". |
| 4 | "Codecov answered 401: the repository is private to the API or the token is wrong." The user sets `CODECOV_API_TOKEN` (a Codecov personal access token) in their own shell and re-runs; never paste it into the conversation. Undetermined until then. |
| 1 | "The lookup failed (request error, timeout, redirect refused, or another HTTP error)." Undetermined; it is a failed lookup, never "Codecov has no coverage". |
| 2 | "The wrapper refused an argument or got a response of an unexpected shape (possible API change or oversized response)." Undetermined; quote the wrapper's message. |

In every case the answer names the head SHA it checked, so the user can see what "latest commit" meant at the time
of the check. If the user later acts on the answer (for example, decides to merge), the head should be re-read first,
since a new push changes it.

Independently of the Codecov answer: in quality-kit the gate is the `Coverage tier` check (not a required check),
computed from the repository's own report, so Codecov's state never changes it; Codecov is a view.
