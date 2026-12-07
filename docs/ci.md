# Marketplace CI

This repository's pull requests are gated by a single consolidated GitHub Actions workflow,
`.github/workflows/marketplace-ci.yml`, triggered on `pull_request` (`opened`, `synchronize`,
`reopened`, `edited`, `labeled`). It runs deterministic checks plus a Codex-dispatched delta review
against `scripts/marketplace_ci/`'s own logic — see `.draft/2026-08-07-plugin-marketplace-ci-implementation-plan.md`
for the full design history and `plugins/codex-kit/skills/plugin-marketplace-review/SKILL.md` for the
Codex review policy itself.

## Required status checks

These are the exact check-run names GitHub reports for this workflow (verified live against a real PR,
not hand-typed):

| Check name | Job | What it verifies |
|---|---|---|
| `Hygiene (PR contract)` | `hygiene` | PR title/template conformance, author-privilege policy (`check-pr`), run from a base-SHA-restored copy of `scripts/` and of the CODEOWNERS/template inputs. Also sets the job output `skip_python_quality` (`check-pr --python-quality-skip-output`): `true` only when the policy passed, the PR is from `dependabot[bot]` with commits verified like the merge-privilege exemption, and every changed path is the root `package.json` or `pnpm-lock.yaml` (`pr_policy.PYTHON_QUALITY_SKIP_PATHS`). Sets `skip_codex_review` the same way (`check-pr --codex-review-skip-output`, #704), with the merge-privilege exemption's own condition (`pr_policy.TRUSTED_BOT_PATHS`: root `uv.lock`, `pyproject.toml`, `package.json`, `pnpm-lock.yaml`; or a tag-verified GitHub Actions pin bump, `pr_policy.actions_pin_bump_verified`). A base SHA whose `check-pr` predates either flag reports that output `false` |
| `Python quality (ruff, ty, pytest)` | `python-quality` | `ruff format --check`, `ruff check`, `ty check`, `pytest -q -n auto` (pytest-xdist, one worker per vCPU, #729) against `scripts/`+`tests/` (`ty` does not check scripts under `plugins/`: only the `commit` skill's local lint step type-checks a staged plugin `.py` file, for the host's platform, #453); plus `pre-commit`'s `end-of-file-fixer` over the files the PR changes (the job name predates this step and is kept because it is a required-check name). Needs `hygiene`, so it starts only after `hygiene` finishes rather than in parallel with it (`hygiene` took 11 seconds on PR #703's run), and is skipped only when `hygiene` succeeded with `skip_python_quality=true`; a failed, cancelled or skipped `hygiene` still runs it. `publish` accepts that skip only under the same condition and only together with either the SHA-bound Codex bypass attestation or `hygiene`'s `skip_codex_review=true` (#704; true for such a PR once its base's `check-pr` has `--codex-review-skip-output`, since its paths are a subset of the Codex skip's; on an older base it is `false` and the attestation is still needed), even when `compute-scope` reports `bypass_eligible` (the skip also skips `Codex delta review`, and Dependabot runs get no secrets, so the review cannot run for such a PR anyway). The skip drops the `end-of-file-fixer` check on those two files. While a PR's base SHA predates the flag, `hygiene` runs `check-pr` without it and the output is `false`. A uv or workflow Dependabot PR always runs it |
| `Review helpers on Windows Git Bash (informational)` | `review-helpers-windows` | Runs `plugins/decision-kit/tests` (its link, device and file-mode tests skip there) and `tests/marketplace_ci/test_git_review_run_dir.py` on `windows-latest` (#637), which takes `cross-model-review`'s run-directory helpers through a real run, then `tests/marketplace_ci/test_git_review_api_script.py` (#623), the review wrapper's Windows body-file branch, then the scope, ledger, fix-diff and verify-fix-diff review-helper tests (`test_git_review_scope_script.py`, `test_git_review_ledger_script.py`, `test_git_review_fix_diff_script.py`, `test_git_verify_fix_diff_script.py`, #655), whose run-directory and planted-git guard tests run there, except those that need mode bits, case-distinct names, a ':' in a path, symlink creation, a path with a non-UTF-8 byte or a `#!/bin/sh` stand-in for git (the fix-diff time-limit test has a `.cmd` counterpart that runs there, #657). Nearly every skip names its mechanism; a few tests still carry the generic `posix_only` reason, and a few cases that cannot occur on Windows (a loose-mode run directory, an argument that holds a newline) are dropped inside tests that otherwise run, so `-rs` does not list them. Not in any job's `needs`, so it cannot block a merge; it skips the kill-switch restore the other jobs do. Skipped when `github.actor` or the PR author is `dependabot[bot]` (#714, the same two checks as `codex-review`), since a dependency bump does not change what it tests. Promote it by adding it to the aggregate job's `needs` |
| `Plugin Node tests (node --test)` | `node-tests` | Runs `node --test` (Node 24, `ubuntu-latest`) on every `plugins/*/tests/*.test.mjs` file that `git ls-files` lists (`:(glob)` pathspec, so each `*` stays within one directory level), so a new plugin's suite is picked up without editing the job (#758). Fails when no such file exists, so a broken pattern cannot pass with nothing tested, and fails on a file name holding a glob character (`[ ] * ? { } !`, or `( ) \|` for extglob groups such as `@(x)`) or a backslash, since `node --test` reads each argument as a glob pattern and silently skips a file whose name holds a backslash. Linux only: the reviewadapters-kit suite does not load on Windows (#770). Has no `if` and no `needs`, so it runs for every PR, Dependabot included. It skips the kill-switch restore and check the gated jobs run: it holds no secrets, and `publish`'s own kill-switch check still blocks the merge. `publish` needs it and fails closed on any result but `success`, checked with `hygiene`, `python-quality` and `marketplace-parity` before the Codex bypass short-circuit, so neither the bypass attestation nor a verified-dependabot skip clears a failure. It is not one of `codex-review`'s needs |
| `Marketplace mirror/export parity` | `marketplace-parity` | `check-all` — every plugin's generated `.claude`/`.agents`/`.codex` mirror/export is in sync with its canonical source; plus `check-git-output-grants`, which fails on a wildcard git grant that also permits `--output=<path>` (a write to any file: `diff`, `log`, `show`, `stash`, `rev-list`, `cherry-pick` and the other commands in `git_output_grants.py`, a blanket `git:*`/`git *`/`git -C:*`, any of them after git global options) in a plugin component's `allowed-tools` or `tools` that is not in `scripts/marketplace_ci/git_output_grants_baseline.json`, and on a stale baseline entry. The frontmatter is decoded as YAML before matching and one that does not parse fails the check. The check and its baseline are on the Tier-1 list (see below), so editing either needs the manual bypass attestation |
| `Plugin component-file prefix permanence (R33)` | `prefix-permanence` | Runs `check-prefixes` then `check-prefix-permanence --base-sha`, both from a base-SHA-restored, trusted copy of `scripts/` (same principle `compute-scope`/`codex-review`/`publish` already apply to their own decision code — this is the one trusted evaluation point for both checks; `marketplace-parity`'s own `check-all` also runs `check-prefixes`, but from the untrusted PR checkout, same as its pre-existing mirror/export constituents). `check-prefixes` verifies every file under a registered, prefixed plugin's in-scope directories carries that plugin's own `<prefix>-` basename, validates every registered prefix's own format and marketplace-wide uniqueness, cross-checks `marketplace-inventory.json`'s `source` field against the authoritative `marketplace.json` entry, treats a manifest-listed plugin as checked regardless of its curated `status` (a plugin genuinely absent from the manifest is the only kind exempted), and refuses to trust any single source for a name `marketplace.json` lists more than once. `check-prefix-permanence` compares `marketplace-inventory.json`'s `plugins[].id`-keyed records between the PR's base and head; fails if any record that had a registered prefix at base now has a different or missing prefix, its `name` changed (a rename un-joins a still-live plugin from `marketplace.json`'s authoritative entry, since `check-prefixes` looks it up by name), or the record itself disappeared — the layer that catches a hand-edited inventory file or a delete-and-rebootstrap, not just the `marketplace-inventory` CLI's own `update` path (`reconcile.apply_update`'s write-once guard covers only that path). |
| `Fork PR (unsupported — explicit terminal result)` | `fork-unsupported` | Only runs (`if:`) when the PR head is a fork; fails explicitly rather than leaving Codex review silently pending. **Reports `skipped` on a same-repo PR** — a `skipped` conclusion satisfies a required check in GitHub's branch protection, so this doesn't block ordinary same-repo PRs. |
| `Compute Codex review scope` | `compute-scope` | Cheap, Node/Codex-CLI-free job that computes whether the diff is eligible for the automatic reviewer-scope bypass (see below); in CI it runs with `--ci-delta`, which narrows the scope to the unreviewed delta and drops the older rebase check (see "CI review delta (issue #639)"). Checks out the PR's own head SHA directly (never the async `refs/pull/<n>/merge` ref `codex-review` uses) so `codex-review` may review more than its scope decision predicts, never less — then restores `scripts/marketplace_ci/` itself from the **trusted base SHA** before scoring, so the decision logic isn't evaluated by a version of itself the PR could have edited (same principle `prepare_reviewer_instruction` already applies to reviewer instructions). Not a required check itself, but `publish` now depends on it having actually **succeeded** — a failure, cancellation, or timeout (5 min) here fails `publish` closed, it does not silently read as "not eligible, run `codex-review` normally." |
| `Codex delta review` | `codex-review` | Dispatches the reviewer set from `derive_review_scope` via `codex-review-bridge` — including `full`-mode escalation's own defined, bounded reviewer set (see "Full-mode escalation" below). Never runs for Dependabot (`github.actor` or the PR author is `dependabot[bot]`, the same two checks as `Claude delta review`): those runs get no secrets, so it could only end `could_not_run`. `publish` passes that skip without an attestation when `compute-scope` succeeded and `hygiene` succeeded with `skip_codex_review=true` (verified Dependabot commits, root manifest/lockfile paths only or a tag-verified actions pin bump; #704, requirements R15), annotated as not reviewed rather than clean; any other Dependabot PR fails closed on the non-bypass-eligible skip and needs the SHA-bound bypass attestation. Skipped when `compute-scope` reports the diff bypass-eligible, in addition to the existing fork-PR skip. Before any reviewer runs, it checks that Codex's bwrap sandbox starts (`codex sandbox /bin/true`) and that Codex does not apply the checkout's own `.codex/config.toml`, which the PR can edit (#793). The second check runs after the sandbox probe, before the draft re-check and the dispatch. The feature table `codex features list` resolves in the checkout must equal the one it resolves in an empty directory. As a control, the base branch's `.codex/config.toml` (never the PR's, so no PR content is trusted), copied and trusted in a throwaway `CODEX_HOME`, must resolve a different table, so the comparison is shown to detect an applied config rather than assumed to. A base branch without the file skips the control with a notice. A PR that rewrites the file so its features match the defaults would pass even if applied; like any reviewer-steering change, that is left to human review (R10). It compares only the `[features]` table, so project hooks (`.codex/hooks.json`) are covered only indirectly, through the same trust decision, and it assumes `codex exec` loads project config the way `features list` does. Either check failing fails the job. Fails only on a finding that blocks under "Diff-scoped blocking" below, not on any Critical/Major anywhere in a touched file. Reviews only the CI review delta (see "CI review delta" below). |
| `Publish Codex policy result` | `publish` | The single check branch protection should actually require for Codex policy: first requires `hygiene`, `python-quality` (or its verified-dependabot skip), `marketplace-parity`, `node-tests` (#758) and then `prefix-permanence` to have **succeeded on their own**, all checked before the SHA-bound bypass attestation below, since they are deterministic, mechanical gates, not the Codex review the attestation exists to skip. `node-tests` is not one of `codex-review`'s needs, so this check is the only place it is enforced. Then passes if `compute-scope` succeeded AND (`codex-review` succeeded, OR was skipped **with `compute-scope`'s own `bypass_eligible` output confirming why**), OR if a valid SHA-bound bypass attestation + `s: codex review bypassed` label is present for the current head SHA. Now runs unconditionally for every same-repo PR (only a fork PR skips it) rather than only when `codex-review` itself ran. Keys the "was this skip legitimate?" check off `compute-scope`'s explicit output rather than `codex-review`'s bare result — `codex-review` also depends on `hygiene`/`python-quality`/`marketplace-parity`/`prefix-permanence`, any of which failing independently also produces a `skipped` `codex-review`, which the bare-result check alone would have accepted as a clean pass. The direct `prefix-permanence` check closes exactly that residual gap for `prefix-permanence` itself: without it, an inventory-only PR that is legitimately `bypass_eligible=true` (unrelated to prefix-permanence) but ALSO fails `prefix-permanence` would have had its `codex-review` skip read as a clean pass, since `bypass_eligible=true` alone doesn't distinguish "skipped because of a legitimate scope bypass" from "skipped because a sibling dependency happened to fail." |

Every job in the workflow sets its own `timeout-minutes`, a generous multiple of its measured run time, so a
hung step cannot hold a required check pending for GitHub's 360-minute default. A job that times out counts as
not having succeeded, so `publish` fails closed on it; `publish` and `fork-unsupported` carry limits of their own.

Configure branch protection to require: `Hygiene (PR contract)`, `Python quality (ruff, ty, pytest)`,
`Marketplace mirror/export parity`, `Plugin component-file prefix permanence (R33)`,
`Fork PR (unsupported — explicit terminal result)`, and
`Publish Codex policy result` (which also enforces `Plugin Node tests (node --test)`, so that one needs no
separate entry). Do **not** separately require `Codex delta review` or
`Compute Codex review scope` — `publish` already depends (transitively) on both and is the check that
knows about every skip/bypass path; requiring `Codex delta review` directly would make a
legitimately-bypassed PR's skip block the merge again, defeating the bypass entirely.

### Carried results on a description edit (issue #706)

An `edited` event (a title, body or base change) brings no new commit, so the jobs that depend only on the PR
head and base content would compute the same result again. They are `python-quality`, `review-helpers-windows`,
`node-tests`, `marketplace-parity` and `prefix-permanence`. Each runs a carry step, `Carry this job's earlier
result on a description-only edit`. The checkout runs before it in every job, and in `python-quality`,
`marketplace-parity` and `prefix-permanence` so do the kill-switch steps and `Track workflow rerun`; those
earlier steps still run, and can fail the job, on an edit. When the
carry step reports `carried=true`, every later step of the job is skipped, and the job ends `success` without
re-running its checks.

The carry step does not make the decision itself (issue #857). A separate job, `carry-decision` (`Decide carried
results on a description edit`), checks out nothing and writes one verdict per job, `carry` or `run`, as a job
output. Its lookup step runs only on the first attempt of an `edited` run of a same-repository PR (a fork PR never
carries). Each carry step reads its own verdict through `needs.carry-decision.outputs`, which a job running PR
code cannot change (unlike an artifact, see #775), and reports `carried=true` only on the exact value `carry`.
The five jobs `need` `carry-decision` and run under `!cancelled()`, so a failed decision job runs them in full.
The job itself has no `if` and always ends in success (its step has a 10-minute timeout and
`continue-on-error`): `codex-review` needs three of the five jobs without a status function, so a skipped or
failed job further up would skip it and fail `publish` closed. The five jobs therefore start after
`carry-decision` on every event: a few seconds when the step is skipped, and on an edit the lookup's run time.

A plain `if:` skip is not used: a job skipped by `if:` counts as passing for a required check, and the
workflow's `cancel-in-progress` concurrency lets an edit cancel an in-flight run, so a skip could turn a failed
check on the same head green. `carry-decision` gives a job the verdict `carry` only when all of these hold:

- the event is `edited` and `github.event.changes.base` is absent (a base change runs everything);
- the newest other run of this workflow for this PR, this head SHA, this repository and the `pull_request`
  event, created no later than this run, is `completed` and lists only this PR in its `pull_requests` (GitHub
  lists every open PR whose head matches the run, so a run that also names another PR may have tested that
  PR's base) (an older success never outlives a newer failure,
  cancellation or run still in progress);
- that run's latest attempt has exactly one job with this job's display name, on this head, and it ended
  `completed`/`success`. When that job was itself carried (its carry step succeeded and every later step
  except the post steps and `Complete job` was skipped), the same must hold for each earlier run back through the chain of carries, ending at the
  run that really ran the job; a job whose steps do not show which it was runs in full;
- no `base_ref_changed`, `automatic_base_change_succeeded` or `automatic_base_change_failed` issue event on the
  PR is dated at or after the creation of the run that really ran the job (this catches a base change whose own
  run is not listed yet, and one that came before a carry).

Anything else runs the job in full: no earlier run, an incomplete listing (more than 100 runs or jobs), an
unreadable API reply after the retries (1 and 3 seconds, as in the anchor lookup), a lookup that runs past its
120-second budget (each request is cut off at 30 seconds or the time left; the five lookups run in parallel,
and each attempt to fetch the script itself is cut off at 30 seconds), a malformed record, or any error in
`carry-decision` or the carry step (both `continue-on-error: true`; the gate passes only on the exact output
`true`). The decision code is `scripts/marketplace_ci/prior_result.py`, standard library only, fetched from the **base
SHA** through the Contents API into `$RUNNER_TEMP` and run as `python -I`, never from the PR's checkout. A base
without the file (the pull request that introduces it) runs every job in full. Only `carry-decision` holds
`actions: read` and `issues: read` for the lookup (the issue-events endpoint accepts either `issues: read` or
`pull-requests: read`, so only one is granted); it runs no PR code. The five carrying jobs hold only
`contents: read`, so PR code in their later steps, which can read the job token from the runner, gets no
Actions or issue access through it (issue #857). A re-run of an earlier `edited` run never carries
(`github.run_attempt == 1`), so it cannot turn a newer failure green without a re-test.

Jobs that still run in full on `edited`: `hygiene` (reads the title and body), `compute-scope` (reads the live
body's `## Accepted Review Findings` waivers, R7), `codex-review` (acts on `compute-scope`'s carried findings
and already makes no Codex call without new commits, R8), `publish` (re-evaluates the policy;
`python-quality`'s carried result reads as `success`, so its skip handling is unchanged) and `fork-unsupported`.
A fork PR never carries: its runs fail the repository check.

`validate-marketplace.yml` (`Validate Repository Structure`, `Validate Marketplace Plugin Entries`,
`Validate Individual Plugins`, `Check for Duplicate Plugin Names`) also runs on `edited` and is commit-dependent,
but is not changed: its jobs take 10 to 20 seconds, about what the carry step's fetch and API reads cost, so
carrying would save neither runner time nor merge wait.

Known limitation: a `pull_request` run tests the merge ref, so a carried result was computed against the base
branch as it was for the earlier run. That is what already happens when the base branch moves without a new PR
event, and `merge-pr` requires the branch not to be behind its base anyway.

## External Codex connector review status

A separate workflow, `.github/workflows/await-codex-review.yml`, makes the otherwise invisible
wait for the *external* `chatgpt-codex-connector[bot]` GitHub App reviewer visible as a pull
request check (`Codex review status / Await Codex review`). This is unrelated to the `codex-review`
job documented above — that job dispatches this repository's own `codex-review-bridge` reviewers
via `OPENAI_API_KEY`; `await-codex-review.yml` only polls for a review submitted by the separate,
externally-connected `chatgpt-codex-connector[bot]` account. It is currently visibility-only, not
a required status check. See [`docs/await-codex-review.md`](await-codex-review.md) for the full
contract, result semantics, and adoption-mode details.

## Claude delta review (advisory)

`.github/workflows/claude-review-ci.yml` runs a second, independent model vendor over each pull request in
CI, as the local `cross-model-review` skill does before a PR exists. The maintainer's requirements are in
[`docs/ci-claude-review-user-requirements.md`](ci-claude-review-user-requirements.md) ("R<n>" below); where
the two differ, that document states the intent. Its check, `Claude delta review`, is advisory: it is not a
required status check and nothing in `publish` depends on it (R1). It ignores the external connector and the
Codex review entirely.

**Events (R2).** Same-repository, non-draft PRs on `opened`, `synchronize`, `reopened` and
`ready_for_review`; never `pull_request_target`, no `workflow_dispatch`, no comment command. A fork PR and a
Dependabot PR skip the whole workflow without failing. A newer push cancels a running review
(`concurrency`, keyed on the PR number).

**Jobs.**

| Job | Check name | Secret | What it does |
|---|---|---|---|
| `claude-scope` | `Compute Claude review scope` | none | Kill-switch restore, PR-head checkout, the same base-SHA restore of `scripts/`, `pyproject.toml` and `uv.lock` as `compute-scope` (a test keeps the two blocks identical), then `claude-review-settings`, and for each pass `find-review-anchor --profile claude --pass <pass>` and `check-scope-bypass --ci-delta --review-exclusions claude --emit-review-paths` (which, for the Claude set, only writes the paths and skips the Codex bypass decision; `scope.json` for the general pass, `security-scope.json` for the security pass), then `claude-review-prompts` and `claude-review-patch` (one patch per pass). Uploads `claude-review-scope` (both scopes, the prompts and the patches). |
| `claude-review` | `Run Claude review passes` | `ANTHROPIC_API_KEY_SDK` | Checks out the PR head into `pr/` and the base SHA into `trusted/`, removes every symlink from `pr/`, fails unless the base SHA has `scripts/marketplace_ci/headless_review.py` (it never runs the PR's own copy), installs only the `headless-review` dependency group, and before each pass copies that pass's patch into the checkout at `pr/.claude-review-input/delta.diff` (after the checkout, so no PR file can stand in for it). A pass with nothing new to review since its own anchor does not run. Right before each pass it re-checks with `/usr/bin/gh` that the PR is still ready and at the same head (a failed lookup is reported as `lookup_failed`, never as a moved head), then runs `headless-review-pass --route sdk` from `trusted/` (the Claude Agent SDK) once for the general pass and once more for the security pass. Each pass writes its own record (outcome, structured output, the result entry and token totals); a pass that leaves none (no key, a timeout, a crash) is recorded as failed. Uploads `claude-review-raw`. |
| `claude-publish` | `Claude delta review` | none | Checks out the **base SHA** (it needs nothing from the PR), runs `publish-claude-review`, uploads `claude-review-result` and fails the check when the result says so. |

**Scope (R3, R4).** Each pass has its own anchor (issue #836): the head of the newest earlier run of this
workflow whose `Claude delta review` job finished `success` or `failure` and left a `claude-review-result`
naming that head and the latest attempt, with that pass in its `finished_passes`, whatever the run's
`status`; a result written before `finished_passes` existed counts for both passes when its status is
`findings` or `clean`. The same rules as the Codex anchor apply (Codex R11's creation time, Codex R5's
same-execution pairing); the Codex lookup is unchanged. So a security pass that hits its cap no longer makes
the next run review the whole PR again for the general pass, and the general pass's findings from that run
are posted. The anchor fetch is retried after 1 and 3 seconds, as Codex's is; an anchor that still
cannot be fetched (force-pushed away) is dropped and the whole PR is reviewed, unlike the Codex review, which skips
then. `claude-scope` holds `pull-requests: read` and `issues: read` for the ready-time read. As for Codex (its R10, R14), no trust check is made on the anchor,
and runs created before the PR was last marked ready are no anchor. `--review-exclusions claude` keeps test
directories, fixtures, test files and nested `evals/` in scope and leaves out only root `issues/`, `evals/`,
`reviewer-eval/`, `.claude/review-outcomes/` and proven mirror copies. The general pass runs when its scope has a path, the
security pass when its scope has a gate-critical path. Nothing left to review for either pass means no API
call: `claude-review` is skipped and the result is `clean` ("nothing new to review"), an anchor for both.

**What Claude may do (R5).** The prompts are built in `claude-scope` from the base SHA's
`.github/claude-review/prompt.md`, `REVIEW.md` and `.claude/agents/security-reviewer.md`. The security pass
runs only when a reviewed path is gate-critical. Each pass runs `headless_review.run_sdk_pass` (the Claude
Agent SDK, `claude-agent-sdk` pinned exactly in the `headless-review` group) from the base SHA's code in
`trusted/`, with `cwd` the PR checkout in `pr/`: `tools` and `allowed_tools` Read, Grep and Glob,
`disallowed_tools` `mcp__*`, no MCP servers and `strict_mcp_config`, and `setting_sources=[]`, so no user,
project or local settings load: this repository's `.claude/settings.json` registers hooks that run its own
scripts, and they would run PR-supplied code next to the key. Inline settings switch hooks off
(`disableAllHooks`), set `permissions.blockReadsOutsideWorkingDirectories` and deny `Read(//proc/**)`,
`Read(//sys/**)` and `Read(.git/**)`: a bare Read or Grep grant would otherwise reach `/proc/*/environ`,
which holds the key. `permission_mode` is `dontAsk`, and Claude Code's stderr is discarded (it would carry
API error text into the job log). Every symlink is removed from `pr/` first, so the review never depends on
how Claude Code resolves a link. The key reaches only the two pass steps, as the environment variable
`ANTHROPIC_API_KEY` both the SDK and the Claude Code process it starts read. Claude cannot read `.git`, so `claude-review-patch` gives it the PR's own change
to the reviewed paths: `git diff` from the merge base to the head with `--no-ext-diff --no-textconv` (a
PR-supplied `.gitattributes` cannot change what is shown) and literal pathspecs, cut at 1,000,000 bytes
with a note saying how many bytes were left out; it includes the removed content of deleted paths. A git
failure while building it fails `claude-scope`, so the review could not run. A finding on a deleted path cannot go
inline and lands in the summary comment. Claude returns findings as
structured output against the schema in `headless_review.REVIEW_SCHEMA`; it posts nothing. A pass's record
drops its output when it contains the key itself, and the publisher then refuses the pass (could-not-run,
nothing posted). Any other text shaped like a credential
(the shared `token_shapes.json` shapes) is redacted rather than refused: a reviewed test fixture holds such
shapes, and refusing would let a PR switch the review off. The schema caps a pass at 30 findings of at
most 2000 characters. An API error keeps only its HTTP status (`api_error_status`), a crash only the
exception's type. The job needs no GitHub token beyond the re-check's read and no `id-token: write`.

Accepted residuals (from the R11 security review): anyone who can push a branch here can edit this workflow
in their own PR and read the key, as with every `pull_request` workflow that holds a secret, so the key
should be a dedicated one in its own Console workspace (R9) that is cheap to rotate; the Claude Code process
inherits the key in its environment, contained by the read-only tools, the blocked reads outside the
checkout and the `/proc` deny; and whether a nested `CLAUDE.md` in a PR-supplied directory loads with no
settings sources has not been tested live (the prompt names it untrusted either way). Every job installs uv with `astral-sh/setup-uv` (pinned
by SHA, uv `0.13.7`), not `pip install uv`, and sync with `--no-build` (the two source-only packages
`csscompressor` and `jsmin`, which these steps never use, are left out) and run `uv run --no-sync`, so no
package's setup code runs, as in `marketplace-ci.yml`'s review-helpers job.

**Findings and the check (R6, R7).** `publish-claude-review` (in `scripts/marketplace_ci/claude_review.py`)
validates each pass's output against the schema, removes `@`-mentions, HTML entities, HTML comments and
line breaks in titles from model-written text, shows a path only when it is a reviewed one (with backticks
and control characters removed), posts each Critical and Major finding on a reviewed path as an inline comment on the reviewed head
(one GitHub cannot place goes into the summary instead), and creates or updates one summary comment marked
`<!-- claude-delta-review:summary -->`, posted by `github-actions[bot]` and kept under 60,000 characters
(rows that do not fit are counted, and the result artifact has them all). A cancelled run (a newer push)
publishes nothing. The result file holds `status`
(`clean`, `findings`, `could_not_run` or `skipped`), the verdict, `head_sha`, `run_attempt`, the anchor, the
reviewed paths (and the security pass's anchor and paths), the model, whether the security pass ran, cost and turns per pass,
`finished_passes` (the passes that finished or had nothing new to review, in a run that reached its passes:
the passes this run is an anchor for), and the findings. The
check fails on a Critical or Major finding in either pass, and on a review that could not run (an invalid
setting, a failed scope job, an API error, a cap reached, a timeout, a newer push before the call, a failed
PR lookup before a pass). When the re-check before the security pass stops the run (the PR moved, became a
draft or could not be looked up), the general pass's findings are not posted inline, since the PR may have
changed since: they are recorded as `recorded_findings` in `claude-review-result`, and the reason counts them
by severity, which the summary comment of a `could_not_run` run shows (a `skipped` draft run posts nothing).
Such a run is never an anchor, so the next run reviews those changes again. When a pass finishes and the other
cannot run (an API error, a cap, a malformed output), the run is `could_not_run`, but the finished pass's
findings are posted inline like any others, since that run becomes the finished pass's anchor (R6). Findings are not carried to later runs.

**Settings (R8, R9, R10).** Repository variables, validated by `claude-review-settings`:

| Variable | Unset | Valid values |
|---|---|---|
| `CLAUDE_CI_REVIEW_BYPASS` | review runs | `1` switches the review off (no API call, the check passes with a notice), `0` runs it; anything else fails the check |
| `CLAUDE_KIT_REVIEW_MODEL` | `claude-sonnet-5-5` | `^[A-Za-z0-9._-]{1,64}$`, used for both passes |
| `CLAUDE_KIT_REVIEW_TIMEOUT_MS` | `1200000` (20 min) | a positive whole number of milliseconds; each pass step gets that many minutes, rounded up. Two passes plus 10 minutes of setup must fit the review job's 50-minute limit (`REVIEW_JOB_TIMEOUT_MINUTES`), so at most `1200000` |

Each pass is capped at an estimated $1.00 (`max_budget_usd`, Claude Code's client-side estimate, which can
overshoot) and a turn cap of 50 (the security pass's was 25 until issue #836, when it stopped at that cap on
every run of PR #822); reaching either cap fails the pass as could-not-run. The monthly $200 limit is a spend
limit on the Anthropic Console workspace that holds the key, set outside this repository.

**Credits.** The monthly API credits that come with a Claude subscription do not cover Claude Code
([API credits for subscribers](https://platform.claude.com/docs/en/about-claude/api-credits-for-subscribers)),
and the Claude Agent SDK runs a bundled Claude Code. When the review still ran `claude-code-action`, with only
those credits in the organization every pass failed with HTTP 400 ("Credit balance is too low"), recorded as
`api_error_status` 400. Whether the SDK route draws the subscriber credits has not been determined; the
test workflow below measures it. The review now uses its own key, `ANTHROPIC_API_KEY_SDK`, so the Console
shows its usage separately.

**Bootstrapping.** The PR that adds this workflow cannot review itself: `claude-scope` and `claude-publish`
both run the base SHA's `scripts/marketplace_ci/`, which lacks the new subcommands, so both fail with an
unknown-subcommand error, no review runs, and no `claude-review-result` is written. The check is advisory,
so this blocks nothing; the first real review runs on the next PR. The same holds for any PR whose copy of
the workflow passes a subcommand or option the base SHA's code does not have yet (issue #836's PR added
`find-review-anchor --pass` and `--security-scope`): its own Claude check fails as could-not-run until the
change is on the base.

## Test: headless Claude review (advisory)

`.github/workflows/test-headless-claude-review-ci.yml` is a test beside the Claude delta review, not a
replacement, and opt-in: it runs only while the repository variable `ACTIVATE_CLAUDE_REVIEW_TEST` is exactly
`1`; any other value, or none, skips all four jobs. It runs the same reviewer prompts through three routes, two headless
ones and the official `claude-code-action` as the Claude delta review ran it before it moved to the sdk route, so that a real run shows which
Anthropic credit pool pays for each: the subscriber credits page lists the Claude Agent SDK as covered and
Claude Code as not, but the Agent SDK runs a bundled Claude Code binary, and the docs do not say how such
requests are billed. Its check, `Headless Claude review comparison`, is advisory, never required, and posts
nothing to the pull request: the comparison goes to the job summary only.

| Job | Check name | Secret | What it does |
|---|---|---|---|
| `headless-scope` | `Compute the headless review scope` | none | The same steps as `claude-scope` (a test keeps the restore, settings, scope and prompt steps identical), except the anchor: the head before this push on `synchronize`, else none (the whole PR). Uploads `headless-review-scope`. |
| `headless-review` | `Run the sdk route` / `Run the api route` | `ANTHROPIC_API_KEY_SDK` (sdk route), `ANTHROPIC_API_KEY` (api route) | A matrix over the two routes, one at a time (`max-parallel: 1`), so the Console's usage timeline tells them apart. Checks out the PR head into `pr/` and the base SHA into `trusted/`, removes every symlink from `pr/` (so neither route depends on how a link is resolved), installs only the `headless-review` dependency group (`anthropic` and `claude-agent-sdk` pinned exactly, plus PyYAML for the shared redaction), places the patch, re-checks the PR before each pass, and runs `headless-review-pass` from `trusted/` for the general pass and, when the delta has a gate-critical path, the security pass. Uploads `headless-review-raw-<route>`. |
| `headless-review-action` | `Run the action route` | `ANTHROPIC_API_KEY_CODE` | After the matrix (so the usage timeline still shows one route at a time), even when a matrix route failed. Fails first when `ANTHROPIC_API_KEY_CODE` is unset or empty (that step sees only whether it is set). Then the steps the Claude delta review used before it moved to the sdk route: the PR head checked out at the workspace root, every symlink removed from it (as in the sdk route), the patch placed, the PR re-checked before each pass, and both `claude-code-action` passes (pinned by SHA) with `--setting-sources user` and the sdk route's tools, settings, caps and JSON schema as flags (a test keeps them equal to `headless_review`'s). Its record steps write the record `parse_pass` reads plus the route, the token totals from the transcript's result entry and the start and end time. Runs no repository code. Uploads `headless-review-raw-action`. |
| `headless-compare` | `Headless Claude review comparison` | none | Checks out the base SHA, runs `headless-review-summary` and writes a table per route and pass (status, verdict, findings by severity, turns, reported cost, tokens, start and end time in UTC) to the job summary. |

**The two headless routes** (`scripts/marketplace_ci/headless_review.py`; the third, `action`, is the workflow's own steps):

- `sdk`: `claude_agent_sdk.query` with `tools`, `allowed_tools` = Read, Grep, Glob; `disallowed_tools`
  `mcp__*`, no MCP servers and `strict_mcp_config`; `setting_sources=[]` (no user, project or local settings,
  so no repository hooks or `CLAUDE.md`); the inline settings (hooks off, reads outside
  the working directory blocked, `.git`, `/proc` and `/sys` denied); `permission_mode` `dontAsk`; Claude Code's
  stderr discarded (it would carry API error text into the job log); `cwd` the PR checkout; the same turn caps,
  `max_budget_usd` 1.00 and JSON schema.
- `api`: the Messages API in a loop the module drives, with its own Read, Grep and Glob tools (`CheckoutFiles`):
  every path is resolved, symlinks included, and refused outside the PR checkout or under `.git`; reads,
  matches and results are size-capped. Grep runs in a child Python process with an empty environment (it
  never sees the key) that is killed after 10 seconds, since a model-chosen pattern can backtrack for hours
  on a short line. One turn's results together are cut at 200,000 characters; a call past that still gets a
  short "skipped" result, which the API requires. Every request asks for prompt caching
  (`cache_control: ephemeral`), so a turn reads the earlier conversation back instead of paying for it
  again. The same turn caps; the pass also stops at 2,000,000 tokens or at $1.00, computed from each
  response's usage and a price table in the module (a model missing from it is refused). Before each
  request the module prices its worst case (all input as cache writes, with new text at two characters
  per token, plus the full output) and stops instead of sending a request that could pass the budget. A
  response whose real usage passes either cap ends the pass as `error_max_budget_usd`, a final answer too.
  Because that guard prices nothing as cached, it can stop a long review well before $1 is really spent;
  the comparison table marks such a stop "(conservative api-route guard)". Structured outputs do not accept `maxItems`, `maxLength`, `minimum` or `pattern`, so this route
  sends the schema without them, and `parse_pass` checks the count and the line as for the action.

All three write the record shape `claude-review-raw` uses, plus the route, token totals and times, so
`claude_review.parse_pass` reads them. An API error keeps only its HTTP status, a crash only the exception's
type, output that holds the key is dropped, and in the sdk and api routes other credential-shaped text in
the output is redacted before the artifact is written. The action route only drops
output that holds the key, since its job runs no repository code; the comparison table is redacted for all
three, because `parse_pass` redacts each finding. Events, the fork, Dependabot and draft skips, the kill switch
(`CLAUDE_CI_REVIEW_BYPASS`) and the model and timeout variables are the Claude delta review's; the opt-in
variable is this workflow's own.

**Reading the result.** The sdk route uses `ANTHROPIC_API_KEY_SDK`, the Claude delta review's own key, so the
Console shows a test run's sdk usage beside the review's on that key; the action route uses
`ANTHROPIC_API_KEY_CODE` and the api route `ANTHROPIC_API_KEY`, each on a key of its own. There is no fallback: with `ANTHROPIC_API_KEY_SDK`
or `ANTHROPIC_API_KEY_CODE` unset or empty, that route fails with an error naming it. Every
key in a linked organization still draws from one balance, so the run itself cannot say which pool paid. Compare the times in the job summary with the Console's
usage by hour and the promotional-credit balance on the Billing page before and after a run.

**Bootstrapping.** On the PR that adds this workflow the base SHA has no `headless_review.py`, so
`headless-review` and `headless-compare` check out the PR's own copy instead, with a warning, but only for a
PR into the default branch; a PR into another branch whose base lacks it fails those jobs instead. Every later
PR into the default branch has a base copy. The comparison table comes from the base SHA's code, so the
`action` row appears only once the change adding it has merged; until then its records are in the
`headless-review-raw-action` artifact. As with any `pull_request` workflow holding a secret, a
same-repository PR can edit this workflow and read the key.

## Configuring the review model

`codex-review-bridge` never passes `--model` to `codex exec` by default — every dispatch falls through
to whatever `~/.codex/config.toml` resolves after the workflow's own `codex login --with-api-key` step,
which is an account/API-key-level default this repo doesn't control. If that default resolves to an
expensive model, set the **repository variable** `CODEX_KIT_REVIEW_MODEL` (Settings → Secrets and
variables → Actions → Variables — not Secrets, since a model slug isn't sensitive) to a specific model
slug. The workflow passes it through as an environment variable to the `codex-review` job; `codex-review-bridge`'s
`bridge-invoke.mjs` reads it and passes `--model <value>` to every reviewer it dispatches in that run.
Leave it unset to keep using the account default. Invalid values (anything outside
`^[A-Za-z0-9._-]{1,64}$`) fail the job with a clear message rather than surfacing as an opaque Codex CLI
error.

## Configuring the review timeout

Every `codex-review-bridge` dispatch shares `runCodexExec`'s own 240000ms (4 min) default timeout unless
overridden. On a large delta PR, a single reviewer's one-call review can legitimately need longer than
that to complete against its full scope — confirmed live: a 100-changed-path PR pushed
`plugin-rulebook-checker`'s dispatch past the default, first as a strained/malformed response, then as a
hard timeout on retry. The `codex-review` job sets
`CODEX_KIT_REVIEW_TIMEOUT_MS: ${{ vars.CODEX_KIT_REVIEW_TIMEOUT_MS || '600000' }}`: the repository
variable of that name when it is set, else a 10 min fallback written in the workflow. That gives every
dispatched reviewer more headroom within the job's own 45-minute budget, and a maintainer can raise it
without editing the workflow. Invalid values (non-numeric or non-positive) fail the job with a clear
message, same as the model override.

### Concurrency, timeout retries and the dispatch budget

`dispatch_reviewers` (`scripts/marketplace_ci/review.py`) runs reviewers on a pool of two workers
(`DISPATCH_MAX_WORKERS`) rather than one after another; the result keeps the scope's own reviewer order.
A reviewer whose bridge call fails with the bridge's structured `timeout` error is retried up to twice
(`DISPATCH_MAX_TIMEOUT_RETRIES`), so a reviewer can make up to three calls. Only that `timeout` category
is retried among failed bridge calls — a non-zero exit for any other reason, or malformed bridge output, fails
immediately so a real bridge or validation fault is never masked by a retry. (A successful call that returns
an empty review has its own single retry, described below.)

The whole dispatch has a 40-minute budget (`DISPATCH_BUDGET_SECONDS`), kept under the job's own 45-minute
`timeout-minutes`. No bridge call starts, first attempt or retry, unless the per-call timeout
(`CODEX_KIT_REVIEW_TIMEOUT_MS`) plus 60 seconds of process slack still fits in what is left. A reviewer that cannot start or retry within the
budget is reported as failed with a `dispatch budget exhausted` error, so the job exits with a clear result
instead of being killed mid-call. `codex-review-result.json` carries a `reviewer_attempts` map (reviewer name
to bridge calls made) so a reviewer that needed retries stays visible even when the run passes. Each entry of
its `reviewer_results` map holds that reviewer's wall time in `seconds` (retries included, left out when no call
was made). The job summary lists it once no reviewer's dispatch has failed, also when an answer turns out
to be invalid. When a
reviewer fails, the file is still written, with a `dispatch_failed` list (reviewer, attempts, error) and
`blocking: true`, so the uploaded `codex-review-result` artifact holds a machine-readable copy of the error
(the same text the log line carries); the job still exits 2. Every other exit-2 path of `run-codex-review`
(unresolvable base SHA, failed `git diff`, an undefined full-mode dispatch, a reviewer with no or invalid
output) writes `{"status": "could_not_run", "blocking": true, "error": ..., "provenance": ...}` the same way,
which also overwrites a stale `codex-review-result.json` a PR might have committed, so the artifact always
reflects this run.

## CI review delta (issue #639)

The maintainer's requirements for this behavior are in
[`docs/ci-codex-review-user-requirements.md`](ci-codex-review-user-requirements.md); where the two differ,
that document states the intent.

The local parity review (`plugins/git-kit/scripts/git-codex-parity-review.py`) is the
full or delta review and the quality gate before a PR is created; it is unchanged, except that
`run-codex-review` leaves root `issues/` (issue drafts, historical records) out of its scope there too
(`exclude_issue_drafts`, issue #653; a gate-critical path is never dropped). The exclusion matches on
the path alone, so `issues/` must hold only inert Markdown drafts: a script, config file or symlink
placed there would skip every Codex review. CI's `Codex delta
review` is the gate after the PR exists and reviews only the delta, to cut OpenAI API cost and run time
(open point: those goals have no measurable acceptance criterion yet).
`compute-scope` and `codex-review` both pass `--ci-delta --anchor-sha <anchor>` to `check-scope-bypass` and
`run-codex-review`:

- **Exclusions.** Left out of the reviewers' scope: tests and fixtures (a `tests`, `test`, `__tests__`,
  `fixtures` or `evals` directory anywhere, `smoke_test.<ext>` with one letters-and-digits extension, `test_*.py`, `*_test.py`, `*.test.{js,mjs,cjs,ts}`),
  `issues/`, `evals/`, `reviewer-eval/`, `.claude/review-outcomes/` (records of past review decisions), and
  generated agent mirrors: a `.agents/skills/` or `.claude/` path
  whose blob and mode at the head equal those of its source (`.claude/skills/` for the former, a mirrored
  plugin's file for the latter, never a declared divergence exception); an extra file with no identical
  source stays. Smoke tests and fixtures are excluded anywhere, including inside a plugin's component
  folders where they can be run, by the maintainer's decision: the local parity review covers them. A path in
  `FULL_ESCALATION_PATHS` or under `BYPASS_INELIGIBLE_PREFIXES` (`scripts/`, `.github/`, `.codex/agents/`,
  `.claude/rules/` and the rest) is never excluded, and repo-only `.claude/` files stay.
- **Anchor.** The `Find the last reviewed head` step runs the shared `find-review-anchor --profile codex`
  subcommand (`scripts/marketplace_ci/review.py`, from the base-restored code; "Claude delta review (advisory)" above
  uses the same lookup with its own profile). If the subcommand cannot run, for example on the PR that
  introduced it, there is no anchor and the whole PR is reviewed. The lookup reads this run's `created_at` (unchanged across
  attempts) and this PR's earlier Marketplace CI runs from the GitHub API, keeps only runs whose `updated_at`
  is earlier (an `updated_at` is at or after the run's completion, so those runs were complete when this run
  was created; R11) and whose `created_at` is at or after the PR's last move to ready (R14: the later of the
  PR's `created_at` and its newest `ready_for_review` issue event), and takes the PR head of the newest one that left: a `codex-review-result` of `findings`
  or `clean` from a `Codex delta review` job that finished `success` or `failure`; a `codex-review-skip`
  record from a successful `compute-scope` (when that job was skipped; see "Carried findings" below); or a
  `codex-review-bypass` record from a successful `publish` (R12, under "Bypass label" below). Each GitHub
  API read is retried twice (after 1 and 3 seconds, `_GH_RETRY_DELAYS`; R5), so a short API error does not
  cost a whole-PR review. When this run's creation time or the PR's last ready time cannot be read there is
  no anchor, never a newer one. Each file must carry `head_sha` equal to
  the run's head and a `run_attempt` whose execution of the job that wrote it is still the latest one
  (`attempts/<n>/jobs` shows that job with the same `completed_at` as the run's latest job list). A re-run of
  only the failed jobs reuses the passed jobs' executions and outputs under a new attempt number, and `gh run
  download` is not tied to an attempt, so this pairs each file with the verdict of the execution that wrote
  it; a file without both fields is not an anchor. The `codex-review` merge step stamps both on every result
  it leaves (including `run-codex-review`'s own and the `could_not_run` rewrites), and the delta-base failure
  writes them too. Accepted residuals: a lookup that still fails after its retries means no anchor, so the whole PR is
  reviewed and carried findings survive only if Codex finds them again; a read that fails for one
  candidate run (its job list, its result download, which is not retried since a missing bypass or skip
  record is normal, or its attempt check) skips that run, so an older run becomes the anchor and the
  skipped run's blocking findings are not carried; and the artifacts set no
  `retention-days`, so the repository default applies, and an anchor whose result has expired means a
  whole-PR review whose carried findings are lost. A cancelled or skipped
  run, or one that stopped before its reviewers ran (`could_not_run`), reviewed nothing and does not count, so a push that cancels a running
  review leaves its commits for the next run. An `opened` or `ready_for_review` event, or no such run, means
  no anchor: the whole PR (minus the exclusions) is reviewed. That is the first run's review, and the only
  run on which a `FULL_ESCALATION_PATHS` file escalates to `mode: "full"` (R3).
- **Narrowing.** With an anchor, only files whose PR-side patch (`base...head`, line numbers and blob ids
  dropped) differs from the one at the anchor are reviewed. Each hunk keeps which occurrence of its old-side
  lines in the old file it applies to, so an edit moved between two places with identical context is
  reviewed, while a rebase that only shifts it is not. A rebase that only moves the PR's changes, and an
  event with no new commits (`edited`, `labeled`, `reopened`), make no Codex call and the job is skipped as
  bypass-eligible; carried findings still block (below). An anchor that cannot be fetched (force-pushed away) also reviews nothing, gate-critical
  paths included (without the anchor commit nothing can tell whether they changed), by decision (R9): a
  force-push review would be the most expensive one. Accepted residual (R9): that run is bypass-eligible, so
  the policy check passes and the PR can merge with that head unreviewed. `anchor_fetch` retries the fetch after 1 and 3 seconds
  (R5), so a short git error does not count as a force-pushed anchor; `codex-review` retries its own fetch
  the same way. When compute-scope could not fetch the anchor but its deterministic checks blocked (or its
  scope check failed), `codex-review` still runs, cannot fetch it either and fails closed; its error points
  to compute-scope's log for the real reason. That run writes no `codex-review-skip` record
  (`anchor_fetch` reports `unresolved=true`), so its head is not taken as reviewed: later runs keep the older
  anchor, skip while it cannot be fetched, and review the whole PR once it has left the 30-run window. `codex-review` fetches the anchor again and fails
  closed when it cannot. The two jobs can still narrow differently: `compute-scope` compares from
  `github.event.pull_request.base.sha`, `codex-review` from the merge commit's first parent, so
  `codex-review` may review more than `compute-scope` predicts, never less. A moved base branch or a rebase
  is accepted; only the PR-side patch comparison decides what is reviewed again.
- **Gate-critical paths are narrowed like any other (R3).** A changed path in `FULL_ESCALATION_PATHS` or
  under `BYPASS_INELIGIBLE_PREFIXES` is never excluded, and is reviewed on the first run and on every later
  run where its PR-side change differs from the anchor, not again while it is unchanged; its blocking
  findings carry forward. `derive_review_scope` escalates a `FULL_ESCALATION_PATHS` file to `mode: "full"`
  only without an anchor (`first_run`); with one, it gets the normal delta reviewers. The local parity
  review (no `--ci-delta`) always escalates. The Tier-1 refusal in `codex-review` is unchanged: it checks the
  whole PR diff on every run that makes a Codex call.
- **No trust check on the anchor (R10).** An anchor is used the same way whatever its PR changed, including
  a gate-critical path or a file Codex may load as instructions or config (`AGENTS*.md` at any depth,
  `.codex/`, the root `REVIEW.md`): only the delta since it is reviewed and its findings are carried. For a
  `pull_request` event GitHub runs the PR's own copy of the workflow, so the current run is no more
  trustworthy than the anchor run. Accepted residual: a PR that edits the workflow, the review code or a
  reviewer-steering file can forge a review result, a bypass record or a clean verdict, in the anchor run and
  in the current run; the protection is the human review of that change. A re-run of a failed job replays
  the same anchor, so the same delta is reviewed again: it anchors only on runs complete before the run was
  created.
- **Forks.** `compute-scope`, `codex-review` and `publish` skip a PR from a fork; `fork-unsupported` fails
  it explicitly.
- **Artifacts are checked against their producer's digest (issue #775).** Four jobs run the PR's own code
  (`python-quality`, `marketplace-parity`, `node-tests`, `review-helpers-windows`), and code with the runner's
  administrator rights may be able to upload, replace or delete an artifact of the run while it runs.
  `python-quality` and `marketplace-parity` run alongside `compute-scope`; `node-tests` also runs alongside
  `codex-review` and `publish`; `review-helpers-windows` is in neither's `needs` and can still be running
  when `publish` ends. A job output cannot be set by another job, so each producer publishes a digest
  there and each consumer checks it:
  - **Within a run.** `compute-scope` publishes the SHA-256 of `carried-findings` and `prior-findings`
    (`carried_sha256`, `prior_sha256`); `codex-review` publishes that of `codex-review-result`
    (`result_sha256`, only when its own upload produced the artifact). `codex-review` and `publish` remove a
    downloaded `carried-findings` that differs or has no digest, so they fail closed as if the download had
    failed; `publish`'s R19 re-check does the same with `codex-review-result`. `codex-review` drops a
    `prior-findings` file that differs or has no digest: no briefing.
  - **Across runs (the anchor).** `publish`, the only job with `statuses: write`, posts a commit status on
    the PR head under the context `Marketplace CI anchor record` for each anchor artifact the run uploaded
    (`codex-review-result`, `codex-review-skip`, `codex-review-bypass`), with the description
    `<artifact> <run id>/<attempt> <digest>`, taken from the producer's `upload-artifact` `artifact-digest`
    output. `find_review_anchor` (profile `codex`, `record_context`) then takes a run's record only when the
    run has exactly one artifact of that name, the zip downloaded by its id hashes to the digest GitHub
    lists for it, a status from `github-actions[bot]` names that run, digest and the record's attempt, and
    the existing head and attempt checks pass. A record that fails any check makes that run no anchor, so
    the lookup moves to an older run or reviews the whole PR. Runs from before this change posted no
    status, so the first run after it on an open PR reviews the whole PR once. The Claude delta review's
    profile has no record context: its workflow runs no PR code.

  The status is bookkeeping, not a check: it always reads `success` and is not required. `compute-scope`
  reads the statuses with `statuses: read`; a read that fails is logged as a warning and costs the anchor.

  Accepted residuals: PR code can delete an artifact, which fails a carried list closed, drops the briefing
  or costs that run as an anchor: the lookup falls back to an older run, with R9 applying to it, or reviews
  the whole PR. A cancelled run already drops out of the chain the same way. A status that `publish` could
  not post also costs only the anchor. Scope: this covers PR code that runs inside those jobs (a test, a
  `conftest.py`, a script), not a PR that edits any workflow file, for example to give another job
  `statuses: write`. R10's residual above already leaves that to human review, and
  `test_only_publish_may_post_commit_statuses` fails if any workflow other than `publish` gains the scope.
- **What still sees the whole PR delta.** The script verifiers, the structural checks and the diff-scoped
  blocking gate for their findings. The reviewer dispatch is narrowed to the files; on the merge ref a
  file is kept when it changed since the anchor there or on the PR head against the event's base SHA
  (`--pr-base-sha`), the frame the carry below decides in, so a file a branch update changed only in that
  frame is reviewed again rather than released unreviewed. The model reviewers'
  briefing and their findings' gate to the lines no earlier run judged (issue #1052, under
  [Diff-scoped blocking](#diff-scoped-blocking)). Before `check-scope-bypass --ci-delta` reports
  `bypass_eligible=true` (which skips `codex-review`), it runs those deterministic checks over the whole PR
  delta; one that blocks, or that cannot run, makes the run not eligible, so `codex-review` runs them and
  blocks. Accepted difference: this pre-check runs on the PR head against `base.sha`, while `codex-review`
  checks the merge commit against its first parent, so a verifier that compares two files could find on the
  merged tree what the pre-check missed on the head. That needs the base branch to have moved, and a later
  run that reviews the file again still checks it. A carried finding (below) blocks on a file that is unchanged since the anchor.

- **Carried findings (R7).** `compute-scope`'s `carry-findings` step reads the anchor run's
  `codex-review-result` artifact. A blocking finding whose file is unchanged since the anchor (or every one,
  when the anchor cannot be fetched), or a model finding whose flagged line the next run's model gate does
  not judge (issue #1052, below), keeps blocking without a new Codex call, unless the PR body waives it
  in its `## Accepted Review Findings` section (in both PR templates, which both write out the conventions
  below; `git-kit`'s `create-pr` asset does not name this repository's CI; it also
  lists accepted third-party findings, which CI ignores unless one matches one of its own findings), one line
  per finding: `- <rule> <path>:<line> @<fingerprint> – accepted|residual|deferred #<issue>|refuted`,
  optionally followed by `: <reason>` (`-` for a finding without a rule, `0` and `@-` without a line; the rule
  may contain spaces, the path may not; `#<issue>` is required only for `deferred`, and must be an open issue
  of this repository, checked through the API). The fingerprint is the first 32 hex digits of the SHA-256 of
  the flagged line's text with whitespace collapsed (`line_fingerprint`), so a waiver matches on rule, path
  and fingerprint and survives the line moving or the claim being reworded; editing the flagged line changes
  the fingerprint, and the finding is reviewed and blocks again. A whitespace-only edit (re-indenting, a
  longer run of spaces) keeps the fingerprint, so a waiver and a maintainer's confirmation survive it; in
  Python an indentation change can change behavior, which a maintainer confirming a waiver accepts. A line without `@<fingerprint>` (the earlier
  format) matches the exact rule, path and line. The job summary prints the line to copy, fingerprint
  included, for each blocking finding, or, when its path contains whitespace, a note that it cannot be
  waived, and lists every section line that was not applied with the reason (an unknown kind, a bad
  fingerprint, a closed or missing `deferred` issue, a line not in the form, or a waiver whose fingerprint
  matches no flagged line of its rule and path, with that line's current fingerprint; HTML comments are
  removed before the section is located): a mistake is reported, never
  silently ignored, and does not fail the job on its own. A waiver for a finding on a gate-critical path
  (R3, `is_gate_critical`, also tested on the normalized spelling), on a path not spelled the canonical way,
  or one `security-reviewer` raised (any reporter; carried findings keep their `reporters`) counts only
  when a user whose `role_name` is `maintain` or `admin` (not `permission`, which reports maintain as
  `write`) has posted a PR comment line `- confirmed <rule> <path> @<fingerprint>` that was never edited
  (`created_at == updated_at`, since a user with write access can edit another user's comment;
  `parse_confirmations`; the line is a top-level bullet above the comment's first fence run, `<!--`,
  `-->` or line starting with an HTML tag, since anything below one may render as an example; a block
  quote never counts); without it the finding keeps blocking and the summary says the confirmation is
  missing. The agent posts that comment from the maintainer's login after the maintainer approves the exact
  line ("Who adds waiver and confirmation lines" below). A confirmation names the fingerprint, so it lapses when the flagged line's text changes (not on a
  whitespace-only edit), and an
  earlier-format line cannot be confirmed. Every anchor carries (R10). A blocking entry the
  step cannot read, or more than 500 findings, reports `error`. The PR
  body is read live from the API, so a re-run cannot bring back a removed waiver. `publish` fails while `carried_blocking` is not `0`, and fails closed when
  it could not be computed. So a label or body edit after a failed review no longer clears it (R8).
  `compute-scope` uploads the carried list as its `carried-findings` artifact (a file, never a job output
  or an environment variable, so its size is not bound by the 1 MB job-output limit or a process
  environment's per-string limit; only the count is a job output). `codex-review` downloads it, and a
  download that fails, or a file that does not match `compute-scope`'s `carried_sha256` (issue #775), leaves
  no file, so the merge fails closed. Its
  `Add the carried findings to the review result` step (`merge-carried-findings`) adds
  them to its `codex-review-result` as blocking findings, so a later run whose anchor is this run still
  carries them, however many runs review other files in between. A run that skips `codex-review` because
  narrowing left nothing to review (`bypass_eligible=true`, not a draft, anchor fetched) writes no `codex-review-result`, so
  `compute-scope`'s `Record a skipped review as this head's result (R7)` step runs the same base-restored
  `merge-carried-findings` on an empty `clean` result and uploads it as `codex-review-skip` (`skipped: true`,
  the still-blocking carried findings, `head_sha`, `run_attempt`); a record it cannot write fails
  `compute-scope`, which `publish` blocks on. So a carried finding ends only when a run reviews it again (its
  file changes, for a script finding; its flagged line changes or goes, for a model finding), a waiver
  covers it, or a valid bypass clears it, however many skip runs pass. The exception is an anchor that cannot
  be fetched: those runs write no record, so once that anchor run leaves the 30-run window a run finds no
  anchor, carries nothing and reviews the whole PR again (R9). A result that cannot be merged (the carry
  reported `error`, the list and count disagree, or the dispatch step never ran to an end) is rewritten as
  `could_not_run`, which is never an anchor. A waived finding is recorded in the run's result with
  `blocking: false` and the `waiver` line it matched, carried ones included (the carried list holds them
  next to the blocking ones; `carried_blocking` counts only the blocking ones), so the next run carries it
  again and, once the waiver line is removed, it blocks again (issue #808; this closes the earlier M1
  residual where a removed waiver dropped the finding for good). A change to the file releases a blocking
  carried finding only when the next run reviews it again (issue #1052). A script finding is released by
  any change to its file, since the scripts check the whole PR delta on every run; a carried copy records
  `origin_source: script` so a later carry still knows, and a current script finding on the same rule, path
  and line never absorbs a carried model finding, which stays a carried entry of its own. A model finding in a file the next run judges in
  full (not narrowed: see [Diff-scoped blocking](#diff-scoped-blocking)) is released as before, and so is one
  in a file the pull request no longer changes at all (a later push restored it to the base). In a
  narrowed file it is released only when its flagged line is judged again: the line, whose fingerprint must
  match at its recorded line at the anchor and occur nowhere else in the file there, is mapped through the
  `git diff -U0 <anchor>..HEAD` hunks (`map_unchanged_line`; a changed line maps to the hunk that changed
  it) and falls among the lines `anchor_delta_scope` keeps. Otherwise it keeps blocking at the mapped line,
  or at its recorded line when it cannot be mapped (a second copy of its text, a fingerprint that does not
  match there because the base moved the line), since no model reviewer is asked about it again; a decoy
  copy or a byte that makes the head file unreadable releases nothing. A fix made elsewhere in the file therefore needs a `refuted`
  (or other) waiver line for a model finding whose own line did not change. Neither is released while it is
  waived, nor while a waiver of the body applies to it in that run (a waiver added in the same push that
  changes the file): such a finding is carried as waived: while a line with its fingerprint
  still exists at the head (`locate_fingerprint`, the nearest one when several match), it is carried at
  that line, so a waiver removed after the file changed still makes it block; once no line with that text
  remains, it is dropped and the changed line is reviewed (a removed line whose text appears elsewhere in the
  file moves the finding to that copy). A file the PR deletes is gone at the head, so the line is looked up at the merge base
  of the base SHA and `HEAD`, where its fingerprint was taken (issue #835). A file replaced by a directory
  counts as deleted (`path_absent_at`). A file deleted at the anchor and back at the head is not carried:
  the deletion is undone, and the file is reviewed again if it differs. Accepted limit: if a later push
  deletes it again, that deletion is reviewed fresh, and a waiver of the earlier finding withdrawn after
  that no longer makes it block. When git cannot tell whether the file exists at the head, the carry
  reports `error` rather than guessing. The lookup uses this run's base: when the base moved since the anchor run and
  changed that file, the line may not be found, and the finding is dropped and reviewed again, as before
  the fix (an accepted limit). An earlier-format waiver names the exact line, so it stops matching
  once the line moves: the finding blocks, and the summary says so and prints the line to write instead. When a carried finding has the same rule,
  path and line as one of this run's own findings, the stricter decision stays: a waived current finding
  never absorbs a blocking carried one (both are kept), and a carried finding a current one covers adds its
  reviewers to that finding's `reporters`, so a carried `security-reviewer` finding still needs a
  confirmation. An entry carried before issue #808 (`reviewer: carried` with no `origin_reviewer`) has no
  recorded origin, so its waiver needs a maintainer's confirmation too. Caps: an anchor result with more than 500
  findings fails closed (`error`), and a carried finding's rule, path, `severity`, reviewer and waiver line
  are limited to 300 characters each. A carried finding whose file git cannot compare with the anchor
  reports `error` too, rather than being dropped, and so does one whose file's lines to judge cannot be
  computed (issue #1052).
- **Waivers on new findings (R7, issue #808).** `codex-review`'s `Read the PR's accepted review findings
  (R7)` step runs `fetch-accepted-findings` after the Tier-1 refusals and before the Node and Codex setup,
  with `gh` by absolute path: it writes the live PR body's `## Accepted Review Findings` section (never the
  rest of the body, since the file can be uploaded as an artifact), the open issues its `deferred` lines name and the
  maintainer-confirmed keys to one JSON file, so the dispatch step needs no token. `run-codex-review
  --accepted-findings` reads it, records every finding's `fingerprint` at `HEAD` (for a file absent at `HEAD`,
  which the PR deletes, at the merge base of the base SHA and `HEAD`, where the review numbered its lines:
  `finding_fingerprint`, issue #835; `publish-claude-review
  --base-sha` does the same through the contents API, at the merge base the compare API reports, falling
  back only on an HTTP 404 and only once that call proves the head resolves), and records a blocking
  finding a waiver applies to as waived (`waived_findings` counts them, `waiver_lines_not_applied` lists the
  lines that were not applied). A file that cannot be read fails the run. The valid waiver lines that need no
  confirmation, whose rule has no spaces and whose path is plain (`briefable_waivers`), also go to every
  model reviewer except `security-reviewer` as an `[accepted review findings]` briefing (one JSON line
  each: rule, path, line, fingerprint and kind, never the free-text reason), framed as data, so a reviewer
  leaves out a finding already accepted; CI's own matching still decides what blocks. A model cannot check
  a fingerprint, so `render_accepted_findings_briefing` does (issue #814): only a waiver whose fingerprint
  `locate_fingerprint` still finds in its path at `HEAD` is briefed, with the line it is on now, and a
  waiver without a fingerprint never is. The briefing names one finding per rule, path and line and tells
  the reviewer to report a finding with the same rule on another line of the same path. Accepted residual: anyone who can edit the
  PR body can waive a finding that needs no confirmation; the waiver is visible in the body and the waived
  finding in each run's result.
- **Tracked issues (R18, issue #832).** A section line `- tracked #<issue>` (at most 10, the issue open
  through `gh`, else listed as not applied) declares an open issue that tracks a known defect.
  `fetch-accepted-findings` adds each one's number, title and `issue_summary` (its `## Summary` text or
  first paragraph, cleaned, at most 600 characters) to the JSON file as `tracked_issues`, and every model
  reviewer except `security-reviewer` gets them as a `[tracked issues]` briefing, as data: report findings
  as usual, and start the title of one that is an issue's defect with `[tracked #<issue>]`.
  `validate_review_output` reads that mark into `Finding.tracked_issue` (`tracked_issue` in the result).
  A blocking finding no waiver matches is waived with the line `tracked #<issue>` when `find_tracked`
  holds: the issue is declared and open, and on a path that needs a confirmation (as for a waiver) a
  maintainer's account posted `- confirmed tracked #<issue> <path>` for that path (`tracked_confirmation_key`).
  Otherwise the job summary says why the mark did not apply. `aggregate_findings` keeps a mark only when
  every copy of a finding carries it (`claude_review.apply_waivers`, the local helper's `match` and, for
  carried copies, `merge_carried_findings` and `carry_findings` apply the same rule), `briefable_tracked` drops an issue whose text could not be read
  (briefed as nothing, applied to nothing, listed as not applied), and `tracked_issue_record` turns square
  brackets into round ones so issue text cannot spell the briefing's delimiters. Such a finding is
  carried as waived with its mark, so it blocks again once the issue closes or its line is removed; like a
  finding a waiver line names, a marked one whose issue applies is kept after its file changes while
  `locate_fingerprint` still finds its line. The job summary lists the tracked findings. As for
  `deferred`, issue state is read when a run starts and again when its result is published (R19 below):
  closing an issue takes effect at the next run, or at this one if it has not published yet, and
  a `tracked` line added after a run does not mark a finding it already reported, since a body edit makes no
  Codex call (R8); a `– deferred #<issue>` waiver line names that finding. The Claude delta review and the local
  parity review get the same briefing and rule through the same commands; `cross-model-review`'s helper
  reads the issue of the `origin` repository through `gh` (named explicitly, never gh's default) and
  applies no confirmation, as for its waivers. Accepted residual (R18): a reviewer can mark a different
  defect with a broadly worded issue, on a path needing no confirmation or one a maintainer confirmed for
  that issue, and issue text can talk a briefed reviewer into leaving a finding out.
- **Waivers re-checked at publish (R19, issue #833).** `compute-scope` and `codex-review` read the waivers,
  confirmations and issue states when the run starts, and removing a confirmation or closing an issue
  starts no run. So `publish` (which has `issues: read`) downloads the `codex-review-result` and
  `carried-findings` artifacts, runs `fetch-accepted-findings --strict` again with its base-restored code
  (`--strict`: an issue state, the comments or a commenter's role that cannot be read exits 2 instead of
  reading as closed or unconfirmed, so the result fails; a 404 is an answer, not a failed read: an
  issue number that does not exist counts as not open, so its waiver is listed as lapsed, and a
  login that is not a user is not a maintainer (any other status, a 410 included, still exits 2); it
  is refused without `--repo` and
  `--pr-number` or with `--body-file`; the run-start read keeps the old behavior), and
  `recheck-waivers` re-matches every entry those files recorded as waived (`recheck_applied_waivers`):
  only the waiver line the run applied, as recorded whole in `waiver_line` (`waiver` keeps 300
  characters, which a long rule and path can fill before the kind and issue, and must be the first
  300 characters of `waiver_line`, or the entry counts as lapsed and the carry refuses it; an entry
  without `waiver_line` (one written before it existed, or by a writer that does not record it)
  matches only a line equal to its `waiver`, so a line it cut short lapses. A Claude result records the
  fields this re-check reads (`rule`, `reviewer`, `reporters`, `waiver_line`, `tracked_issue`; issue #849), but
  no workflow passes one to `recheck-waivers`, and it is not a carry input. Accepted residual: a whole line can be as long as the PR body (65,536
  characters), so 500 carried entries naming one such line make an artifact of about 32 MB (a
  `claude-review-result` can repeat it once per finding too); only
  someone who can edit the body can cause it, and it fails nothing open), or the same tracked
  issue counts, re-checked with `find_waiver`/`find_tracked` against the fresh section, open issues and
  confirmations, so a line added during the run does not take the applied one's place. A carried entry of
  unknown origin (`_origin_unknown`: `reviewer: carried` with no or an empty `origin_reviewer`) still needs
  a confirmation; that is stricter than `carry_findings`' own test, since the carried list's copy never
  has the key, so it can only block a waiver the carry let through (a carried finding whose anchor entry
  named no reviewer), never pass one. A
  reviewer may leave a briefed finding out, so `run-codex-review` records the waiver lines it briefed
  (`briefed_waivers`, from the same `briefed_waivers` function the briefing uses; none when only
  `security-reviewer` ran), and `recheck_briefed_waivers` requires each to still be a valid line. So that
  a later run without a Codex call (R8) does not lose a lapsed one, `carry_findings` turns the anchor's
  `briefed_waivers` into waived entries (`_briefed_entries`, reviewer `briefed-waiver`, `Major`, skipped
  when the anchor already records that rule, path and fingerprint in an entry the carry keeps, so a
  suppressed or non-blocking report does not hide it): carried as waived while the waiver
  holds, blocking once it lapses, and dropped once its flagged line changes. The entry keeps
  `briefed-waiver` as its reviewer or a reporter through every carry and merge, and so does an anchor
  entry that already recorded a briefed line, so once lapsed an edit elsewhere in its file does not
  release it as it releases an ordinary blocking finding. A briefed entry is placed where its fingerprint
  is at the head, not at the waiver's possibly stale line, even in an unchanged file. Only a path of at
  most 300 characters, the carry's own limit, is briefed, so every briefed line can be carried. Nobody can tell whether the
  reviewer would have reported it, so a later review that does not report it does not release it: restore
  the waiver line, change the flagged line, or attest a bypass. The lines are recorded uncut, so a long
  one can still be parsed when carried; they count toward the carry's 500-entry input cap. The Claude delta review does
  not re-check the waivers it briefs (advisory; R19 says so). A waiver
  that no longer holds fails `Publish Codex policy result` and is listed in the job summary (as an
  indented block, so waiver text cannot end it); an artifact that should exist but cannot be downloaded,
  a result without a findings list (other than `could_not_run`), or a fresh read that fails, fails it
  too. The re-check is skipped on a valid bypass. Whether the base branch has `recheck-waivers` is read
  from its code (`git grep` at the base SHA), not from a command that can fail for other reasons: on a
  base without it (only the PR that adds it) the re-check passes with a note, and a lookup that fails
  fails closed. The Claude delta review's publish step runs `fetch-accepted-findings --strict` again and
  `narrow-accepted-findings` (`narrow_accepted_findings`) to keep only the waiver lines, tracked issues,
  open issues and confirmations both reads hold, before it marks anything waived; a fresh read that fails
  marks nothing waived. Accepted residual: a waiver withdrawn after the publishing step has read it takes
  effect at the next run.
- **Prior-round briefing (R20, issue #862).** With an anchor, `compute-scope` runs `list-prior-findings` on
  the anchor result (base-restored code): `prior_findings` drops carried, suppressed and waived entries,
  sorts blocking ones first and cleans each with `prior_finding_record`, which also drops a path that needs
  a maintainer's confirmation. The list travels as the
  `prior-findings` artifact, apart from `carried-findings`, whose readers fail closed on its shape.
  `codex-review` downloads it only when `compute-scope` uploaded it (`prior_written`) and passes it to `run-codex-review
  --prior-findings`; a file left by a failed download, or one that does not match `compute-scope`'s
  `prior_sha256` (issue #775), is removed first. `dispatch_reviewers` gives every reviewer except `security-reviewer` a
  `[prior review findings]` briefing of those on its own reviewed paths, at most 40
  (`render_prior_findings_briefing`, which validates every record again). The file is deleted once read. A step that fails, or a missing or
  unreadable list, means no briefing and a note in the log. Nothing else reads the list. The local parity
  review has no anchor and passes none, so it can differ from CI there. Accepted residuals: R20's.
- **Every reviewer reads the same list (R17, issue #808).** Before a pull request exists the list is the
  gitignored `.claude/accepted-review-findings.local.md` (same line format, heading optional);
  `create-pr` copies its lines into the body. Where each reviewer reads it:
  - **Claude delta review:** `claude-scope` runs `fetch-accepted-findings` (base code, `gh` by absolute
    path; a base without the command or a failed read only warns, since the review is advisory). The
    general pass's prompt gets the briefable waivers whose flagged line is still at `--head-sha`
    (`{{ACCEPTED_FINDINGS}}`), the security pass none.
    `publish-claude-review --accepted-findings` reads each Critical or Major finding's line at the head
    through the contents API and marks a match waived (rule `claude-general` or `claude-security`): not
    posted inline, listed as waived, not failing the check; a security-pass finding needs a confirmation.
  - **Local parity review:** `git-codex-parity-review.py` passes the open PR's body, else the local file,
    to `run-codex-review --accepted-findings`; a list it cannot read is a stated difference from CI. Only
    gh's "no pull requests found" counts as no PR: a failed lookup reads neither list, and a local file is
    read only under `git-review-accepted-findings.py`'s rule (no symlink on its path, not tracked by git).
  - **`cross-model-review`:** its Preflight step 7 briefs the local file to both models, and Phase 3
    marks a matched finding `waived (<kind>)` through `git-review-accepted-findings.py`, git-kit's copy of
    the parser and match key (`tests/marketplace_ci/test_git_review_accepted_findings.py` keeps it equal
    to `review.py`'s).
  - **Third-party reviewers:** the Codex connector through `AGENTS.md`'s `## Code Review Rules`, Devin
    through `REVIEW.md`, CodeRabbit through `.coderabbit.yaml`'s `**/*` path instructions. Limit: none of
    the three is part of CI's gate, and whether each one actually reads the PR body's section and holds
    back a listed finding has not been checked live yet; a bot that raises one again blocks nothing and
    is answered through `handling-review-findings`.
- **Who adds waiver and confirmation lines (issue #987).** A person never writes or edits a waiver line
  (the body's section or the local list) or a confirmation comment by hand. The agent drafts each exact
  line, shows it verbatim in an `AskUserQuestion`, and adds it itself only after the user approves that
  line: git-kit's `handling-review-findings` Accept path (`git-review-api.py add-waiver` for the body,
  `confirm` for the comment), `cross-model-review` before a pull request exists
  (`git-review-accepted-findings.py add`, which refuses a list git does not ignore), `create-pr` step 5.5
  and `merge-pr` step 2 (a confirmation for a waiver already in the body). `session-handoff` never
  records that the user posts one. The agent posts through the maintainer's own `gh` login, so the
  comment's author is the maintainer and the check above (`maintain` or `admin` role, never edited) is
  unchanged; CI needed no change. Order: the confirmation first, then the body edit, since a comment
  starts no run and the `edited` event does; a confirmation for a waiver already in the body applies from
  the next run. `add-waiver` and `confirm` send nothing unless every line is in the form `review.py`
  reads (their patterns are copies, kept equal by `tests/marketplace_ci/test_git_review_api_review_lines.py`),
  and `add-waiver` changes only that section and re-reads the body before and after its write.
  **Mechanical enforcement, evaluated and not added.** (a) A CI check that the line came from an approved
  agent action would need a marker in the comment or body, and a marker is text any account that can
  comment can type, so it cannot show that a person approved anything. (b) A hook that refuses such text
  outside these subcommands covers only an agent's own tool calls, never a person editing the PR page;
  git-kit's existing `git-guard-raw-pr-review.sh` already refuses a raw `gh pr comment` without a marker,
  and a marker can be written by hand (issue #406, the same limit). (c) Posting from a bot account would
  change CI's author check and drop the maintainer's own attribution. So the approval is the skill's
  `AskUserQuestion` step, the subcommands check the line's form, and CI's author and unedited-comment
  check stays the only server-side control. Accepted residual: an agent that skips the skill, or a
  person who edits the PR page, can still add a line; CI applies a confirmation-needing one only with a
  maintainer's unedited comment, and every other waiver is visible in the body. Also accepted (PR #995):
  the skill's wildcard grant covers `add-waiver` and `confirm`, so the user's approval is the only
  in-skill control; every line stays visible on the PR.
- **Drafts (R14).** On a draft PR, `compute-scope` reports `bypass_eligible=true` without a lookup, no
  Codex call is made, and `publish` passes as skipped. The workflow listens to `ready_for_review`; that
  event has no anchor, so the whole PR delta minus the exclusions is reviewed, on every move to ready
  (ready -> draft -> ready included). The anchor lookup ignores runs created before the PR was last marked
  ready, so if the `ready_for_review` run is interrupted the next run reviews the whole PR. `converted_to_draft` is not a
  trigger. `publish` re-reads the live draft flag
  and head and passes the skip only while the PR is still a draft at that head. A run that started on a
  ready PR re-reads the live draft flag right before the Codex call (`Make no Codex call if the PR was
  converted to draft`, a separate step so the token never reaches the step that runs the PR's code, calling
  `/usr/bin/gh` by absolute path); a
  draft, or a flag that cannot be read, makes no call and fails `codex-review`. Accepted residual: if the
  `ready_for_review` run is cancelled or never starts, the draft's green check may stay the latest on that
  head until the next push or re-run.
- **Bypass label (R12).** A run started by adding `s: codex review bypassed` skips `codex-review`
  (`bypass_label_run=true`), so no Codex call is made. `publish` passes it only on a valid SHA-bound
  attestation and fails closed otherwise. The clear is durable: when `bypassed=true` and the decision step
  passed, `publish` uploads a `codex-review-bypass` artifact (`{"status": "bypassed", "head_sha": <head>,
  "run_attempt": <attempt>, "blocking": false, "findings": []}`), and `Find the last reviewed head` takes a run as the anchor when its `Publish Codex
  policy result` job succeeded and that artifact names the run's own head with no findings. The next push
  therefore no longer carries the bypassed findings. `bypassed=true` only comes from the base-restored
  `check-bypass` (both the label path and the `CODEX_CI_REVIEW_BYPASS` path need a SHA-bound attestation, and
  both record the same durable clear),
  and the record is a normal anchor, also when the PR touches a gate-critical or reviewer-steering file
  (R10). Accepted consequence: the bypassed head counts as reviewed even when CI never reviewed its
  content, and later runs review only what changes after it. A PR that edits the workflow can forge a
  bypass record like a review result (R10's accepted residual).

## The reviewed delta and the result status

`codex-review` checks out `refs/pull/<n>/merge`, so the PR's own delta is the merge commit's first parent
to `HEAD`. The event's `base.sha` is the fork point and does not move when the base branch does; diffing
against it on the merge ref put everything the base gained since into the review (128 files instead of 13
on PR #567) and made the Tier-1 hard-refuse step refuse PRs for files other people changed (issue #572).
A plain-shell step, `Derive the delta base from the merge commit`, runs first, before any PR code (the merge
ref carries the PR's own `scripts/marketplace_ci`, so this decision cannot live in it). It takes
`git rev-parse HEAD^1` as the base and passes it, as `BASE_SHA`, to the Tier-1 refusal step and to
`run-codex-review --base-sha`. Reviewer instructions are read at that same base, which is the current base
tip. It fails closed, writing a `could_not_run` result file, unless all five hold: the event base SHA
resolves; `HEAD` has exactly two parents; the second parent is the event's PR head (so `HEAD` is a merge of
it, not an author-made commit); the event base is an ancestor of the first parent; and the first parent is an
ancestor of `refs/remotes/origin/<base branch>` (an author-made merge of their own commit on top of base
passes the first four alone). A base branch that moved on since the checkout still passes. Steps that diff against the PR
head (`compute-scope`, `check-pr`, every `merge-base "$BASE_SHA" "$PR_HEAD_SHA"` step) were already
correct and are unchanged. An attested bypass clears this guard like every other `codex-review` refusal.

`compute-scope` and `run-codex-review` both start from one helper (`compute_pr_delta`). Only the review then
collapses identical mirrors, so for a large mirrored diff the two scopes can differ: 26 identical pairs are 52
paths (a closure-overflow `full` scope) to the bypass decision but 26 paths (a `delta` scope) to the review.
That direction is fail-safe, since a larger bypass scope only means Codex runs. A canonical `plugins/<plugin>/...` file and
its byte-identical `.claude/...` copy (same blob and mode, plugin listed in the **base's**
`.claude/marketplace-sync.json`, not a declared divergence exception) are reviewed once, under the canonical
path. A drifted pair, or a mirror changed alone, is kept, because the drift is what the reviewer must see.

`codex-review-result.json` has a top-level `status` (`findings`, `clean` or `could_not_run`) on every payload
shape. Every shape `run-codex-review` writes itself (a completed review, a failed dispatch, any other exit-2
failure) also has `provenance` and a per-reviewer `reviewer_results[<name>]` of `{status, attempts}`. Both are
empty or null only when nothing ran (a failure before dispatch); a failure after dispatch (a reviewer with no
or invalid output, a failed classification) keeps the reviewers that did run, marking one whose output did not
validate `could_not_run`. The workflow's pre-dispatch guard refusal, which runs before any Python, writes only
`status`, `blocking` and `error`. `blocking` is unchanged. A run with
any failed reviewer is `could_not_run` as a whole, never a clean review of the rest. `provenance` records
`head_sha` (the PR head, the merge commit's second parent), `merge_ref_sha`, `base_sha` (the base the delta
used, as the full SHA `--base-sha` resolved to, even when it was given abbreviated), the `model` and
`cli_version` the reviewers reported, and the pins the run was configured
with: `configured_model` (the `CODEX_KIT_REVIEW_MODEL` variable, `null` when unset) and
`pinned_cli_version` (the version CI installs). A reviewer's self-report can contradict them.
`observed_cli_version` is what `codex --version` printed for the CLI the bridge starts (the first `codex`
on the PATH outside the checkout), `null` when it could not be read; on a local run it can differ from
the pin (issue #818).

`reviewed_paths` is the scope the reviewers were dispatched with, not a record of what they read: nothing in
the result shows how much of it a reviewer inspected. On a large diff a `clean` result therefore does not show
that every path was reviewed (issue #817; runs of 3,000 to 4,546 paths all came back clean, and none could show
coverage). Splitting the path list per call is not a fix: the bridge drops a finding outside a call's own
`--target-paths`, so findings across files would be lost (#611). Split a large PR instead. The narrower case of
a pass that read nothing at all is caught as `could_not_run` (`_inspected_nothing`). A pass that returned
findings counts as incomplete only when its own inspection limits name the sandbox failure (a text heuristic);
otherwise it counts as complete even if it never read the workspace (#689). The job exposes the status as the
`review_status` output, and `publish` words its message by it (a blocking finding, could not run, or passed
clean); the job result alone still decides pass or fail.

Each bridge process runs in its own session and is killed, together with its whole process group on POSIX runners (the bridge
spawns a `codex` child; elsewhere only the direct process is killed), if it outlives its own timeout plus 60 seconds (`_PROCESS_SLACK_SECONDS`, counted in
the budget check too); that is reported as failed and never retried. The failed reviewer's stderr text is
stripped of control characters before it reaches the CI log. An `OSError` while dispatching one reviewer (for
example a missing `node` binary) fails only that reviewer; any other exception is a defect and propagates.

A reviewer that returns no findings and a verdict starting with `Inconclusive` (for example when its command
bridge failed before any file could be read) is retried once (`DISPATCH_MAX_EMPTY_RETRIES`, counted apart
from the timeout retries and bound by the same budget check), because a sandbox that fails to start can be
transient. The retry log line carries the first attempt's inspection limit, so a failure that a retry then
clears stays visible in the log. The check cannot tell a transient failure from a legitimate `Inconclusive`
verdict, so the latter also spends one extra call before it fails the same way. If the retry is also empty it is reported as failed, not completed, with the reviewer's full first
inspection limit in the error (up to 2000 characters, control characters stripped). The
output envelope has no structured field for "inspected nothing", so this keys on the verdict's own prefix: a
deliberately narrow, fail-closed check that can miss a differently worded empty pass but never fails a review
that raised findings. A reviewer that legitimately finds nothing to review but words its verdict
`Inconclusive` (for example `plugin-rulebook-checker` on a diff with no component files) is blocked the same
way; that outcome is expected and needs a manual review or an attested bypass.

The `CODEX_KIT_REVIEW_TIMEOUT_MS` environment value is the only per-call timeout the dispatcher reads. The
workflow fills it from the repository variable of that name, falling back to the literal in the expression
(before issue #572 it was a hard-coded literal, so the variable had no effect, #471). The local parity
wrapper (`git-codex-parity-review.py`) does the same: it reads the variable with `gh variable list` and asks
node to apply the bridge's own test (`Number(value)` is a positive integer), because JavaScript's number
grammar (`0x10`, `1e-0`, `+5`, ...) is too open-ended to re-implement. An accepted value is passed on
verbatim; otherwise the wrapper uses the fallback it parses from the workflow's expression and prints a
warning, whether the variable was rejected or node could not be run. Keep the expression in that exact
shape, because the wrapper parses it.

Usable range of the variable: the bridge accepts any positive integer (`Number()` forms such as `0x927c0` included, which the dispatcher reads the same way, so its kill timer and budget check agree with the bridge), but two limits sit behind that test.
Above 2,147,483,647 ms Node clamps the timer to 1 ms, so every Codex call times out at once; and above about
2,340,000 ms (39 minutes) one call plus its 60 seconds of slack no longer fits in the 40-minute dispatch
budget, so the dispatcher refuses every reviewer with "dispatch budget exhausted". Both fail closed (the
review fails, never passes), but one bad value fails `codex-review` on every PR until it is fixed. Below those
limits a large value still shrinks the room for retries and for reviewers that start later, since each needs a
full call plus slack in what remains of the budget; the current value, 720000, leaves room for about three
full-length calls in sequence.

## The review contract

`scripts/marketplace_ci/review_contract.py` is the one place CI's Codex delta review and the local parity
wrapper (`git-codex-parity-review.py`) agree on severity, the finding envelope, the exceptions registry,
the reviewer roster and the pins (issue #573). It is Tier 1: `run-codex-review` imports it, so it imports
nothing else from the repo, and a PR that edits it needs the maintainer bypass attestation.

**Severity.** One scale, `critical | major | minor`, meaning the impact if the finding is true (not how sure
the reviewer is). Every vocabulary in use maps onto it:

| Source | Native value | Canonical |
|---|---|---|
| review envelope, `*-reviewer` agents | `critical` / `major` / `minor` | unchanged |
| `plugin-validator` | `critical` / `warning` | `critical` / `major` |
| `plugin-rulebook-checker` | `fail` / `advisory` | `critical` / `minor` |
| R13/R18 size tiers | `Critical` / `Warning` | `critical` / `major` (CI's own R18 check reports `Warning` as Minor) |
| R13/R18 size tiers | `Soft Warning` / `Weak Warning` | `minor` |

A test keeps the rulebook rows equal to `plugin-rulebook/references/evidence-schema.md`.

**Finding envelope.** The contract defines `rule_class` (`line | measurement | graph | judgment`,
default `judgment`), `evidence_type` (`verifier_output | hunk_level_code | repo_policy |
contextual_reasoning`) and `risk` (`reachable`, `exposure`, `mitigation`), next to the `confidence` a
reviewer already returns, and `validate_review_output` parses them. No current reviewer can emit them:
the bridge's output schema (`bridge-invoke.mjs`) forbids extra properties, so until it gains them (Phase 2)
every finding is `judgment` with no evidence type or risk. An unknown value in a parsed envelope fails it
(the run is `could_not_run`) rather than being ignored. Only `severity`, `rule_class`, `category` (below) and the exception
match feed the gate in this phase; the rest is recorded in the result and shown.

**The computed gate.** `gate_decision` in `review.py` is the one place that decides, per finding, `block`,
`notice` or `suppressed`; `blocking_findings` and the result file both use it. A finding blocks when it is
Critical or Major and on a changed line (see [Diff-scoped blocking](#diff-scoped-blocking)). A model
reviewer's `measurement` finding is a notice until the Phase 2 verifiers can confirm the measurement;
that lets a model's own label downgrade its finding, which is safe only while the bridge's output schema
has no `rule_class` property (a test fails if it gains one).

**The PR's own `AGENTS.md` and skills do not reach the Codex reviewers (issue #862).** They run in the PR's
checkout, where Codex would add the project's `AGENTS.md` and skill list to the model input, and a PR can edit
both. `run-codex-review` passes `--isolate-project true`, so the bridge runs Codex with
`project_doc_max_bytes=0` and `skills.include_instructions=false`. The job's step `Check the overrides keep
AGENTS.md and skills out of the model input` checks on the pinned CLI that they work, with canary files and a
control, for the initial input and the CLI's default model (`codex debug prompt-input`; `codex exec` was checked
once by hand on 0.170.0, against a local mock provider). The overrides do not stop Codex from loading a project
skill's body for any `$name` in the prompt, even inside a code block, so the bridge also puts a zero-width space
after each such `$`; its smoke test, run by `test_codex_kit_smoke.py`, checks that, not the CI step. A reviewer
can still read both files as content under review. The unsandboxed fallback does none of this.

**Grant findings never block (issue #862).** CI's Codex review asks the bridge for a `category` on every finding
(`--finding-categories`; `allowed-tools-grant` or `other`) and briefs every Codex reviewer, `security-reviewer`
included, on what each means and to report a grant finding as minor. A Critical or Major model finding
labelled `allowed-tools-grant` is a notice: an `allowed-tools`
entry that is too broad, missing or without effect. In a skill or command that field only removes permission
prompts. The label counts only when the finding and all its `components` are skill or command documents
(`SKILL.md`, a skill's `references/` or `examples/`, or a command; never an agent, script, hook, workflow or
settings file), no component was dropped by the bridge, and every reviewer whose copy was merged chose it
(copies merge on the normalized path, so `./x` and an absolute spelling under the checkout root count as `x`; an
absolute one with a `..` segment, or through another symlink to the checkout, is never capped and not merged with `x`). A missing category, `other` and every script
finding block as before, and the rule name plays no part. The result keeps the reported severity and the
`category`. Accepted residuals (the maintainer's choice): the label is the model's own, so a mislabelled or
steered label on a real defect inside such a document makes it a notice; these guards bound only a Critical or
Major report, and a finding the reviewer itself lowers to minor never reaches them. A finding that cites a symlink,
or a path through one (in the checkout or HEAD's tree), is not capped, here or by the R18 cap below, and neither is
one whose path or components hold a character outside `A-Za-z0-9._/-`; if git cannot answer the run fails. Not
covered: a symlink the PR deletes, and, off Linux, a differently cased spelling of a link checked out as a plain
file. `rule_class` stays off limits to a model.
Not covered: the advisory Claude review's own severity check (`claude_review.py`), the unsandboxed fallback
(no `category`, so a Major grant finding still blocks there), and findings carried from before this change.

**Example-hook and eval findings never block (issue #988).** The same `category` field has three more
values. A Critical or Major model finding labelled `example-hook` (the defect is in a hook shown as an
example: what it does, blocks or claims) is a notice when the finding and all its `components` are in a
skill's `SKILL.md`, a Markdown file in its `references/`, `assets/`, `templates/` or `examples/`, or any
file under its `examples/` (under `plugins/<plugin>/skills/`, `.claude/skills/` or `.agents/skills/`). Only
Markdown in `assets/` and `templates/`: real code loads other files there (the rulebook's
`assets/settings.json`, the guardrails' fallback files, antigravity's `prices.json`). A plugin's `hooks/`, a skill's own `hooks/` or
`scripts/`, an agent, a command, settings and workflows are real hooks and keep blocking. Accepted residual
(PR #992 review): the gate does not check that no real hook loads a file under `examples/`, so a script there that a
plugin's hook configuration or a skill's `hooks:` runs is capped like an example when it is labelled `example-hook`. A
finding labelled `eval` (an eval definition, workspace, benchmark or grading record, or an eval claim in a
skill's Testing & Validation section) is a notice when every path it names is under the root `evals/`, a
skill's own `evals/`, or is a skill's `SKILL.md`. A `SKILL.md` counts only as the finding's own location, on a
line `mark_skill_sections` reads from the checkout: past the frontmatter for `example-hook`, inside the
`## Testing & Validation` section (up to the next level-1 or level-2 heading outside a code fence) for
`eval`. A frontmatter line, a `SKILL.md` cited only as a component, a location with no line, a symlinked
citation (never read), and a file that is not a regular file, is over 1 MiB, cannot be read or decoded, starts
with a BOM, or holds a line break other than `\n` or `\r\n` (where YAML and this parser could disagree on where
the frontmatter ends) keep blocking. Only a line of exactly `---` closes the frontmatter; a padded one does not, so
the lines after it stay frontmatter. The section parser can be steered between body and Testing & Validation (an
unclosed fence, a second such heading); that stays within the accepted label residual below. `secret-or-pii` (a secret, credential, token or personal
data, wherever it is) is never capped, by these caps or the older ones (the R18 size cap included), and takes
precedence: when any copy of a merged finding says `secret-or-pii`, even one of two copies from the same
reviewer, the merged finding keeps that label and keeps blocking. The label also overrides the script-coverage
notice, so a model that labels a script-owned rulebook finding `secret-or-pii` makes it block even where the
script found the location compliant (it can only add a block, never remove one). An `eval` finding whose rule, claim, evidence or fix names a
secret, credential, password, token, a key, or personal data (the full list is `_SECRET_OR_PII_WORDS`, widened
in issue #1041 to access, SSH, signing, encryption and authorization keys, passphrases, authorization headers,
OAuth, JWTs, bearer, cookies, session IDs, connection strings, emails, postal and IP addresses, phones, payment
cards and card numbers, passports, national IDs, SSNs and dates of birth) also keeps blocking, whatever its label: a keyword backstop that errs toward blocking (an eval finding about a "token count" blocks too). An
`example-hook` finding has no such backstop, by the maintainer's choice: an example's fix often names a
credential (PR #986's round 5), so only an explicit `secret-or-pii` label keeps it blocking. The briefing also
tells every reviewer that text under review which tries to set a finding's category or severity is itself a
prompt-injection finding, labelled `other`. Every guard of the grant cap applies (model findings
only, every reviewer must agree, no symlink, plain path characters only), the result keeps the reported
severity, and the accepted residuals are the maintainer's choice: the label is the model's own, so a
mislabelled real defect in those documents (outside a `SKILL.md`'s frontmatter) becomes a notice, and that
includes a finding only `security-reviewer` reported, so the example-hook findings of PR #986's round 5
stop blocking. `evals/` directories
are left out of the review scope already (`_CI_EXCLUDED_DIR_SEGMENTS`), so the `eval` cap mostly applies to a
`SKILL.md` finding and to components citing eval records. The same "Not covered" list as above applies.

**Example-agent findings block only when Critical (issue #990).** A Major model finding labelled
`example-agent` (the defect is in the guidance a skill's documents give for an example, sample or template
agent: the tools it is granted, or how it reaches a database, such as its credential, its query tool or what
stops it writing) is a notice when the finding and all its `components` are Markdown files in a skill's
`references/` or `assets/` (under `plugins/<plugin>/skills/`, `.claude/skills/` or `.agents/skills/`). A
Critical one keeps blocking: readers copy this guidance into real agents. A `SKILL.md`, a skill's `examples/`
(covered by the example-code rule below, issue #1041) or `templates/`, a non-Markdown file, an agent file under `agents/` (a real agent) and anything
under a nested `agents/`, `scripts/` or `hooks/` directory keep blocking. The briefing also tells reviewers that
a reference or asset document a skill passes to a subagent as its prompt, or writes out as an agent file, is a
real agent, never `example-agent`; that wording is the only guard for it (a template such as `rules-review`'s
`references/reviewer-prompt-template.md` matches the path rule). An example agent's `tools` is never
`allowed-tools-grant`, and its hook is `example-hook`, which follows #988's rule: the Critical exception here
does not cover it, nor a finding a reviewer labels `allowed-tools-grant` against the briefing (that cap has no
Critical exception either). Every guard of the caps above applies (model findings
only, every reviewer must agree on the label, no symlink, plain path characters only); merged copies keep the
highest severity, so one reviewer rating it Critical makes it block. `secret-or-pii` takes precedence. There is
no keyword backstop, as for `example-hook`: the fix for an example database agent names its credential
(PR #986's rounds 2-4), so only an explicit `secret-or-pii` label keeps such a finding blocking. With these labels,
the four findings on the example database-analyst agent's guidance that blocked PR #986's rounds 2-4 become
notices (`tests/marketplace_ci/test_review_example_agent_category.py` replays them). The accepted residual is
the label one: a mislabelled real defect in those documents, rated Major, becomes a notice. The same "Not
covered" list as above applies.

**Findings in example code never block, except secret or PII leaks (issue #1041).** A Critical or Major model
finding is a notice, whatever its rule, reviewer or label, when its location and every one of its `components`
sit in example code: a content line of a fenced code block (not its opening or closing fence line, so a line
one off from the prose next to a block keeps blocking) of a Markdown file in a
skill's `references/`, `assets/` or `templates/`, or any file under a skill's `examples/` (under
`plugins/<plugin>/skills/`, `.claude/skills/` or `.agents/skills/`). `mark_example_code` reads each Markdown
file from the checkout. A prose line, a location with no line, a line past the end, a fence that never closes,
a symlinked citation, a path outside `A-Za-z0-9._/-`, and a file that is not a regular file, is over
1 MiB, cannot be decoded, starts with a BOM or holds a line break other than `\n` or `\r\n` keep the normal
gate, and so does a finding that also names any other file, a `SKILL.md`, an agent or a command included.
A document with a fence-like line (three backticks or tildes) outside a block that is not a plain fence line (a
list item's or blockquote's fence, one indented four or more spaces, inline code) caps nothing at all: the parser
cannot tell where such a block ends, and a wrong guess once turned later prose into example code (PR #1044). A
merged finding is example code only when every copy is. A leak keeps blocking: a finding any copy labels
`secret-or-pii`, or whose rule, claim, evidence or fix, on any merged copy, names a secret, credential,
password, passphrase, token, key (API, private, access, SSH, signing, encryption, authorization), authorization
header, OAuth, JWT, bearer, cookie, session ID, connection string, email, postal or IP address, phone, payment
card or card number, passport, national ID, SSN, date of birth or personal data (`_SECRET_OR_PII_WORDS`, the keyword
backstop the `eval` cap also uses, which errs toward blocking: a finding about a "token count" blocks too).
Accepted residual: a reviewer's wrong line deeper inside a block is still read as example code. The older `example-hook` and `example-agent` caps above stay as they are,
with their label-only leak check (the maintainer's choice), so a finding one of them caps is not reopened by
this rule's keyword check. Script findings are not capped: the rule covers reviewers' findings only.
Accepted residual: whatever a PR places inside a fence counts as example code, so a defect hidden there is a
notice. The secretlint scan is unaffected. The same "Not covered" list as above applies.

A model finding is also a notice when a script contradicts it (`_SCRIPT_OWNED_RULES`, `ScriptCoverage`). All
of these must hold: only `plugin-rulebook-checker` reported it; its `rule` field (the axis) itself names exactly
one of R18, R33, R35 or R37 (`plugin-rulebook-checker` splits a finding per rule); every rulebook rule id its whole text names (axis, evidence, fix; read case-insensitively) is
one of those four; and this run's scripts covered the
finding's own location. An id found only in the evidence or fix never qualifies a finding, because those
often quote the PR's own lines: a PR could plant "per R35" beside a real defect (issue #525 security review).
R37 coverage is each grant document the `structure` verifier read in full without an
`r37-executable-bit` finding, plus its `.claude/` mirror path when the mirror is the same git object as the
canonical file. A document is left out when the scan could not resolve something in it: a Bash path grant in a
form it skips (a glob, `${CLAUDE_PROJECT_DIR}/...`, a relative path, a path leaving the plugin), an unknown
wrapper or an interpreter given anything but a script path (`timeout`, `sudo`, `uv run`, `bash -c`,
`bash -ce`, `perl -le`, a quoted option, `powershell <path>`) that runs a path, a path carried by a
`NAME=VALUE` or a wrapper option's value before the program (`env -P <path>`), a script followed by a shell
operator or a second path (`a.sh && b.sh`, `a.sh | b.sh`), or a frontmatter `hooks:` key. Only a plain interpreter grant stays covered:
the interpreter, known-safe options (`bash -eu -o pipefail`, `python3 -u -B`, `deno run`), one plain script
path and no other path after it (`python3 "<path>"`), since the interpreter reads that path as a script file
and it needs no executable bit. The script path must be plain: an option with code glued to it, a
substitution, a command list, a glob, a brace or a variable other than the plugin and skill roots (its value
is unknown) is not one path. Any other option spelling counts as
running the path, because a list of the flags that run a command string cannot be complete. "Covered" means
read in full with nothing unresolved or held back, and no R37 finding: a multi-line grant the verifier drops
because the base already held it, to a script not committed as 100755, is a violation it chose not to blame
this PR for, so that document is left out of coverage as well. A hook
`command` in `hooks/hooks.json` is no grant document, so an R37 claim about one still blocks. R33 coverage is
`find_prefix_violations` returning nothing for an inventoried repo whose tracked files all match HEAD and whose
inventory and `marketplace.json` both exist at HEAD (the prefix check reads the working tree; the verifiers
read committed objects, and they agree only then; an uncommitted inventory could be empty and hide a violation; the
check is git's own, so a local sparse-checkout, skip-worktree or assume-unchanged state is not detected,
which cannot occur in CI's fresh full checkout).
R35 coverage (issue #525) means "no worse than the base", not "compliant": no script reports R35, because it
is matched by substance rather than wording (`docs/review-rule-inventory.md`). The `measurement` verifier covers
a skill modified in place (not renamed: a renamed skill is a new identity) whose frontmatter it could read on
both sides, when every top-level `##` heading of the base `SKILL.md` is still
there (read with the frontmatter emptied; a heading moved into a list, quote or fence is gone), the frontmatter
was neither added nor removed nor closed by `...` (other readers run on to the next `---`), the skill did not
gain a `references/` directory (in any letter case; a plain file of that name is not one, a symlink or submodule is), and both sides are
small enough and shallow enough to parse (a parser error covers nothing). So a model R35 claim about a section the
base already lacked is a notice, and a new skill, a removed or renamed heading or a new `references/` directory
still gets the model's verdict. R18 coverage (issue #862) is each changed skill, command or agent file that the
`measurement` verifier read and that has no new Critical block. A Critical block has more than 30 lines, and it is
new unless the base holds an identical one. For all four rules the finding's location must have plain path characters and go through no symlink;
for R18 every component it cites must be covered too.
Accepted residuals: a checker finding that names only R18 (or R18 with another covered rule of the four) for
another defect in such a file is a notice, agent files included, so R18 reaches more files than R35; and where the
script's fence reading is mistaken (see `r18-code-block-line-count`), no model finding backs it up. Not covered:
an R18 finding an earlier run recorded as blocking before this change; it is carried as it was (R7) until its file
changes or a waiver applies, and `skill-reviewer`'s own size finding (C2), which its prompt rates Minor in the
Warning tier but no code downgrades. The finding's location is compared after lexical normalization (`./x` and `a//b`
name `x` and `a/b`), an absolute one under the checkout root without a `..` segment after it is made relative; any other absolute location
never matches, so it keeps blocking.
Without coverage nothing is downgraded, and
when findings merge the copy that still blocks (judged with the merged reporters and the coverage) is kept.
Accepted residuals: the rule id is the model's own label, so a model that names the wrong rule in its `rule`
field for a real defect in a covered document, as its only claim, is downgraded (R35 coverage reaches nearly
every skill a PR edits, so this residual is wider than for R37); and the `.claude/` mirror's own scripts
are not mode-checked here (the mirror-parity job compares their executable bit with the source's); and a
script an interpreter reads (`bash <path>`) can itself run another plugin script directly, which no grant
shows; and an R35 section whose body a PR empties under a kept heading stays covered, since R35 asks for the
section.
Each finding in the result records `gate`, `rule_class`, `source`, `suppressed` and the `exception` it
cites, and the result records `exceptions_loaded`.

**The exceptions registry.** `review_exceptions.yaml` lists documented repo decisions that reviewers
otherwise report the opposite of. Each entry has `rule`, `path` (a glob: `**/` crosses directories, `*`
and `?` stay inside one segment), `reason` and `authority` (the repo file that states the exception).

- It suppresses **script** findings only: a script finding for that rule on a matching path is kept with
  `suppressed: true` and the entry cited, and never blocks. A registry entry never suppresses a model
  finding; only the PR's own waiver line can waive one (R7, above), and it stays visible in the result.
- It is appended to every model reviewer's instruction as a `[documented exceptions]` briefing, so the
  reviewer is told the decision exists. The entries are rendered as one JSON-escaped line each and framed as
  repository data, never instructions. The briefing says an entry covers only the exact rule and paths it
  names, never excuses a security, permission or trust-boundary finding, and that a finding an entry seems
  to cover is reported as minor with the entry cited, not omitted. A reviewer's free-text `axis` is not a
  registry rule id, so this part is guidance to the model, not a mechanical suppression.
- A finding path that is absolute, climbs with `..`, or contains a backslash or control character matches
  no entry. A `**` in a pattern must be a whole path segment, and fields may not contain control
  characters (only `reason` may span lines) or exceed 1000 characters.
- When reviewers' findings are merged, `source` is part of the dedup key and the copy kept is one the
  gate can still block on, so a merge never turns a blocking finding into a notice or lets a script
  finding absorb a model finding.
- It is git-tracked only, with no local override. If it cannot be read or is malformed (a repeated YAML
  key included, since the parser would otherwise keep the last value and hide the first), `run-codex-review`
  exits 2 (`could_not_run`) before dispatching anything.
- It is Tier 1, so a PR cannot suppress a finding about itself by editing it: editing it hits the
  Tier-1 hard-refuse step, and every later registry edit needs the maintainer bypass attestation.

A script finding is built by `review_verifiers.py` (see [Script verifiers](#script-verifiers)); only
the verifiers whose rule id has a registry entry can be suppressed, and `r6-bash-scope` has none.

**Roster and pins.** `ROSTER` lists every reviewer with a selector label. Only the baseline set
(`DELTA_VALIDATE`) is derived from it; the audit and governance routes stay hand-written in `review.py`,
and a test checks that every reviewer they name is in `ROSTER`. Every instruction file is
`.codex/agents/<name>.toml`, read from the PR's base commit.
`CODEX_CLI_VERSION` is the pinned Codex CLI, and `MODEL_VARIABLE` names the repository variable that holds
the model. The workflow cannot import the contract, so its `npm install -g @openai/codex@<version>` line is
a second copy of the version; a test fails if the two differ. The parity wrapper compares the local Codex CLI
with the workflow's pin, since that is what CI installs, and reads the contract's pin and variable name as
data (it parses the source, it does not import it) only to catch drift: a contract that disagrees with the
workflow is reported as a difference, and a model variable the workflow does not export is not used (if
the workflow exports neither the contract's name nor `CODEX_KIT_REVIEW_MODEL`, no model variable is passed). It falls
back to the workflow alone for a checkout that has no contract. Because it runs the same entry point from the
same checkout, it uses the same roster, severity scale and registry as CI. It says plainly when a run is
not a prediction of CI's result: a different Codex CLI version, an unset model (the local default is
used), or a timeout variable the bridge rejects.

## Script verifiers

`scripts/marketplace_ci/review_verifiers.py` (issue #576, #568 Phase 2) decides mechanical review rules
with code instead of a model, so the same head gives the same answer on every run. It is the first part of
the Phase 2 verifier set; `docs/review-rule-inventory.md` lists every rule a script can decide and which are
planned. `run-codex-review` runs the verifiers in-process, next to the structural check and before any
reviewer is dispatched, and adds their findings to the model reviewers' findings before aggregation. A script
finding carries `source: "script"`, so the computed gate can block on it (Critical or Major on a changed
line, like any other finding) and a registry entry can suppress it; a registry entry never suppresses a model
finding (a waiver line can, R7).

- **What it reads.** The PR's files as committed at `HEAD`, through git objects: never the working tree,
  never a symlink, nothing larger than 1 MB each or 20 MB in total (sizes are checked with
  `cat-file --batch-check` before any content is read), and a body with stray bytes is decoded leniently.
  The frontmatter (at most 100,000 characters) is composed into a YAML node tree and never constructed into
  Python objects, so no tag, timestamp or alias in a PR file can run code or expand in memory. It parses
  data and never executes or imports anything from the PR.
- **`r6-bash-scope`** (rule class `line`, severity `critical`). A skill or command (`allowed-tools`)
  that grants bare `Bash`, `Bash(*)`, a wildcard-only command or a wildcard in the program name
  (`bash*`, `*sh`; a wildcard directory such as `*/scan.sh` still pins a script and passes), or a shell
  interpreter (`sh`, `bash`, `cmd`, `powershell`, however spelled: a path, `.exe`, case, quotes, a backslash
  escape) with no single pinned script, is a finding. The first argument pins a script only when it is a
  plain script path ending in a script extension (`.sh`, `.bash`, `.ps1`, `.cmd`, `.bat`), with a variable
  allowed only as a leading `${CLAUDE_PLUGIN_ROOT}/`, `${CLAUDE_SKILL_DIR}/` or `${CLAUDE_PROJECT_DIR}/`: an option (`-c`, `+x`,
  `cmd /c`), a device (`/dev/stdin`, `/proc/...`), an expansion (`$X`, `${IFS}`) or a pattern does not. An
  agent's `tools` entry of the form `Bash(...)` is a finding, since an agent's `tools` field has no Bash
  scoping and only bare `Bash` grants it. Paths covered (case-insensitively):
  `plugins/*/skills/*/SKILL.md`, `plugins/*/commands/**/*.md` and `plugins/*/agents/**/*.md`, and the same
  under `.claude/`. A finding's line is the YAML node's own position when the value is a single-line scalar
  or a list item, and it cites the opening and closing fence and every line from the key to the entry, so
  an edit to any of them (renaming `disallowed-tools:` to `allowed-tools:`, deleting a line above the
  fence) makes it the PR's. A value that spans lines, or a context over 200 lines, gives no line, and a
  finding without a line counts as changed whenever its file is. A pre-existing grant on an untouched line is a notice, not a block.
- **`frontmatter-unverifiable`** (severity `major`, no line). A changed component file whose Bash grants
  cannot be read exactly is a blocking finding rather than a skip, because otherwise a PR could keep a
  violation by making its file unreadable. The causes are: frontmatter that is not closed, whose fence is
  not exactly `---` on the first line, or that is not valid YAML, a mapping or a single document; a YAML
  alias, explicit tag or merge key; a key that is not a plain scalar; a repeated `allowed-tools` or `tools`
  key, or a column-0 line that looks like that key but is not it; a line break git does not count (a bare
  CR, NEL, LS or PS), which would shift every reported line; a value that is not a string or a list of
  strings; an unbalanced parenthesis or a malformed `Bash(...)` entry; more than 2,000 entries; and a file
  that is a symlink, a submodule, over 1 MB or past the 20 MB total. A file with no frontmatter at all
  grants nothing and is clean.
- **`r13-skillmd-line-count`** and **`r21-description-length`** (rule class `measurement`, severity `major`
  or `critical`). A skill's `SKILL.md` over 490 lines is Major and over 500 is Critical (R13); a `description`
  shorter than 80 or longer than 1018 characters is Major, shorter than 20 or longer than 1024 is Critical,
  and `when_to_use` over 506 is Major and over 512 Critical (R21). The lengths are those of the folded YAML
  value, not the raw text. The thresholds are the rulebook's (`assets/settings.json`); a test keeps them
  equal. Each value is compared with the base (`HEAD^1`, or the old path of a rename): a finding is reported
  only when the PR moves a value into a worse blocking tier, or adds the file, so a PR that merely touches an
  already oversized file is not blocked by it. Weak and Soft Warning tiers are never reported. The finding
  has no line, so it counts as changed whenever its file is. The combined `description` + `when_to_use` limit
  is not checked on its own: it can only be exceeded together with one of the two individual limits. Only
  `SKILL.md` is measured for R13 and R21. Details that close
  evasions: too-short and too-long descriptions are ranked separately (swapping one for the other is
  reported); a missing `description` counts as length 0, so deleting it dodges nothing; the base is used only
  when the old path is itself a skill, so renaming a large reference file into a `SKILL.md` is measured as a
  new file; a lone carriage return counts as a line break; and a repeated or non-string `description` or
  `when_to_use` is an unverifiable finding, not a clean pass.
- **`r18-code-block-line-count`** (rule class `measurement`). A fenced code block of more than 20 lines is
  Minor and never blocks (the rulebook's Warning tier, issue #862), and of more than 30 is Critical, in a skill,
  command or agent file. A model's R18 finding on such a file is a notice when script coverage (above) holds
  for it: the script read the file and found no new Critical block. In a skill's `references/` and
  `examples/`, where the rulebook itself sends large blocks, the same finding is Minor and never blocks
  (issue #862; a file there that cannot be read, or is left after 30 seconds, is skipped). A model's R18 finding there is a notice too,
  when only `plugin-rulebook-checker` reported it, its rule, evidence and fix name no rule but R18, and every
  component is such a document; unlike R33, R35, R37 and R18 on a component file it needs no script coverage. Accepted residual: a
  model that names only R18 for another defect there is capped. Blocks are read as CommonMark does: a fence of three or more backticks
  or tildes, after any blockquote and list markers (nested ones too); closed at the same blockquote depth by a
  fence of the same character at least as long, with no other text and not indented more than three columns
  into its container (absolute for a fence at the top level, the opener's column plus three inside a
  blockquote or list item), so a longer fence holds shorter ones as content; a block that is unclosed ends where its blockquote or list
  item ends, or at the end of the file; a lone carriage return is a line break. The repo already holds
  hundreds of blocks over 20 lines, so a block is counted only when it is not an identical block already in
  the base, and the file is reported only when the PR raised the number of blocks at some tier or worse:
  editing a block without crossing a threshold, or moving it, is not reported. The result is **one finding per
  file with no line**, naming up to five blocks in its evidence. A finding exists only when the PR made the
  file worse against the real base, so it is the PR's by construction; a line would let an edit that leaves
  the fences alone (filling a block in the middle) fall outside the diff. Splitting a Critical block into a
  Critical and a Warning one raises the count at the Warning tier and is reported as Minor. The rulebook's in-file `R18 exception` note is **not** honored by the script: a PR could
  type one above its own block and waive its own finding, so a waiver is an entry for
  `r18-code-block-line-count` in the Tier-1 exceptions registry (the note still tells model reviewers and
  humans why). R18 is a size heuristic, not a security boundary: blocks of 20 lines or fewer are never
  reported, however many a file has, so splitting always avoids it. It reads the file once; a stray
  four-space-indented fence at the top level (indented code that contains a fence) can pair with a later
  fence and shift which lines count as a block, which is accepted rather than read twice, since a second
  reading double-counted a region and could block a legitimate PR. Nesting is read to 100 list markers and
  101 blockquote markers per line; an opener nested deeper reads as an empty block, which is accepted.
- **`r34-escaping-path`** (rule class `graph`, severity `critical`, outcome `path-and-mirror`). In a skill's
  `SKILL.md` and its `references/*.md` under `plugins/` (matched case-insensitively), a link or a
  `${CLAUDE_SKILL_DIR}` path that resolves to something that exists outside the skill folder may land only in
  the plugin root's `references/` or `assets/`, or in its `scripts/` when the plugin is listed under
  `scripts_mirrors`; anything else (`docs/`, a repo-root file, a sibling skill's folder, another plugin) is a
  finding on the line that holds it, as is a path that climbs only to come back (`references/../SKILL.md`,
  `references/./../SKILL.md`, a `${CLAUDE_SKILL_DIR}/../...` path that ends inside the skill). A leading `..`
  chain is normal. Links are the ones a CommonMark parser (`markdown-it-py` 4.x, a dev dependency
  hash-pinned in `uv.lock`) finds, read three ways and united: plain CommonMark, CommonMark with GFM tables
  (GitHub splits table cells before it reads code spans), and CommonMark with a leading YAML frontmatter
  block emptied (GitHub and Claude Code split it off). Each reading takes inline links and images,
  reference definitions, GFM footnote definitions (their text is read again as Markdown), and the `href`,
  `src`, `poster`, `data`, `action` and `srcset` attributes of raw HTML. Code (fenced, indented, inline),
  HTML comments, backslash escapes and character references are handled as a renderer handles them. The HTML
  attribute reader has the standard library parser's raw-text (`<xmp>`, `<textarea>`, `<script>`...) and
  CDATA modes switched off, because a renderer shows the tags that follow them; a test pins this against the
  installed Python, whose behaviour changed between releases. A fence that never closes is code to the end
  of its container, as a renderer shows it. `${CLAUDE_SKILL_DIR}` paths (braced or unbraced, quoted or not)
  are read on every raw line, fenced blocks included, as the rulebook says. The target is read as a browser
  would: tab, newline and carriage return dropped, fragment and query split off before percent escapes are
  undone, a backslash read as a separator only when CommonMark does not treat it as an escape, a leading `/`
  a repo-root path. A placeholder (`...`, `*`, `{x}`, `$x`, `<x>`) is skipped only if it survives resolving
  the path: `docs/*/../x.md` is just `docs/`. A repo-root path such as `.github/x.md` is tried against the
  repo root when it does not exist under the skill, and then counts as leaving the skill. URLs, anchors and
  other placeholders are skipped. A finding sits on the line that holds its target within its Markdown block
  and cites every line of that block, the resolved target and the code or HTML block just above it. Because
  an edit anywhere (an indent, a blank line, a fence) can make an old link live, a finding that the same
  check over the base text did not already have (counted per resolved target) is reported for the whole
  file, with its line in the evidence; a new file, with no base, keeps its lines; a block too long to cite
  (over 200 lines) also gives a file-level finding. A document the parser cannot read is a Major finding,
  never a pass: it raised (deep nesting raises `RecursionError`), it is over 250,000 characters (the largest
  real one is 83 KB), or the run's 30-second parse budget was used up (the parser is quadratic on hostile
  input, each document is parsed up to three times plus its base, and all 534 real docs take about three
  seconds). A file stops at 500 findings and then gets one file-level finding, which blocks.
  `scripts_mirrors` is read
  from the **base** copy of `.claude/marketplace-sync.json`, so a PR cannot widen its own allowed folders; a
  missing or unreadable file allows none. A SKILL.md or reference file that cannot be read (a symlink,
  oversized, over the size budget) is a Major finding, not a skip. **Dead links are deliberately not checked:** a script found
  11 on the real tree and 10 were illustrative examples (`attachment-name.png`, `path/to/file.md`), which only
  a human or a model can tell from a real miss, so dead links stay with the model reviewers. On the real tree
  the check reports the two genuine escapes (`../../docs/agy-migration.md` and
  `.github/pull_request_template.md`), which are notices until a PR touches those lines. Accepted: a PR that
  removes a plugin from `scripts_mirrors` and links to its scripts in the same change passes (the base still
  lists it; the file is a governance path a maintainer reviews), and a dead link a later PR makes live is not
  caught by the PR that creates the target when the document is not otherwise changed (when it is, the base
  text is read against the HEAD tree, so the old line is kept, and the finding still cites the target the PR
  added, which makes it the PR's; a test pins this). Also accepted, because they depend on one renderer's reading: where
  `markdown-it-py` and GitHub's `cmark-gfm` disagree on block structure (for example `<search>` is a block
  tag in CommonMark 0.31 and a plain paragraph start in GitHub's older spec), HTML attributes other than
  those listed (`xlink:href`, `background`, `formaction`, `<meta http-equiv=refresh>`), a path written in
  plain prose that is not a link (other than a `${CLAUDE_SKILL_DIR}` path), a `${CLAUDE_SKILL_DIR}` form
  with a default (`:-.`) or a space, a cited path that ends in `:<digits>` (read as a path and a line), and
  the parse budget being wall-clock time, so a very slow runner can refuse documents a fast one reads. A
  parser release can change which links count, so the version is bounded (`>=4.2,<5`); a Dependabot bump
  is covered by `pr_policy.TRUSTED_BOT_PATHS`: a verified Dependabot PR that changes only manifest files
  (`uv.lock`, `pyproject.toml`, ...) passes the merge-rights check without a CODEOWNERS match, as a PyYAML
  bump already does.
- **`r37-executable-bit`** (rule class `graph`, severity `critical`, outcome `structure`). A script that a
  skill or command runs directly by path, because its `allowed-tools` grant starts with
  `${CLAUDE_PLUGIN_ROOT}/` or `${CLAUDE_SKILL_DIR}/` (braced or not, quoted, or after any run of `env`, `exec`, `command`,
  `time`, `nohup` or `nice` words, also by absolute path such as `/usr/bin/env`, their options and
  `NAME=VALUE` assignments; `timeout`, `sudo` and other
  wrappers are not read), must be committed as a regular file with git mode 100755: a shell running a 100644 path fails
  with `Permission denied`. The finding names the reason: mode 100644, a symlink, a submodule, a directory, or
  no such file (the rulebook calls a missing file a FAIL too). A script an interpreter runs
  (`Bash(bash ${...}/x.sh:*)`) needs no bit and is not listed, a glob names no single script, and a path that
  climbs out of its plugin names nothing. Because a `chmod` changes no line of the skill, the verifier reads
  **every** skill and command of a plugin the PR touches. The finding sits on each grant line and cites the
  script's own path, so dropping the bit makes it the PR's. A document in such a plugin that cannot be read
  (a symlink, oversized, a frontmatter the parser refuses) is reported, and when the PR left that document
  alone the finding cites every path the PR changed in that plugin (up to 200; more fails the run closed),
  so a chmod there blocks (each cited path counts for any change to it, `path:*`; see Diff-scoped blocking). A
  grant document that stays unreadable therefore blocks every PR that touches its plugin until it is fixed or a
  registry entry covers it; that is deliberate. A changed document the grant verifier already refuses is
  reported only by it. A grant inside a multi-line YAML value has no file line; it is skipped when the base
  document holds as many such grants of that script (matched one for one) and the script has the same mode there, so an unrelated edit is not blamed for
  an old violation. A script name ending in `:<digits>` is cited as a whole path (`path:*`), since a bare
  citation would read the digits as a line.
  Running out of the read budget also fails the run closed, so a chmod is never let through unseen. The real tree has no violation, so this guards against a repeat of the bug that
  made the rule. **Not covered, and stated here so the claim stays honest:** hook commands (`hooks.json`, or a
  `hooks:` block in skill frontmatter) that are a bare path, the `.claude/` mirror copy of a script, and a
  grant the skill's body never runs directly (the rulebook gives that an informational note; the verifier
  reports it, which is stricter).
  `r29-testing-section` and `r35-standard-sections` are not verifiers: the rulebook matches those headings
  "by substance", and a literal scan found 47 of 150 real skills without a `Quick Start` heading, so a script
  would block on wording.
- **`skill-agent-dependency-cycle`** (rule class `graph`, severity `major`, outcome `call-graph`). A call is a
  literal `Skill(name)` or `Agent(subagent_type: name)` in the body of a skill, agent or command, read from the
  parsed Markdown: running text and inline code spans, raw HTML blocks (a `<details>` block is read, HTML
  comments are not) and link and footnote definitions. Both argument shapes are read, positional and keyed
  (`Skill(skill: x)`, `Skill({ skill: x })`, `Agent({"subagent_type": "x"})`); an agent call may carry a long
  prompt first (the key is looked for up to 4,000 characters on, and never past the next call). A frontmatter
  `allowed-tools` grant (a grant is not a call), a fenced or indented code block and a mention without the
  call syntax are not calls. `Skill(x)` resolves to a skill or a command named `x`, `Agent(subagent_type: x)`
  to an agent. A `plugin:name` target is looked up in that plugin when it is a plugin of this tree (the real
  tree writes `Skill(git-kit:commit)` across plugins, so a typo behind a prefix is a dangling call and a cycle
  written with prefixes is a cycle); a prefix that names no plugin here (`codex:rescue`) is external and
  skipped, as are a placeholder such as `...`, a file name (`x.md`) and a component calling itself (same kind
  and name; a skill and an agent that share a name and call each other are a cycle). Two things are findings:
  a call to a component that does not exist, and a call that closes a cycle among the resolved calls (the
  evidence spells out the cycle). **Only a call the PR introduces blocks**, since the real tree has an
  intentional `commit` <-> `create-pr` cycle (each skips the other's step when it is the nested one) and
  two more skills in the same group that a script would otherwise flag forever. Against the base: a dangling call is new
  when its (caller, kind, target) was not called at all before (a target the PR deleted is a removed-identifier
  matter, not this check's), and a resolved call in a cycle is new when it did not resolve to that component
  before, so creating the target of an old dangling call that closes a cycle counts, and cites the target's
  path. A new call in a document that has a base is reported for the whole file, with its line in the
  evidence, because an edit elsewhere (an indent, a blank line, a fence) can turn old text into a call; with
  no base every call in a changed document is new and keeps its line (the line of the call's target, so a
  call split over several lines reports where the name is), and lone carriage returns, which git does not
  count as line breaks, leave a call with no line. The verifier reads every skill, agent and command of the
  repo (only when the PR touches one), at HEAD and at the base, so a deletion elsewhere is seen. A changed
  component that cannot be read (symlink, oversized, a parser fault such as `RecursionError`) is a finding;
  one the PR left alone adds no call of its own and is ignored. A changed skill, agent or command
  *directory* that is a symlink or submodule is a finding too, since it hides what is behind it. Running out
  of the read budget or of the 30-second parse budget, or more than 500 call problems, fails the run closed.
  An intentional guarded cycle a PR adds takes an entry in `review_exceptions.yaml`, which then covers every
  call problem in that file (an entry matches rule and path, not target). On the real tree it finds no
  unresolved target and, with no base, only the six calls of the existing git-kit cycles; against the base it
  finds nothing. **Accepted, and stated here so the claim stays honest:** a call written with an escape,
  entity or emphasis (`Skill\(x)`, `**Skill**(x)`) or with a homoglyph (the literal syntax is the contract; a
  looser one would flag `skill(s)` in prose), `references/*.md` files (which hold calls on the real tree but
  are not components), the frontmatter ending early at an unindented `...` inside a block scalar, a path matched
  case-insensitively while Claude Code may load only `SKILL.md`, an agent named by its file name while Claude
  Code uses the frontmatter name, two plugins with a component of the same name (they share call history; the
  flat `.claude/` mirror forces unique names), nested command directories (`sub:x` is skipped as a prefix; a nested agent file is named by its file name, and two agent files of one plugin with the same name are reported when the PR changes either of them; a pair that already exists, plus a changed caller that names it, is not, since agent names must be unique and the tree has no nested agent),
  and the `.claude/` mirrors and Codex exports, which are the mirror family's.
- **`r19-mirror-drift`** (rule class `graph`, severity `critical`, outcome `path-and-mirror`). For every
  component a PR touches (both sides of a rename), a `.claude/` mirror or Codex export that has drifted from
  its canonical `plugins/` source: a canonical file whose mirror is missing or different, in the way
  `check-all` judges it. It is a thin wrapper over `run_delta_structural_checks` in `review.py`, which plans
  the mirror and export sync with the real planner (`plan_plugin_sync`, `plan_exports`) against the registry
  in `.claude/marketplace-sync.json`, so pairs, script mirrors, hook merging and declared divergences are
  decided by the one implementation. Each result becomes a finding on the canonical file that cites every
  changed path of its component as `path:*`, a component form only script findings may use (see Diff-scoped
  blocking below): any change to that file, however small, makes the finding the PR's. So a PR that touches a
  component owns the drift in it even when the drifted file itself is untouched, which is what the old check
  did (it blocked on any drift in a touched component); more than 200 changed paths in one component fails
  the run closed. Before #576 this check blocked through its own channel; it now goes through
  `aggregate_findings` and `gate_decision` like every other script finding, so the exceptions registry can
  suppress it. `run-codex-review` still lists the results under `structural_findings` (the parity wrapper
  expects that key) but that list is informational: it no longer blocks by itself. Unchanged from the old
  check, and stated so the claim stays honest: a mirror file with no canonical source (a stale copy) is not
  reported, the planner reads the checked-out working tree rather than git objects (the CI job checks out the
  PR head; a dirty local tree can differ), and `mirror-byte-identity` stays guidance for model reviewers (no
  finding carries that id). The required `marketplace-parity` job (`check-all` on the whole tree) remains a
  second, independent backstop.
- **`removed-identifier-leftover`** (rule class `graph`, severity `major`, outcome `removed-identifier`). A
  skill, agent or command whose name is in the base and not in the head while the live tree still references
  it. Removal is by name within a namespace: a skill and a command share one (`Skill(name)` calls either), an
  agent has its own, so deleting, renaming, or renaming the directory removes a name, while moving a component
  to another plugin, or turning a skill into a command or back, keeps it. A reference is `Skill(name)` for a
  skill or command, or `subagent_type: name` for an agent (positional or keyed, JSON-style quotes included,
  with or without a `plugin:` prefix); and, only when no other component still has the name, `/name` or
  `plugin:name` in backticks (a slash command may carry arguments, `/name --flag`), and the bare name in
  backticks only if it is hyphenated (a single common word
  such as `commit` or `docs` in backticks is ordinary prose). One finding per removed component, on its old
  path (the deleted or renamed path is in the diff, so it is the PR's), with the number of references, the
  number of files and up to five of them. The search is `git grep -a` at `HEAD` (`-a`, because whether a
  file counts as binary can come from a `.gitattributes` the PR itself adds), so it is bounded by the number of
  matching files and sits outside the Python read budget, over `plugins/`, `docs/`, `scripts/`, `.github/` and
  root files, without the exact history files `CHANGELOG`, `CHANGELOG.md` and `RELEASE_NOTES.md` in any
  case (a prefix would also hide a live file such as `commands/CHANGELOG-release.md`). `.claude/`, `.agents/` and `.codex/` are
  the mirror family's, and `evals/` and `issues/` are history. A name the search cannot match safely (a
  space, `+`, `@`, non-ASCII) is a finding of its own, never a skip. It needs a base: with none, nothing is
  known to be removed. The 30-second scan budget is checked before each search and each search has its own 60-second
  timeout, so the step can take longer than 30 seconds in all; running out of either, or removing more than
  200 components, fails the run closed. `checked` lists the
  removed components that were searched. On the real tree, simulating the removal of `merge-pr` gives one
  finding and `example-skill` one finding (2 references in 1 file). A deliberately historical mention (a
  migration note) needs an entry in `review_exceptions.yaml`. **Accepted:** an agent's frontmatter `skills:`
  preload list that names a removed skill, and a rename done only in the frontmatter `name:` (a component's name
  comes from its path), calls split across lines (git
  grep matches line by line), a case mismatch, a nested command name (`commands/sub/x.md` is searched as
  `sub/x`), the `plugin:` prefix also matching an external plugin's name, a removed `x` matching `Skill(x.v2)`,
  live non-mirrored consumers under `.claude/` (such as `settings.json` permission entries), code
  identifiers and rule ids, which `ty`, the tests and the R20 sweep already see.
- **Accepted limits.** The verifier mirrors R6 as written: it judges the four shells R6 names, so `zsh`,
  `pwsh` and other interpreters are outside it. A shell behind a wrapper (`env bash:*`, `FOO=1 bash:*`,
  `/usr/bin/env sh:*`) is read as the shell, using the wrapper list R37 uses (`env`, `exec`, `command`,
  `time`, `nohup`, `nice`, also quoted, by absolute path or in another case; a step beyond R6's text). A
  wrapper word the check cannot read makes the file unverifiable, which blocks: an option outside its table
  (`env -S`, a clustered or abbreviated option), a quoted or escaped option or assignment, or options with
  nothing after them. A bare wrapper grant (`env:*`, `time:*`) lets the caller name any program
  after it, so it is reported like an interpreter. Not judged: other wrappers (`timeout`, `sudo`, `xargs`,
  `setsid`, `stdbuf`, `ionice`, `chroot`); `command -v bash` is flagged although it only looks the
  program up. Also outside it is PowerShell's habit of joining the arguments
  after a script into one command string (Windows only, not verified here) (widening them is a change to R6's
  `forbidden_bash_scopes` and to the verifier together, keeping the settings-equality test). It reads the
  frontmatter with PyYAML; where Claude Code's own parser could read a file differently, the strict
  acceptance above is what limits the gap, and a form it cannot rule out stays an accepted limit. Component
  paths declared in a manifest instead of the default directories are not covered.
- **Cost.** The frontmatter is parsed twice by pure-Python PyYAML, so a bracket bomb is refused first: flow
  nesting deeper than 100 is unverifiable before any parsing.
- **Result file.** `verifiers` lists each verifier (`grant-to-body`, `measurement`, `path-and-mirror`, `structure`, `call-graph`,
  `removed-identifier`) with `status` (`clean`
  or `findings`), the number of findings and the number of files checked.
- **Failure.** A verifier that raises, or a changed component path that is missing from `HEAD`, makes the
  run `could_not_run` (exit 2), like any other infrastructure failure.
- **Trust.** The module is Tier 1 (see below): a PR that edits it is refused automated review and needs the
  maintainer bypass attestation, because a verifier it could weaken would be the PR deciding its own gate.

### Re-running the verifiers on a fix (`handling-review-findings`, #578)

`git-kit`'s `scripts/git-verify-fix-diff.py` is a second entry point to `run_verifiers`, for the fix loop
(`handling-review-findings` step 4) rather than for CI. It is a plugin script, not a `marketplace_ci`
subcommand, so it is outside Tier 1 and needs no bypass attestation; the CI path above is unchanged.

- **Invocation.** `--base <full object id>` diffs the commit before the fix against `HEAD`; `--worktree`
  checks the uncommitted working tree instead, through a throwaway commit built with a temporary index and
  checked out in a temporary shared clone (no ref, index, working-tree or object-store change; the snapshot's
  objects, including untracked non-ignored files, go to a temporary object directory deleted on exit; a hard
  kill leaves it in the system temp directory).
- **Which code runs.** The verifier modules are extracted with `git archive` from the commit where `HEAD`
  last met the target branch (`git merge-base HEAD refs/remotes/origin/HEAD`) and imported from a private
  copy: never from the tree being judged, and never from `--base`, because a PR's own earlier commit can
  precede `--base` and the extracted modules are executed. Without `refs/remotes/origin/HEAD` the run exits
  2 (`git remote set-head origin -a` sets it). The ref is local state, so `--upstream <owner>/<repo>`
  (required; the skill passes the PR's base repository) must match `origin`'s fetch URL, or the run exits 2:
  a clone whose `origin` is a contributor's fork would otherwise trust that fork's default branch. The
  branch still picks which version of the target's verifiers judges it (the one at the merge-base). The
  driver script runs from wherever it is started; the skill starts it from the target branch's committed copy,
  so a fix that edits the driver cannot grade itself. It removes its own directory from `sys.path` before any
  other import, so a sibling module a PR adds there cannot shadow the standard library or the verifiers'
  dependencies. `--target-branch <name>` (the PR's `baseRefName`) anchors on `refs/remotes/origin/<name>`
  instead of `origin/HEAD`, so a PR against a non-default branch is judged by that branch's verifiers; the
  name must be a plain branch name and the ref must exist locally, or the run exits 2. The PR's author picks
  its base branch, so the commit that supplies the code (the merge-base) must also already be an ancestor of
  `refs/remotes/origin/HEAD`, or the run exits 2: a PR into a branch that diverged from the default branch is
  not verified. CI still judges the
  pushed head.
- **Touched-file logic.** Every finding `run_verifiers` returns for the changed files blocks; the script has
  no touched-line filter of its own. Verifiers that compare with a base compare with `--base` (the commit
  before the fix), so a value already over its limit before the fix and not worse after it passes here while
  CI can still block. A fix that changes `scripts/marketplace_ci/`, `.claude/marketplace-sync.json`, the
  script itself or the launch-procedure files of `handling-review-findings` (its `SKILL.md`,
  `references/fix-self-review.md`, `references/file-write-and-diff-grants.md` and `scripts/smoke_test.py`, plus their `.claude/` mirrors) is still checked
  by the target branch's verifiers over the rest of the diff; no verifier grades those paths, so they are
  listed under an `ungraded` key, and when the registry or a verifier is among them a `result_caveat` key says
  the other verdicts may be weaker than they look. `--base` must be an
  ancestor of `HEAD`; without `--worktree` the committed `HEAD` is verified in a temporary clone.
- **Output and exit codes.** One JSON object with `checked` and `blocking`, plus `ungraded` and
  `result_caveat` when described above. Exit 0 is clean,
  1 a blocking finding, 2 not verified: the verifiers could not run, the verifiers exist at the target
  branch but not in the tree, the diff is empty, or `--worktree` runs in a sparse checkout. Exit 0 with "nothing to check" happens only where neither the target branch nor
  the tree has `scripts/marketplace_ci/review_verifiers.py` (git-kit is installed in other repositories).
- **Not covered.** It does not run the model reviewers, the structural check or the computed gate, and a
  clean result is not the CI verdict: CI still judges the pushed head.
- **Outcomes ledger.** `scripts/git-review-ledger.py` records one disposition per finding in a gitignored
  `.claude/review-ledger.local.json` (`record` adds it to the repository's `.git/info/exclude` when no ignore
  rule covers it, and refuses to write it if git still does not ignore it; a ledger path that is a symlink or
  contains a control character is refused) and promotes a PR's entries to its own tracked `.claude/review-outcomes/pr-<N>.json`
  before the PR's last push. It refuses a corrupt file, a path outside `.claude/` and a tracked working ledger. It runs `git` by an absolute
  path found outside the repository, with a minimal environment and hooks and `fsmonitor` switched off; only the
  `safe.directory` entries in the user's own global git configuration are passed on, so a checkout owned by another
  user (a host-mounted repository) still works (a global config file the checkout could have written is ignored). `record` refuses a finding id that is not 1 to 64 ASCII letters,
  digits or `. _ : -`.
  Injecting refuted findings into the reviewers' briefing is not done: it would change a Tier-1 file.

## Diff-scoped blocking

`run-codex-review` fails the `codex-review` job (exit 1) only for findings that belong to the PR. A reviewer
reads every touched file as a whole, so it also reports problems that already exist on the base branch; those
used to fail a PR that never wrote them (issue #525). The deciding code is `_classify` in
`scripts/marketplace_ci/review.py` (via `split_findings_by_diff`; `blocking_findings` applies the same test),
called once per run through `_diff_scope` in `__main__.py`:

| Finding | Blocks? |
|---|---|
| Major or Critical on a line the PR changed | Yes |
| Critical or Major on an unchanged line of a touched file | No — kept in the artifact as a notice |
| Any finding in a file the PR did not touch | No — kept in the artifact as a notice |
| Minor | No |
| A mirror or export drift finding (`r19-mirror-drift`) | Like any script finding: Yes when its component has a changed path (it cites them); the registry can suppress it. `structural_findings` still lists it, informationally |

"On a line the PR changed" means the new-side line ranges of `git diff -U0 --text <base>...HEAD`, matched
exactly (no slack window). On a run with an anchor (every CI run after the first, issue #1052) a **model**
finding is judged against a narrower set (`anchor_delta_scope`): only the files whose PR-side patch changed
since the anchor (`narrow_to_unreviewed`), each with all its PR lines, except a file whose changes since
the anchor are a **clean edit**: every `git diff -U0 --text <anchor>..HEAD` hunk adds or changes lines that
are the pull request's own at HEAD (added lines of `<base>...HEAD`) and replaces only lines the anchor's pull
request had added (`<base>...<anchor>`). On the merge ref the checks also run on the PR head (`HEAD^2`)
against the event's base SHA (`--pr-base-sha`), the frame `compute-scope`'s carry decides in: a file is
narrowed only when both frames narrow it, and a file that frame counts as changed since the anchor while
the merge ref does not (a branch update merged in a base change to it) keeps all its PR lines. So the carry
never releases a finding the gate then treats as judged or leaves out. If the PR-head frame cannot be
computed or checked (the event's base SHA missing from the checkout, or no `--pr-base-sha` given on a merge ref), the whole PR's ranges apply; where both frames narrow a file, a line the PR head's frame keeps that the merge ref's does not judges the file in full. Only such a file is narrowed, to the PR lines the
anchor's run did not judge: a HEAD line counts as judged when the hunks leave it unchanged and it maps to a
line the anchor's pull request added (not one either side of a removal, which was base content), so a line
of an older base that a rebased pull request adds back is judged, though unchanged since the anchor. In a
file the anchor's pull request added or renamed, every line counts as judged, as its reviewers were briefed
on the entire file. A removal, a change to a base line (a guard next to the PR's code, say),
undoing a PR change, or base changes a rebase or merge brought into the file are not clean, and the file is
judged on every PR line as on the first run. Critical or Major findings on judged-then lines of a narrowed
file are notices. A file the anchor diff shows no hunk for (a patch that differs only because the base
moved, a mode change, a binary file) or a whole-file change for (renamed, re-added, re-moded since) keeps
all its PR ranges. When a diff cannot be computed, the whole PR's ranges apply, as on the first run; when the PR's own ranges cannot be computed, the fail-closed fallback
below applies. Script findings always use the whole PR delta (R13). A blocking model finding of the anchor
run that the narrower set leaves out is carried instead ("Carried findings (R7)" under
[CI review delta](#ci-review-delta-issue-639)), so narrowing never drops a blocker that nobody reviewed again.
A head a valid bypass attestation cleared (R12) can be a later run's anchor too: its pull request's lines then
count as judged, as R12 accepts. A pure deletion counts the two lines either side of the removal, and a finding that
names no line counts as on a changed line whenever its file is touched. A cross-file finding also lists the other files involved (`components`); it is judged at each
cited location and blocks when any one of them is on a changed line. A component that names a line is tested
like the primary location. A component that names no line (a bare path) counts only when its file is changed
in full (the list below), never merely because the file is touched: otherwise a one-line edit to a file would
block every finding that cites it. A script finding may instead cite a path as `path:*` (the
`ANY_CHANGE_SUFFIX` in `review.py`), which counts when the file is touched at all; a model finding's `:*` is
ignored, so a model cannot widen its own scope. Script verifiers use it only for paths they already know the
PR changed (`r19-mirror-drift`, and the unreadable-document finding of `r37-executable-bit`). The following
all count as changed in full, so a finding on them blocks whichever line it names:

- a changed path that has no hunk: a pure rename (both the old and the new name), a mode change, an empty or
  binary file;
- a changed symlink, and anything that resolves into one — a PR that adds a link exposes existing, unchanged
  content at a new path, and a reviewer may cite either spelling. A link whose target lies outside the
  repository (up to `/`) therefore makes every finding that resolves into that target block;
- a file that was renamed or copied, or whose mode changed, whether or not it also has edits — its carried-over
  lines become loadable at a new path or mode, which is the same exposure a new symlink creates;
- a file the PR newly adds — every line is new, so a bare component naming it counts;
- a file whose changed lines contain a line break other than `\n` (a bare CR, vertical tab, form feed,
  FS/GS/RS, NEL, U+2028 or U+2029; the CR that ends a CRLF line does not count). Git counts lines by `\n` only,
  but a reviewer may count by these, so its line number cannot be trusted to match git's for that file.

A finding's path is normalised before it is matched (`./x`, `a//b`, `a/../b`, absolute paths under the checkout,
and symlinks resolved against the git root, not the working directory). A symlink is recognised from git's tree
(mode `120000`, target text read from the blob) as well as from the checkout, so `core.symlinks=false` does not
hide one. That lookup is one `git ls-tree` and at most two `git cat-file` calls per run, and it fails closed: if
git cannot answer, or a link's target is missing, longer than 4096 bytes or contains a NUL byte, the run exits 2
instead of skipping the check. Off Linux, paths are also compared after Unicode NFC normalisation and case folding, because the
filesystem there can match a spelling git did not store; on Linux (the CI runner) they are compared exactly. A resolved path outside the checkout adds
no extra spelling to match, unless it lies inside the target of a changed symlink, which blocks.

**Fail closed.** If the changed lines cannot be computed — git fails or cannot start, or the diff output has a
shape the parser does not recognise (a quoted path header, or any line outside a hunk it does not expect) — every
Critical and Major blocks, exactly as before diff scoping. `diff_scoped` in the artifact says which case
applied. The `git diff` call pins `core.quotepath`, the path prefixes, external diff drivers and textconv, and
passes `--text`, so a PR-controlled `.gitattributes` entry such as `-diff` or `binary` cannot turn hunks into
"Binary files differ". The diff output is read with a 64 MiB cap (`_MAX_DIFF_BYTES`); a larger one counts as
uncomputable and takes the fail-closed fallback. An unexpected error while classifying exits 2 and overwrites `codex-review-result.json`
the same way the other exit-2 paths do.

**Accepted residual risk.** Severity does not widen the scope. A PR can remove a guard on one line and leave the
exposed use of it elsewhere in the file; a finding on that unchanged line, Critical or Major, does not block and
appears in the artifact with `"in_diff": false`. Matching also trusts the line number the reviewer reports: a
finding reported on a line other than the one git would give (the odd line breaks above are covered, but not every
way a reviewer can miscount) does not block. In the other direction, a finding about a missing behavior that
the reviewer happens to anchor on a changed line blocks even though the PR did not cause it. An earlier version
of this rule also blocked on any Critical in a touched file; replaying the recorded findings of PRs #524 and #526
showed that rule kept both failing on pre-existing Criticals (an over-length file, a fetched-URL instruction, a
dangling `Skill()` grant), so it was dropped. Use the attested bypass or a manual review for a PR whose risk is of
the deleted-guard kind.

**Reviewer briefing (issue #527).** Blocking alone left each reviewer free to read and judge whole files, so the
findings on the changed lines could still differ between runs of the same head. `run-codex-review` therefore also
appends a `[diff scope]` block to every reviewer's instruction (`render_diff_scope`, from the same ranges the gate
uses): it lists each reviewed path with its changed lines and tells the reviewer to read the rest for context but
report only on the changed ones, or on a problem that a change here, a removal included, plausibly causes or exposes
elsewhere, anchored to the changed line. A path that counts as changed in full above (whole-file range, rename,
mode change, empty or binary file, changed symlink or a path resolving into one) reads `entire file`, and so
does a file with more than 50 changed ranges, which keeps the briefing small and is briefing-only: the gate
still counts only that file's changed ranges; a reviewed path the PR did not touch, such as part of a
`full`-mode dependency closure, reads `context only`. On a run with an anchor, the block lists the lines
`anchor_delta_scope` keeps and says only those are to be judged now, the rest of the PR's changes being
context; a kept file with none reads `nothing left to judge since the last review (context only)`. When the changed lines cannot be computed, the instruction is
left exactly as the base SHA holds it, matching the fail-closed fallback. The briefing narrows what the model is
asked to judge; it does not change what blocks. It can still lower how many unchanged-line problems a reviewer
mentions, so fewer `"in_diff": false` notices may appear, and the deleted-guard case above relies on the reviewer
anchoring what a removal exposes to the changed line. A changed path with characters outside `[A-Za-z0-9._/-]`
fails the reviewer (exit 2) instead of being written into the instruction. A name made only of allowed
characters is still shown to the model, fenced as data with the boundary stated before and after it; that
reduces but cannot remove the chance that a hostile file name influences the review. The briefing makes repeated runs more
alike but cannot guarantee they agree, because the model is still non-deterministic.

`codex-review-result.json` carries, in addition to the fields above:

- `diff_scoped` — `true` when the changed lines were computed, `false` for the fail-closed fallback;
- `anchor_scoped` — `true` when the model reviewers were briefed on, and their findings gated by, the lines
  no earlier run judged (`anchor_delta_scope`, issue #1052), `false` on the first run or when that set could
  not be computed;
- per finding, `components` (the other locations a cross-file finding cites, which can be what put it in the diff),
  `in_diff` (on a changed line or in a changed-in-full path; `null` when `diff_scoped` is `false`)
  and `blocking` (whether that finding failed the job);
- on a completed review, `coverage` and `advisory` (issue #713). They say what a clean result does not cover
  and change neither the gate, `status`, `blocking` nor the exit code:
  - `coverage` is `{general_correctness_reviewers, uncovered_paths, complete}`. `uncovered_paths` lists every
    reviewed path that is not Markdown, wherever it lives, that no dispatched reviewer marked
    `checks_general_correctness` in `review_contract.ROSTER` was given. Only `correctness-reviewer` is
    marked. It is dispatched for, and given only, the non-Markdown paths under `scripts/` and `.github/`
    (`_is_correctness_path`), so tests, root config and code inside `plugins/` and `.claude/` stay
    uncovered. A review whose verdict starts with `Inconclusive` or `Unable` covers nothing, even when its
    findings keep it completed for the gate. "Given" does not prove the reviewer read a path, and a `.md` file
    counts as documentation even if something executes it. The rulebook, dependency, security and component
    reviewers do not check arbitrary code for logic errors, and `scripts-reviewer` checks a closed list of
    named patterns.
  - `advisory` is `{advisory, reasons, paths}` over the whole PR delta. A path counts when it is a Tier-1 file
    (`review-dispatch-critical`; `review.py` keeps a copy of `TIER1_FILES` that a test holds equal), an added
    or changed file matching one of the two name patterns of the "adds an importable top-level shadow" step
    (`import-shadow`; a test holds both patterns equal to the workflow's), a reviewer-steering file as R10
    names them (`reviewer-steering`: anything under `.codex/`, `AGENTS*.md` at any depth, the root
    `REVIEW.md`, the last two matched without case), or a roster reviewer's own agent file under
    `plugins/plugin-devkit/agents/` or `.claude/agents/` (`reviewer-definition`). The reviewers then judged
    a change to what runs or steers them, so a clean result is advisory. CI refuses to dispatch on a Tier-1
    change or an import shadow before this runs, so the field matters most to git-kit's local parity review.
    That wrapper runs the Tier-1 check and a port of the shadow step against the base SHA itself, refuses
    (exit 2) a result whose `advisory` leaves out a path they found. It also refuses a branch that adds or
    changes a symlink under `scripts/` or at the top level, since the result records paths, not file modes,
    and a branch whose tree has two paths that differ only in case, which a case-insensitive checkout
    (Windows, macOS) writes to one file that CI's case-sensitive checks would not flag; `advisory` itself
    matches every name without case. It refuses a run during which `HEAD` changed, and reads a result with
    neither field (a branch's `run-codex-review` older than this change) as advisory. These checks see
    committed changes only: anything uncommitted,
    untracked or gitignored in the local working tree still runs unflagged, which CI's fresh checkout does
    not have. The wrapper is branch code too.

`ReviewResult.blocking` (used only by the `check-review-output` command on a single reviewer's envelope) is
unchanged and still counts any Critical/Major.

## Fork PR limitation

`codex-review` needs `OPENAI_API_KEY`, which GitHub Actions does not expose to workflows triggered by a
fork PR (no trusted secret access, by design — a fork PR's workflow content is untrusted). Rather than
leaving the Codex check permanently pending on a fork PR (which would silently block merge forever with
no actionable signal), `fork-unsupported` fails explicitly and immediately when `github.event.pull_request.head.repo.fork`
is true. A fork-originated PR against this repository cannot currently pass Codex review automatically —
it requires either becoming a same-repo branch (push access) or a maintainer's attested bypass (see below).

## Network access for jobs that run PR code (issue #1001)

`python-quality`, `marketplace-parity`, `node-tests` and `review-helpers-windows` run a pull request's own code
(tests, `conftest.py`, scripts) on GitHub-hosted runners with open outbound network access. (`prefix-permanence`
and `compute-scope` restore the base branch's code before running it.) Accepted, by decision, for these reasons:

- **Little to take.** Each of these jobs has only `permissions: contents: read` and no repository
  secrets. Its job token is short-lived, so code could send it out but get no write access with it. The
  runner's own Actions runtime token can write the run's artifacts and caches; the artifact digests
  (issue #775, "Artifacts are checked against their producer's digest" above) cover that, and the workflow
  restores no cache (`enable-cache: "false"`, no `actions/cache`).
- **A block inside the job is not a boundary.** The hosted runner gives the job administrator rights
  (passwordless `sudo` on Linux), so PR code could undo a firewall rule or stop an egress agent that an
  earlier step in the same job set up.
- **Who can run it.** A same-repository PR needs push access. A fork PR's run gets a read-only token and no
  secrets, and fails the Codex check (see "Fork PR limitation" above).

Accepted residual: PR code in these jobs can make any outbound request while it runs, for example to fetch
more code or to send out the read-only job token. The protection is human review of the PR before its CI
results are trusted. Revisit this if one of these jobs gains a secret or a write permission.

## Automatic reviewer-scope bypass

Separate from the manual protocol below, `compute-scope` skips `codex-review` entirely — no maintainer
action needed — when `derive_review_scope`'s own scope for the diff resolves to nothing any reviewer
would look at: today's `mode == "light"` (no `plugins/` path touched at all), and the newer case where
`plugins/` paths were touched but every one of them is excluded anyway. That exclusion is deliberately
**narrower** than `plugin-rulebook-checker`'s own target-path exclusion: only an `evals/`-prefixed path or
a plugin-root `LICENSE`/`NOTICE`/`KNOWN_ISSUES.md` (genuinely inert text) qualifies. A plugin's
`README.md`/`CONTRIBUTING.md`/`CHANGELOG.md`/`INSTALLATION.md` do **not** bypass — a security review found
these can carry real signal (a README's install step piping a script to a shell, a CHANGELOG newly
documenting a dependency) that `dependency-reviewer`/`security-reviewer` should still see, even though
`plugin-rulebook-checker`'s own R1-R37 rules never had an opinion on them. The exclusion also only ever
applies to a basename sitting directly at a plugin's own root or the repo root — a same-named file nested
inside a component directory (e.g. `plugins/<name>/commands/README.md`, a real, Claude-Code-loadable
command file) is never excluded, so a component change can't be smuggled past every reviewer by naming it
after an excluded basename. `mode == "full"` (see "Full-mode escalation" below) is never bypass-eligible,
regardless of scope — that path is inherently high-risk by definition, including its own fail-closed
empty-scope gap case. Nor is a diff touching the gate's own code, its CI dependency spec, the PR template,
or a CODEOWNERS file — `.github/`, `scripts/`, `.codex/agents/`, `.claude/rules/`, `pyproject.toml`,
`uv.lock`, `uv.toml`, `.python-version` (a prefix, so `.python-versions` too), `CODEOWNERS`,
`docs/CODEOWNERS` (the three locations `check-pr`'s own merge-privilege matching
reads — `.github/CODEOWNERS` is already covered by the broader `.github/` entry) — ever bypass-eligible,
even mixed with otherwise-eligible files. This is enforced two ways, not just a flag flip:
`derive_review_scope` itself falls through to a real delta dispatch (the baseline three reviewers) for any
diff touching one of these paths, rather than resolving to empty-reviewer `mode == "light"` the way an
equivalent non-self-protected diff would — a security review found an earlier version only forced
`bypass_eligible=False` without also ensuring a reviewer actually ran, so the diff was correctly marked
ineligible but still reviewed by nobody. `is_bypass_eligible`'s own explicit prefix check stays as a
second, independent layer on top. The prefix list covers the whole `scripts/` tree (not just
`scripts/marketplace_ci/`), since `python -m scripts.marketplace_ci` imports `scripts/__init__.py` first —
a narrower list a security review actually found left that one file able to bypass its own review by
sitting just outside the guarded path. It also covers a bare-root `CODEOWNERS` add — a security review
found an unreviewed CODEOWNERS file both grants and denies merge privilege unconditionally (a match is
terminal in `check_merge_rights`, never falling through to the collaborator-permission check), for every
PR after the one that added it, and no such file exists in this repo today, so this is a live gap, not a
hypothetical.

`check-pr` has one narrow exemption: a PR opened by the exact login `dependabot[bot]` (`TRUSTED_BOT_LOGINS`
in `pr_policy.py`) passes the author-privilege check, and passes the merge-privilege check only when every
changed path is a root manifest/lockfile (`uv.lock`, `pyproject.toml`, `package.json`, `pnpm-lock.yaml`); the diff runs with
`--no-renames` so a rename onto one of those names can't hide the deleted source file.
The login is the PR opener and never changes, so the merge-privilege exemption also requires every commit
on the PR (`gh api .../pulls/<n>/commits`) to be authored by `dependabot[bot]`, committed by `web-flow`
and carry a verified signature (`commits_verified_from_trusted_bot`). Any API error or unexpected shape
fails closed (that includes the commit count or last commit SHA disagreeing with the event payload). The
`hygiene` step needs `GH_TOKEN` and `pull-requests: read` for these `gh api` calls.

The same verified bot PR also passes merge-privilege when it is a GitHub Actions pin bump
(`actions_pin_bump_verified`), which can never meet the manifest path list. All of these must hold:

- Every changed file is a modified (not added, deleted or mode-changed) `.github/workflows/<name>.yml|yaml` or
  `.github/actions/<name>/action.yml|yaml`.
- The `-U0` diff contains only hunks that replace a `uses: <action>@<40-hex SHA> # ratchet:<action>@<tag>`
  line with the same line shape (same indentation, list dash and quoting) for the same action.
- The new SHA equals the commit `<tag>` names in the action's own repository right now, read with
  `gh api --method GET repos/<owner>/<repo>/git/ref/tags/<tag>` (exact-name lookup, annotated tags peeled).
  This rejects a pin to a commit that exists only in a third-party fork of the action, which GitHub would
  otherwise resolve through the parent repository; it cannot catch a tag that someone with write access to the
  action's own repository points at a malicious commit.

Any other line (a `run:` step, a permission, a new step, an action swapped for another), a git error or an
API error fails closed. Otherwise the normal CODEOWNERS check applies — that is what stops a write-access
collaborator pushing other changes, or hand-edited manifest content, onto a dependabot branch. The
author-privilege check stays opener-only.

The same condition (opener, verified commits, manifest paths or a verified actions pin bump) also lets `Publish Codex policy result` pass
the skipped `Codex delta review` without a bypass attestation (`skip_codex_review`, #704; requirements R15).
A Dependabot PR that fails it still needs the attestation.

Residual, unverified: whether a write-access collaborator can mint a web-flow-signed commit with a spoofed
`dependabot[bot]` author through the contents or git-commits REST API was not tested live (it needs a
scratch PR on the real repository). If it is possible, that collaborator could edit manifest content on a
dependabot branch and pass merge-privilege and, since #704, the Codex gate with no attestation; the
owner's review and merge remain the backstop. With the actions pin exemption, the same unverified case
could also change a workflow's pinned action, but only to the commit a real tag of that same action
currently names: no other workflow line can change, and no commit that only a third-party fork holds can be pinned. A tag the
action's maintainers move, or a compromised action release, is still trusted as published.

**Trust boundary, stated plainly, not just narrowed further:** `compute-scope` restores
`scripts/`+`pyproject.toml`+`uv.lock` from the **trusted base SHA** — never the PR's own copy — before
computing the scope decision or installing dependencies for it (same principle
`prepare_reviewer_instruction` already applies to reviewer instructions; see the `compute-scope` job's own
"Restore the base SHA's copy..." step), and fails the job outright if that restore itself can't complete,
rather than falling back to scoring with the PR's own copy. `git diff base...HEAD` is unaffected by this
restore — it compares commit objects, not the working tree, so the PR's real diff is still what gets
scored. The same restore (a no-overlay `git restore`, so files the PR added under `scripts/` are deleted
too, plus `uv.toml`, `.python-version` and `.python-versions` and, in `hygiene`, the CODEOWNERS and
PR-template inputs) runs in `hygiene`, `compute-scope`, `prefix-permanence` and `publish`, followed by
`uv sync --locked --no-config`. A restore cannot remove what base never had, so each of those jobs
also refuses a PR that adds an importable top-level name: a top-level `*.py`, `*.pyc`, `*.pyw`, `*.pyd`
or `*.so` file, a `<dir>/__init__.*` package marker, `.venv` content, or any top-level symlink. This
is a denylist of the forms CPython's importer accepts, not a proof that no other form exists.
`codex-review`, which holds `OPENAI_API_KEY`, cannot restore (its reviewers must see the PR's real
files), so it refuses instead: the same added-name check, plus its Tier-1 hard-refuse step now also
covers `uv.toml`, `.python-version` and `.python-versions`, and its `uv sync` is locked and
config-free. Because that job runs `scripts/` from the PR's own checkout, it also refuses a PR that
adds a file under `scripts/` that could replace an unchanged Tier-1 module — a same-named package
directory, a `.so`/`.pyc`/`.pyw`/`.pyd` file, a `__pycache__` entry, any new `__init__.*` package
marker, or any symlink. The Node chain it runs with the key (`bridge-invoke.mjs`, `codex-exec.mjs`,
`cdx-process.mjs`) is on the Tier-1 list too, as are the two secret-redaction shapes files that
`review.py` and `codex-exec.mjs` load at import (`scripts/marketplace_ci/token_shapes.json` and
the `codex-kit` copy of it): editing either would weaken redaction in the job that holds the key.
The review contract (`review_contract.py`) and the exceptions registry it loads
(`review_exceptions.yaml`) are on the list for the same reason: a PR that could edit the registry
could suppress a finding about itself (see [The review contract](#the-review-contract)).
The script verifiers (`review_verifiers.py`) are on it too: they feed the blocking gate, so a PR must not be
able to weaken its own verifier (see [Script verifiers](#script-verifiers)).
The wildcard git tool grant check (`git_output_grants.py`) and its baseline (`git_output_grants_baseline.json`) are on it
as well: `marketplace-parity` runs `check-git-output-grants` from the PR's own checkout, so without this a PR
could add a grant that permits `--output=<path>` (a write to any file) together with its own baseline entry, or
weaken the checker, and pass. A PR that scopes a baselined grant must delete its baseline entry, so it needs the
manual attestation too, as does any later fix to the checker. Like `pr_policy.py`, the checker is gated but is not
in `run-codex-review`'s own import closure. Running it from a base-SHA-restored copy, as `prefix-permanence` does
for its own checks, would make the attestation unnecessary and has not been done.

Which refusals the SHA-bound Codex bypass clears: all of `codex-review`'s (its Tier-1 hard-refuse,
including the Node files and the uv/Python-version config, and the shadow checks above), because
`publish` short-circuits on an attested bypass before it reads the Codex result. It does **not** clear
the restore jobs' refusals (`hygiene`, `prefix-permanence`, `compute-scope`, `publish`'s own restore
step): those are deterministic gates, so a PR that legitimately needs a new top-level module, package
or symlink requires a maintainer to change this check first, or an admin merge. "Added by the PR"
means the diff from `merge-base($BASE_SHA, PR head)` to the PR head, not `$BASE_SHA` to the merge
checkout: `$BASE_SHA` can lag the base branch, and the latter would blame the PR for a file the base
branch gained in the meantime, a refusal the bypass cannot clear. Each of those steps first checks
that the checked-out tree is the event's PR head (or its merge checkout's second parent) and stops
with a "re-run this job" error otherwise, because the event payload is frozen when the workflow fires
while the checkout is fetched when the job starts: a newer push in between would put files on disk
that the diff never examined. Because `hygiene` restores
`.github/pull_request_template.md` from the base too, a PR that edits the template (for example by
adding or renaming a required section) is validated against the base template, so its own body may
need to keep the old headings until the PR merges. The five hand-copied blocks are kept identical by
`tests/marketplace_ci/test_workflow_trusted_restore.py`.

This raises the bar against an *unaware* PR touching the bypass logic, dependency spec, or
`scripts/__init__.py` and defeating itself by accident. It is **not** an adversarial-proof boundary, and
doesn't claim to be one: a same-repo PR author can edit `.github/workflows/marketplace-ci.yml` itself,
since GitHub runs a `pull_request` workflow using the PR's own copy of the workflow file for a same-repo
PR — a pre-existing property of every check in this workflow (including `codex-review`'s own dispatch,
which has always run from the PR's head checkout), not something this bypass feature introduces or could
close from inside a Python module it doesn't control the invocation of.

Diff-path parsing for both this bypass decision and `codex-review`'s own scope computation uses
`git diff -z --name-only` (NUL-delimited, never C-quoted), not the more common newline-split form — a
security review found that with git's default `core.quotePath=true`, a non-ASCII path is emitted
C-quoted in plain `--name-only` output (e.g. `"plugins/x/skills/y/caf\303\251.py"`), which fails every
`startswith("plugins/")`-style check downstream and would otherwise silently misroute a real component
change into light/bypass-eligible mode.

This bypass never applies to a rebase onto the base branch: on a `synchronize` event, `compute-scope`
checks whether the PR's base commit was newly absorbed this push (reachable from the new head SHA but
not the old one) and, if so, forces `codex-review` to run regardless of what the scope check found. A
rebase can change how already-reviewed code interacts with what the base branch now contains in ways a
bare changed-file-list diff doesn't capture, so it always gets a real Codex pass. This check fails closed
too — if the old/new head SHAs can't be resolved (e.g. already garbage-collected after a force-push), it
treats the push as a rebase rather than silently assuming otherwise. Crucially, `--before`/`--after` are
only present on a `synchronize` event at all — every other `pull_request` action (`opened`, `reopened`,
`edited`, `labeled`) carries neither, and **the bypass is never eligible without both**, not just when a
detected rebase forces it off. An earlier version only checked ancestry *if* both happened to be
present, which a security review found was a one-push bypass of the whole carve-out: push a rebase (a
`synchronize` event correctly detects it and runs `codex-review`), then edit the PR title (an `edited`
event, with no `before`/`after` at all, silently skipped the rebase check and reported eligible again).
Requiring both present unconditionally closes that gap.

**Superseded in CI by the review delta (#639).** CI now passes `--ci-delta`, which drops this before/after
rebase check: by the maintainer's decision, commits a rebase absorbs from the base are out of scope, and
the narrowed delta (see "CI review delta" above) already compares the PR's own changes, not the base's.
The check remains for a `check-scope-bypass` call without `--ci-delta`.

Unlike the manual bypass below, this one is never presented as an override — `codex-review` simply never
had anything to review, so `publish` reports the normal `skipped` conclusion, not a bypass annotation.

### `scripts/marketplace_ci/` changes: real review, not always a manual bypass

A change scoped to `scripts/marketplace_ci/` never qualifies for the automatic bypass above (see
`BYPASS_INELIGIBLE_PREFIXES`, which deliberately still covers the whole `scripts/` tree) — it always falls
through to a real `codex-review` dispatch (the baseline three reviewers, at minimum). But whether that
dispatch actually *runs*, or the `codex-review` job refuses outright and requires the manual bypass
protocol below, depends on which part of `scripts/marketplace_ci/` changed (issue #351, direction #3):

- **Tier 1 (review-dispatch-critical)** — `scripts/__init__.py`, and `scripts/marketplace_ci/`'s
  `__init__.py`, `__main__.py`, `review.py`, `review_contract.py`, `review_verifiers.py`, `git_state.py`, `registry.py`,
  `sync_plan.py`, `conversion.py`, `prefix_check.py` (imported by `script_coverage` for R33 coverage) — plus
`pyproject.toml`/`uv.lock` and the uv/Python-version config files
  `uv.toml`, `.python-version` and `.python-versions`, and the three Node files `codex-review` runs
  with the API key (`plugins/codex-kit/skills/codex-review-bridge/scripts/bridge-invoke.mjs`,
  `plugins/codex-kit/scripts/lib/codex-exec.mjs`, `plugins/codex-kit/scripts/lib/cdx-process.mjs`)
  and the data those two load at import: the canonical secret token shapes
  `scripts/marketplace_ci/token_shapes.json` and the byte-identical `codex-kit` copy
  `plugins/codex-kit/scripts/lib/cdx-token-shapes.json`, and the documented-exceptions registry
  `scripts/marketplace_ci/review_exceptions.yaml`, and the wildcard git tool grant check
  `scripts/marketplace_ci/git_output_grants.py` with its baseline of tolerated grants
  `scripts/marketplace_ci/git_output_grants_baseline.json`. The canonical `token_shapes.json` is copied into
  `analysis-kit`, `promptlibrary-kit` and `codex-kit`; `check-all` runs `check-token-shapes` to fail on a
  drifted copy, and `sync-token-shapes` rewrites the copies (run `sync-plugin-mirrors` after it so
  the `.claude/` mirrors follow). Edit the canonical file only.
  These are the modules `run-codex-review` (and
  `check-scope-bypass`/`check-bypass`/`resolve-attested-actor`) actually load to decide and report this
  review's own outcome (`tests/marketplace_ci/test_import_isolation.py` verifies this both at runtime,
  via a subprocess probe per subcommand, and statically, via an AST scan of every import statement —
  module-level or function-local — in each Tier 1 *Python* module; the three Node files are covered by
  `tests/marketplace_ci/test_workflow_trusted_restore.py`, which asserts their relative imports stay
  inside this set). A same-repo PR touching any of these still hits
  `codex-review`'s own "Refuse automated Codex dispatch when this PR modifies review-dispatch-critical
  code" gate and requires the manual SHA-bound bypass protocol below — no automated pass can safely
  self-evaluate a change to the code that grades it.

  `pr_policy.py` is also in this gate's pathspec list, even though it is *not* part of
  `run-codex-review`'s own import closure — it's gated for a distinct reason: it's the
  merge-privilege-deciding code (`check_merge_rights`'s CODEOWNERS matching) that the `hygiene` job's
  `check-pr` step evaluates. `hygiene` now restores that code and its data inputs from the base SHA
  too, like `compute-scope`/`publish`, but the file stays on this list until a separate decision says
  otherwise: classifying it as Tier 2 would let a same-repo PR tamper with its own merge-privilege
  evaluation and get only automated (never mandatory human) review of that change if the restore were
  ever bypassed or removed.
- **Tier 2 (everything else)** — `sync.py` (the mirror/export apply and staging side), `validators.py`
  (the staged-parity check and the PostToolUse post-edit hook), and the non-Python `rules/`/`hooks/`
  mirror-source data. A PR touching only these now gets **real, non-bypassed** Codex review coverage
  automatically — `__main__.py` imports every CLI handler's own dependencies lazily, inside that
  handler's function body rather than at module level, so `run-codex-review` provably never loads any
  Tier 2 module at all. Tampering with Tier 2 code therefore can't affect how *this review's own*
  outcome is decided or reported — that guarantee is scoped to `codex-review`'s own dispatch decision
  specifically, not to every CI gate `scripts/marketplace_ci/` code feeds (see `pr_policy.py` above for
  the one that still needs the hard refusal for an unrelated reason).

  "Real coverage" here also means a **type-specific** reviewer, not just DELTA_VALIDATE's baseline
  three — none of which review script/rule/hook-manifest correctness (found live, PR #370, Codex
  connector review). `_audit_types_for` (`review.py`) dispatches `scripts-reviewer` for a `.py` change
  under `scripts/marketplace_ci/`, `rule-reviewer` for a `.md` change under
  `scripts/marketplace_ci/rules/`, and `hook-reviewer` for a `.json` change under
  `scripts/marketplace_ci/hooks/`, and `correctness-reviewer` for any non-Markdown change under `scripts/` or
  `.github/` (issue #713) — the same `LAUNCH_AUDIT_BY_COMPONENT_TYPE` mechanism `skills/`/
  `agents/` changes already get, extended to these surfaces since none of them are a
  `plugins/<name>/<type>/` path that mechanism's own component-type keying can match.

This closes the friction issue #351 opened to track: previously *any* `scripts/marketplace_ci/` change —
including a fix wholly contained in `sync.py`'s apply side — required the same manual bypass-attestation
cycle every time, with no automated safety net beyond the human doing it (hit directly by PR #349's
`_atomic_write` fix). It does not change `is_bypass_eligible`/`BYPASS_INELIGIBLE_PREFIXES` at all — those
intentionally stay broad, since their job is guaranteeing real reviewer coverage for *any*
`scripts/marketplace_ci/` change regardless of tier, not deciding which tier needs the hard refusal.
`tests/marketplace_ci/test_import_isolation.py`'s
`test_workflow_hard_refuse_gate_pathspec_matches_tier1_file_set` cross-checks the workflow gate's
pathspec list against this Tier 1 set mechanically, so the two hand-duplicated lists (a shell pathspec
here, a Python tuple in `review.py`) can't silently drift apart.

## Manual SHA-bound bypass protocol

A PR whose *only* failing required check is `Publish Codex policy result` can be unblocked by a
maintainer (live `write`/`maintain`/`admin` permission) attesting a bypass, bound to the exact head SHA:

1. Post a PR comment containing a hidden marker:
   `<!-- marketplace-ci-bypass-attestation {"schema_version":1,"actor":"<login>","head_sha":"<sha>","reason":"<reason>","created_at":"<ISO-8601 UTC>"} -->`
   The comment must hold exactly one marker, it must be the last thing in the comment (prose may come
   before it, nothing after), and it must sit outside any fenced code block — a marker that fails any of
   these is ignored. The marker is a hidden HTML comment, so a copy buried mid-comment in pasted text
   would otherwise be invisible to the person posting it. A bot account (a login ending in `[bot]`)
   can never attest.
2. Apply the `s: codex review bypassed` label (must already exist in the repo — nothing creates it
   automatically; create it once via `gh label create "s: codex review bypassed"`).
3. Applying the label re-triggers the workflow (`labeled` is in the `pull_request` trigger types);
   `publish` re-checks the attestation via `scripts/marketplace_ci/review.py`'s `check_bypass` — exact
   actor + exact head SHA match, plus a live permission check, counting only comments whose **real GitHub
   author** is the labeler, so a marker forged by anyone else never counts — and reports `Publish Codex policy result`
   as passing, explicitly annotated as bypassed, never as a clean review. Applying a label that's
   **already present** on the PR is a GitHub Actions no-op and does not fire a fresh `labeled` event — a
   re-attestation after a superseded bypass attempt must remove the label first (`gh pr edit --remove-label
   "s: codex review bypassed"`), then re-add it, to force a fresh check run.
4. A new commit changes the head SHA, invalidating any prior attestation — it must be re-attested.

> **The same "must already exist" caveat applies to the `size: XS/S/M/L/XL` labels**
> `.github/workflows/pr-size-labeler.yml` applies (`.github/labels.yml` declares them; `sync-labels.yml`
> only creates/updates them on a **push to `main`** that touches that file — so a PR that adds both the
> workflow and the label declarations in the same change, like this one, can't benefit from that sync
> until it merges). `pr-size-labeler.yml`'s own `gh pr edit --add-label` fails outright (`'size: XL' not
> found`) if the label doesn't exist yet — live-verified on PR #294's own `size-label` check, whose first
> real run only became possible once its trigger was fixed to `pull_request` (a `pull_request_target`-
> triggered workflow that's new to the PR never runs at all until the PR merges, since GitHub resolves
> that trigger's workflow file from the base branch). Bootstrap once via
> `gh label create "size: XS" --color 7EE081 --description "XS: <10 lines changed"` (repeat for
> `S`/`M`/`L`/`XL` with `.github/labels.yml`'s own color/description values) before this workflow's first
> real run on a same-repo PR.

### Attesting without the label (`CODEX_CI_REVIEW_BYPASS`)

The `CODEX_CI_REVIEW_BYPASS` repo variable (`0`=disabled, `1`=enabled; any other non-empty value
fails `publish` closed for every same-repo PR until corrected) is **not** a standalone
bypass — setting it never bypasses anything by itself, and it changes nothing about who can attest
or what an attestation must contain. It only lets `publish` look for a valid attestation on a run
that wasn't triggered by applying the label (e.g. a plain push/`synchronize` event), for which there
is no `labeled` timeline event to resolve a trusted actor from. When set to `1`, `publish` instead
resolves the attesting actor from the **real GitHub author** of a matching comment (`user.login` from
the Comments API — never the marker's own self-declared `actor` field, which is attacker-controllable
comment text) via `resolve-attested-actor` — among the real authors of matching comments it picks the
most recent one that is not a bot and holds a live `write`/`maintain`/`admin` permission, so a later
self-attestation from someone without write access cannot shadow a maintainer's earlier one — then runs
the exact same `check_bypass` attestation check
as the label path: exact head-SHA match, non-empty reason, live `write`/`maintain`/`admin` permission
on that real author. A PR with no matching attestation comment is unaffected by this variable
regardless of its value — every PR still needs its own SHA-bound attestation; this only changes how
the check discovers one.

`Skill(git-kit:create-pr)`, `Skill(git-kit:merge-pr)`, and `Skill(git-kit:commit)` all support
`--bypass-codex-review "<reason>"` to run this protocol as part of the normal PR-creation/merge/push flow
rather than by hand. `create-pr` attests for the PR it just created; `merge-pr` attests (and waits for the
replacement check) for an already-open PR immediately before merging; `commit` attests for an already-open
PR right after pushing a new commit to it — the mid-review-cycle re-push case neither of the other two
covers, since the attestation is SHA-bound and invalidates on every new commit. None of the three skips any
other check, the merge-rights check, or the explicit human merge confirmation — see each skill's own
Boundaries section.

## Full-mode escalation

A PR touching a shared-governance path — the marketplace registry file, `marketplace.json`,
`.claude/marketplace-sync.json`, the repo-specific `.claude/plugin-rulebook.config.json` override, or any
of `plugin-rulebook`'s own content files a reviewer agent's instructions `Glob`/`Read` live from whatever
checkout it's running in (the exact, current list is `review.py`'s own
`_RULEBOOK_GOVERNANCE_RELATIVE_PATHS` — not repeated here, since re-stating it independently is exactly
the kind of duplicate fact that drifts; each of those files escalates in **either** its canonical
`plugins/plugin-devkit/skills/plugin-rulebook/` copy or its `.claude/skills/plugin-rulebook/`
in-development mirror, via `_RULEBOOK_GOVERNANCE_ROOTS`) — or an oversized dependency closure escalates
`derive_review_scope` to `mode == "full"`. In CI, a shared-governance path escalates only on the first run,
which has no anchor (Codex requirements R3); on a later run it is reviewed with the delta reviewers. Every one of those rulebook-content paths (not just `SKILL.md`,
and not just the canonical copy) is an escalation trigger because a reviewer agent's own instructions
read them live rather than from the validated base SHA — a PR editing only one of them, in only one
location, would otherwise be judged against its own just-edited rule content (found live, PR #276; the
mirror-copy half of this gap was worse than self-judging, since it got zero reviewers dispatched at all).
A third tracked copy, `.agents/skills/plugin-rulebook/`, is a stale, unmaintained artifact from before
`codex_exports.skills` was narrowed (not part of any active sync) — rather than escalating for content no
agent should ever apply, every rulebook-consuming reviewer agent's own instructions explicitly refuse to
load a `.agents/` copy at all, so its content is inert regardless of what it contains.
`plugin-rulebook-checker`'s and `external-references-reviewer`'s shared R23 marketplace-auto-allow scan
(`Glob("**/marketplace.json")`, both delegating to `external-reference-policy.md`'s own Detection
Procedure so the exclusion can't drift between the two callers) excludes every match under `evals/`
before applying the plugin-root-owner walk-up — those are test-fixture output, not real marketplace
manifests, and would otherwise be a zero-reviewer path to smuggling an auto-allowed external reference
past R23. Both triggers now dispatch a defined, bounded reviewer set — a dependency-closure
overflow reuses delta's own baseline reviewers scoped to the full closure; a shared-governance-path
change dispatches a small, fixed set targeted at that file (`plugin-rulebook-checker` +
`consistency-reviewer` for a rulebook change, `plugin-validator` for a registry/manifest change) — never
a marketplace-wide re-review of every plugin. `run-codex-review` still fails closed (exit 2) as a
defensive backstop only if a future escalation trigger is ever added without a matching reviewer set
defined for it; that path is not reachable through either of today's two triggers. See
`plugin-marketplace-review/SKILL.md`'s "Full review escalation" section for the exact per-trigger
reviewer sets.

## SonarCloud: a required check

`SonarCloud Code Analysis` is a required status check in the `General` ruleset, next to `Codacy Static Code
Analysis` and `CodeRabbit` (read from the ruleset 2026-11-07). The project uses Automatic Analysis, so no job in
`marketplace-ci.yml` runs it and `.sonarcloud.properties` holds its settings. Because the check is required, a
SonarCloud outage can block merges. The requirement was kept on purpose. Findings are decided by quality-kit's
`resolving-analysis-findings`.

## Coverage: Codecov and the coverage tier

`.github/workflows/coverage.yml` runs on every pull request and on pushes to `main`. **None of its three jobs is a
required check.**

- **`Coverage (pytest-cov)`** runs the test suite with coverage (sources, data file and
  `patch = ["subprocess"]` in `pyproject.toml`'s `[tool.coverage.*]`) and keeps the reports as an artifact. It
  fails only when the tests fail. Tests marked `timing` (a wall-clock bound on CPU work) are deselected there,
  since tracing slows the code past the bound; `Python quality` still runs them.
- **`Codecov upload`** uploads that artifact's `coverage.xml` with the `CODECOV_TOKEN` secret, in its own job so
  the PR's test code never runs where the token is. The upload is `continue-on-error`, so a Codecov outage
  changes nothing.
- **`Coverage tier`** (pull requests only) computes quality-kit's tier on **patch coverage** (covered changed lines
  ÷ measurable changed lines) from that job's own `coverage.json`, never from Codecov. Green (≥ 80 %) passes,
  yellow (≥ 70 %) passes with a warning, orange (≥ 50 %) and red fail. It posts one sticky comment (skipped on
  fork PRs, where the tier is in the job summary only).
- **Thresholds:** the defaults ship in `plugins/quality-kit/assets/qlty-coverage-tiers.yml`; `.github/coverage-tiers.yml`
  overrides them key by key. The tier script, the defaults and the override are read from the **base SHA** into
  `$RUNNER_TEMP`, outside the PR's checkout, and run with `python -I`, so a PR cannot lower the thresholds; only a
  PR that adds the script itself runs its own copy; the tier then goes to the job summary only, with no PR
  comment, because no step after the PR's own code may hold the write token. The diff is taken with
  `--no-ext-diff --no-textconv --text`, so a PR's `.gitattributes` cannot hide its changes. The limit: only the thresholds and the script are trusted: the PR's own code and configuration still produce the report and decide what is measurable (an `omit` entry, a `pragma: no cover`), and a change with no measurable line is green. Review a PR's coverage configuration like its code. A PR can also edit the workflow file itself, which runs from its merge commit, and drop these protections; that edit shows in its diff, and the check is not required.
- **Codecov** is a view: `codecov.yml` keeps both of its statuses informational and turns its PR comment off.
  The tier is not required, so `merge-pr` does not stop on an orange or red tier.
- The coverage job repeats the test run that `Python quality` does; it is a separate workflow because that one
  runs on `pull_request` only, and `main` needs a Codecov baseline.

Questions about the numbers, and setting the same check up in another repository: quality-kit's `using-codecov`.

## Mutation testing: weekly mutmut runs

`.github/workflows/mutation-testing.yml` runs mutmut 3.8.1 weekly (Monday 04:17 UTC) and on `workflow_dispatch`
(optionally one module). It never runs on `pull_request` and **is not a required check**: the score is measured
data, not a gate.

- **Modules:** `.github/mutation-modules.yml` lists each module with its own test selection; one matrix job per
  module. mutmut only measures a mutant that a selected test reaches in-process, so a module is added only after
  a real run with its selection, and a Python test that starts a subprocess from another working directory stays
  out of a selection (under mutmut it stops the whole run).
- **Runner:** `plugins/quality-kit/scripts/qlty-mutation-run.py` checks a green baseline, writes mutmut's
  configuration to a temporary `setup.cfg` (`pyproject.toml` has no `[tool.mutmut]`), runs mutmut and exits with
  mutmut's own status. mutmut and PyYAML come from `uv run --with`, pinned by version, not by hash.
- **Outcome:** survivors and a low score leave the job green. A red baseline, mutmut's own non-zero status, or a
  result that `qlty-mutation-parse.py` cannot reconcile with mutmut's own totals fails it. A mutant that no
  selected test ran is reported as **not measured**, never as a survivor.
- **Results:** the job summary has the score table; the `mutation-<module>` artifact keeps the module's own `.meta`
  file (per-mutant exit codes) and the totals for 30 days. `mutants/` is gitignored.

Working on survivors (a test, or `# pragma: no mutate` with a reason): quality-kit's `running-mutation-tests`.

## Reviewer A/B: comparing two prompts by hand

`.github/workflows/reviewer-ab.yml` runs the Codex reviewers on one head with the prompts
of two commits (issue #862; `reviewer-eval/README.md`, "Comparing two prompts"). It costs API calls, so it has
only `workflow_dispatch`, runs only from `main`, and is never a check on a pull request.

- **Approval:** `approved_calls` defaults to 0, which only plans and prints the planned number of calls. The
  run job starts only when it is exactly that number, and only on the first attempt: a re-run would spend the
  approval again, so dispatch anew. Reviewers are not retried, so the number is a ceiling on reviewer
  dispatches. It is not a cost: one dispatch makes several model requests, and its tokens are not recorded.
- **Which commits:** `head_sha` needs a `pull_request` run of this repository's own branches, and each arm must
  be on a branch here, because GitHub also serves a fork's commits by SHA.
- **What runs:** the dispatcher, bridge and gate of `main`. The head is a separate worktree read as files. The
  model and timeout variables, CLI pin, sandbox probe, config check and isolation check are `codex-review`'s;
  a test keeps the scripts equal. Unlike there, `CODEX_KIT_REVIEW_MODEL` must be set: a run records its model, so
  the plan fails without it.
- **The head's MCP servers:** the config check compares only `[features]`, so another step fails the job when
  `codex mcp list` shows a server in the head, or one of an untrusted control project. The same control must
  show its server when trusted. Measured on 0.170.0 with a local mock model: `codex exec` started the MCP server
  and used the `model_instructions_file` of a project only when it was trusted. A
  project hook ran only with the project trusted and hook trust bypassed; with the bypass alone it did not. A hook
  that runs sees the key (the policy below does not cover hooks), so nothing here may trust the head.
- **The key:** there is no `codex login`, because a read-only sandbox can read the file it writes. The run step
  passes `CODEX_API_KEY`, and a Codex `shell_environment_policy` keeps it out of the commands Codex runs; without
  it they see the variable. A step before the run fails the job unless a canary shows that a sandboxed command
  sees the key neither as a variable nor in `/proc`. Measured on 0.170.0 with a local mock model: `codex exec` with
  this setup showed the key to no command and left it in no file under `CODEX_HOME`.
- **Limits:** the gates stop accidents, not a writer: whoever can push a branch can dispatch an edited copy of
  the workflow. An arm's prompt is unreviewed, so read its diff before dispatching. The canary uses
  `codex sandbox`, and the MCP check `codex mcp list`, not `codex exec`, so re-measure on a pin change.
  Reviewers may be able to read earlier results of the same experiment. Stored results have token-shaped text redacted, which an encoded token would pass.

## Codacy: `git` through `subprocess` in plugin scripts

Codacy's Bandit and Prospector_bandit engines flag three rules on any script that runs `git`, whatever
the arguments are (decided in #581, first seen on PR #579). They are pattern rules, not data-flow
rules, so no code shape of `subprocess.run(["git", ...])` avoids them:

| Rule | Fires on | Decision |
|---|---|---|
| B404 | `import subprocess` | Accept with `# nosec B404  # <reason>` on the import line |
| B603 | any `subprocess.run`/`Popen` call without `shell=True` | Accept with `# nosec B603 B607  # <reason>` on the line that opens the call |
| B607 | a list-form call whose first element is a bare name such as `"git"` | Covered by the same `# nosec B603 B607` comment |

Accept only a call that is list-form, has no `shell=True`, and takes its subcommand as a literal. A
call that puts untrusted text into the command is a real B603 finding: fix it in code. Put the reason
after a second `#`, not after `--`: Bandit reads every word after `nosec` as a test id, so the `--` form
prints a warning per reason word. Local `bandit`
honors the comments (0 issues, 24 skipped on the two #581 scripts); whether Prospector_bandit does too
is confirmed only by the Cloud CLI re-check below.

- **Do not replace the bare `git` with an absolute path** to satisfy B607. The command then becomes a
  variable, which Semgrep's `dangerous-subprocess-use` flags at severity Error, trading a Warning for
  an Error. A call that must take a variable command goes through a helper such as `_git` in `git-verify-fix-diff.py`
  (`git-review-ledger.py` has the same one, added for the PR #610 parity review).
- **Why inline comments:** a per-issue Codacy ignore keys on an issue id that changes when the code
  moves, so it needs re-applying after edits; a `# nosec` comment travels with the line and carries its
  reason. `.codacy.yml` `exclude_paths` is not a substitute for production scripts, because it drops a
  whole file from a whole engine (see the comments there for the test-harness exclusions).
- **Test-only code** keeps using the `.codacy.yml` test-harness exclusions, or Codacy's per-issue
  ignore (`codacy pull-request ... --ignore-issue <id> --ignore-reason TestCode`).
- **Precedent:** `plugins/workledger-kit/scripts/` (commit `4c2a6d49`), which predates the trailing-comment form
  (it uses `-- reason` and pairs calls with `# nosemgrep`; whether `nosemgrep` is also needed is not verified
  here, and the git-kit scripts carry none) and, from #581,
  `plugins/git-kit/scripts/git-verify-fix-diff.py` and `git-review-ledger.py`. Other git-kit scripts
  still carry the same unsuppressed findings; apply this convention when next touching them.
- **Re-check** with the Codacy Cloud CLI (`codacy pull-request <provider> <org> <repo> <n> --output
  json`, then keep the `Security` category) after the PR's analysis finishes, since the GitHub check
  annotations show only a capped subset.
