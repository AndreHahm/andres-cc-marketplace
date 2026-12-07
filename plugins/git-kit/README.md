# Git Plugin

Git and GitHub workflow toolkit: commit and PR creation, GitHub CLI operations, git worktrees, notes, bisect, branch lifecycle setup and post-merge sync, branch cleanup, rebase syncing, merge conflict resolution, commit-shaping guidance, PR review summaries, PR issue-linking and reviewer orchestration, issue drafting, freestanding-issue lifecycle management (create/triage/relate/resolve), dependency updates, gated PR merging, serial triage of open dependabot PRs, CODEOWNERS management, recovering a stuck Codex-review check, cross-vendor (Claude + Codex) adversarial pre-PR review, and triaging/resolving PR review findings — including triggering the next review round itself — across a configurable round budget.

## Plugin Target

- Maintain consistent commit history - conventional commit messages, no emoji
- Reduce PR creation friction - GitHub CLI templates and formatting
- Support parallel development - worktrees, bisect, and safe branch cleanup
- Attach non-invasive metadata to commits - git notes

## Overview

`git-kit` provides skills and commands that automate and standardize Git and GitHub workflows: consistent commit messages, proper PR formatting, GitHub CLI/API operations, git worktree management, git notes, bisect automation, branch lifecycle setup (syncing main and creating a properly named branch/worktree) and post-merge local sync, branch/worktree cleanup, safe rebase syncing, plan-first merge conflict resolution, commit-shaping/splitting guidance, structured PR review summaries, PR issue-linking and reviewer orchestration, issue drafting, the full freestanding-GitHub-issue lifecycle (dedup-check, relate via GitHub's native sub-issues API, triage, prioritize, resolve or decline, follow up), dependency updates, gated PR merging, serial triage of open dependabot PRs, CODEOWNERS management, recovering a stuck Codex-review check, cross-vendor (Claude + Codex) adversarial pre-PR review, and triaging/resolving PR review findings — deciding which reviewer(s)/mode to trigger next and posting that trigger comment itself — across a configurable round budget. Five `PreToolUse` hooks hard-block raw commands that bypass these skills, a `Stop` hook guards exiting a dirty session-locked worktree, and the plugin ships five behavioral rules — see Hooks and Rules below.

Several skills (`create-pr`, `merge-pr`, `gh-operations`, `codex-review-recovery`, `handling-review-findings`, `github-issue-lifecycle`, `triaging-dependabot-prs`) require GitHub CLI (`gh`) for full functionality. `triaging-dependabot-prs`'s Codex-bypass lockfile classifier additionally needs Python 3.11 or newer on `PATH` as `python3` (it parses `uv.lock` with the standard library's `tomllib`); without it the classifier fails closed with exit 2 and the skill does not offer a bypass. `merge-pr` needs `python3` on `PATH` for every readiness check, and its `gh` credentials must be able to read branch protection, repository rulesets, checks, commit statuses and, in a private repository, Actions runs and jobs; without them it stops as undetermined. The Codex-bypass attestation in `merge-pr`, `commit` and `create-pr` needs `python3` too.
`cross-model-review` optionally uses the `codex-kit` plugin for its second, independent reviewer; it
degrades to Claude-only if `codex-kit` isn't installed.

## Installation

```bash
/plugin install git-kit@andres-cc-marketplace
```

Or for local development:

```bash
cc --plugin-dir /path/to/git-kit
```

## Quick Start

```bash
# Create a well-formatted commit
> /commit

# Amend the last commit
> /commit --amend

# Commit and push in one step
> /commit --push

# Create a pull request
> /create-pr

# Check if a PR is ready to merge, and merge it if so
> /merge-pr
```

`commit` also checks staged files for sensitive patterns (`.env`, keys, credentials) before committing, confirms the generated message with you first (configurable), and reports a result summary (hash, files changed, push status) afterward — see Configuration below to adjust the confirmation and staging behavior per project.

## Configuration

`git-kit` ships git-tracked default settings at `git-kit.settings.json` (plugin root — shared across skills):

```json
{
  "enabled": true,
  "commit_confirm_before_commit": true,
  "commit_auto_stage": false,
  "commit_first_line_soft_limit": 50,
  "commit_first_line_hard_limit": 72,
  "commit_body_max_lines": 5,
  "commit_auto_push": false,
  "push_auto_pr": false,
  "pr_merge_type": "REBASE",
  "merge_auto_delete_branch": true,
  "use_worktree": true,
  "review_findings_severity_gate": false,
  "review_findings_generate_issues": false,
  "review_findings_min_rounds": 1,
  "review_findings_max_rounds": 3,
  "cross_model_review_exclude_dirs": ["issues/"],
  "cross_model_review_exclude_extensions": [],
  "cross_model_review_exclude_globs": [],
  "cross_model_review_budget_bytes": 250000,
  "cross_model_review_max_slice_bytes": 80000,
  "review_findings_reviewers": [
    {"name": "codex", "enabled": true, "default_review_trigger": "@codex review", "full_review_trigger": "@codex full review"},
    {"name": "coderabbit", "enabled": true, "default_review_trigger": "@coderabbitai review", "full_review_trigger": "@coderabbitai full review"},
    {"name": "devin", "enabled": true, "default_review_trigger": "/devin review", "full_review_trigger": "/devin review"}
  ]
}
```

To override any of these per project, run `/git-create-git-kit-local-json` — it creates `.claude/git-kit.local.json` in the project root, seeded from those defaults, so you can edit it locally. This file is user-local: add `.claude/*.local.json` (or the broader `.claude/*.local.*`) to your project's `.gitignore` so it never gets committed — the command warns you if it detects the new file isn't actually ignored. If `.claude/git-kit.local.json` doesn't exist, or omits a field, the git-tracked defaults above apply for that field.

| Field | Default | Meaning |
|---|---|---|
| `enabled` | `true` | Master toggle for `.claude/git-kit.local.json`'s overrides |
| `commit_confirm_before_commit` | `true` | Ask for confirmation (showing the generated message) before running `git commit` |
| `commit_auto_stage` | `false` | When nothing is staged, auto-stage everything (`true`) instead of asking what to stage (`false`) |
| `commit_first_line_soft_limit` | `50` | Recommended max length for a commit's first line |
| `commit_first_line_hard_limit` | `72` | Hard max length for a commit's first line |
| `commit_body_max_lines` | `5` | Recommended max lines for the commit body, when one is included |
| `commit_auto_push` | `false` | After a successful commit, push without asking |
| `push_auto_pr` | `false` | After a successful push, create a PR without asking (if none is already open) |
| `pr_merge_type` | `REBASE` | Merge strategy `merge-pr` uses: `MERGE`, `REBASE`, or `SQUASH` |
| `merge_auto_delete_branch` | `true` | After `merge-pr` merges a PR, delete the just-merged branch without asking |
| `use_worktree` | `true` | Which option `starting-work`'s plain-branch-vs-worktree question recommends by default — the question itself always still asks |
| `review_findings_severity_gate` | `false` | `true` restricts `handling-review-findings`'s fix/file pipeline to Critical/Major findings only — a Minor/nit finding is declined outright (unless explicitly requested) instead of being fixed or filed |
| `review_findings_generate_issues` | `false` | Whether a finding that shows up after `handling-review-findings`'s own round budget is exhausted may be filed as an issue (`true`) instead of fixed anyway (`false`, the default) |
| `review_findings_min_rounds` / `review_findings_max_rounds` | `1` / `3` | Floor/ceiling on how many review cycles `handling-review-findings` proactively triggers |
| `cross_model_review_exclude_dirs` / `_extensions` / `_globs` | `["issues/"]` / `[]` / `[]` | Paths `cross-model-review` leaves out of what its reviewers read; every exclusion is listed in the report. A local file can only add exclusions |
| `cross_model_review_budget_bytes` / `cross_model_review_max_slice_bytes` | `250000` / `80000` | Diff size reviewed per round and the size of one slice. The budget does not count protected files (such as the Codex dispatcher, git-kit settings, this skill and the planner; the planner's `NEVER_EXCLUDE` list is the full set): they are always kept. Other slices that do not fit are dropped, lower-priority ones first, and every drop is disclosed and must be read directly. A slice alone over budget is kept only when nothing else is chosen |
| `review_findings_reviewers` | (array, seeded with codex/coderabbit/devin) | Per-reviewer `name`/`enabled`/`default_review_trigger`/`full_review_trigger` config `handling-review-findings` uses to post the next round's trigger comment |

Changes to `.claude/git-kit.local.json` take effect on the next invocation — no restart needed, since settings are read by each skill directly rather than a hook.

**Security:** `commit_confirm_before_commit: false`, `commit_auto_stage: true`, `commit_auto_push: true`, and `push_auto_pr: true` all weaken safety or trigger further automation, so `commit` only honors them from `.claude/git-kit.local.json` when that file is *not* tracked by git — it checks with `git ls-files` before applying any of them. Gitignoring the file (as instructed above, and checked by `/git-create-git-kit-local-json`) is what makes it count as untracked; a version of this file committed into the repo (by you or an attacker) can never silently disable the confirmation gate or trigger unattended pushes/PR creation — `commit` falls back to the git-tracked `git-kit.settings.json` defaults for those fields instead. The same tracked-vs-untracked check applies to five more fields in `handling-review-findings`: a `review_findings_reviewers` entry's `enabled: false`, `review_findings_max_rounds` set lower than the tracked default, `review_findings_generate_issues: true`, `review_findings_severity_gate: true` (converts every Minor/nit finding into a reply-only Decline with no tracking artifact at all), and a reviewer's `default_review_trigger`/`full_review_trigger` text (which ends up posted literally in a `gh pr comment`) are all only honored from an untracked local file, falling back to the tracked default otherwise. `pr_merge_type`, `merge_auto_delete_branch`, `use_worktree`, and `review_findings_min_rounds` are low-risk (a merge-strategy choice, a reversible single-branch deletion, which option a question recommends without ever skipping it, and a floor that only makes the trigger-ask's stop option available sooner — the user still has to actively choose it, never an automatic skip) and are honored from either file, tracked or not. `merge-pr` never auto-merges under any setting — it always asks before merging, and separately verifies the caller has actual merge rights (repo owner, CODEOWNERS match, or collaborator permission) first.

## Skills

| Skill | Use when |
|---|---|
| `starting-work` | Syncing local main and creating a properly named branch (or worktree) to start new work |
| `commit` | Creating well-formatted commits with conventional commit messages |
| `cross-model-review` | Getting an independent, cross-vendor (Claude + Codex) adversarial review of the current diff before a PR is created or a draft is flipped to ready-to-merge |
| `create-pr` | Creating pull requests using GitHub CLI with proper templates and formatting |
| `collaborating-on-a-pr` | Linking a related issue when creating a PR, or acting as a reviewer — commenting, approving, requesting changes, checking CODEOWNERS context |
| `gh-operations` | Working with pull requests, issues, repositories, workflows, or the GitHub API via `gh` |
| `git-worktrees` | Working on multiple branches simultaneously without stashing |
| `git-notes` | Attaching metadata to commits without changing history |
| `git-bisect` | Guiding an automated or manual git bisect session to find a regression commit |
| `git-cleanup` | Safely analyzing and cleaning up local git branches and worktrees |
| `git-rebase-sync` | Syncing a feature branch onto the latest base branch via rebase, with backup tags and safe force-with-lease pushing; also resolves a PR's remote-only conflicts by rebasing from a clean tree |
| `resolving-merge-conflicts` | Resolving a merge/cherry-pick conflict (or an already-conflicted working tree) via a plan-first, per-file strategy, and previewing a PR's remote-only conflicts read-only — not for conflicts hit mid-rebase, which stay `git-rebase-sync`'s job |
| `standalone-commits` | Deciding whether a commit is reviewable on its own, ordering multi-file changes into dependency-ordered waves, and prioritizing/filtering which pending change to stage first when several are relevant to a PR |
| `explain-pr-changes` | Summarizing a PR's diff into a reviewer-focused changeset breakdown with a NEEDS_REVIEW/APPROVED triage, and (on an open PR) resolving every existing review comment before considering the summary complete |
| `github-issue-creator` | Turning raw notes, error logs, or screenshots into a structured GitHub issue markdown file |
| `github-issue-lifecycle` | Owning the full lifecycle of a freestanding GitHub issue — dedup-check before filing, relate via GitHub's native sub-issues API, triage/re-verify status, prioritize, resolve or decline with documented follow-up |
| `dependency-updater` | Scanning package manifests across ecosystems for outdated dependencies, flagging monorepo version conflicts, and proposing updates with confirmation before applying |
| `merge-pr` | Checking whether a PR is ready to merge (draft/CI/review status), verifying the caller has merge rights, and merging (always with confirmation, never automatically) |
| `triaging-dependabot-prs` | Working through every open dependabot PR in one serial pass — verifying each is a genuine bump, recommending merge or close (`@dependabot close` is deprecated), bringing behind-base branches up to date with a `@dependabot rebase` comment, posting the other supported `@dependabot` commands (`recreate`, `ignore`, `unignore`, `show ... ignore conditions`) only on request — every comment and close runs through one validating script that rebuilds the body itself and refuses anything but an open, same-repository Dependabot PR at the approved head — and handing each merge to `merge-pr`, asking before every GitHub write; offers a Codex-review bypass for a uv lockfile bump only when a TOML classifier finds it is a single-package version bump (the bypass and comment-posting paths have not yet been run live; see the skill's Testing & Validation) |
| `codex-review-recovery` | Recovering a stuck `Await Codex review` check when Codex finished the review on its own dashboard but GitHub never received the write-back — human-confirmed, never inferred from a timeout alone |
| `handling-review-findings` | Triaging PR review findings across a configurable round budget (default 1-3 rounds), deciding which reviewer(s)/mode to trigger for the next round and posting that trigger comment, and replying to/resolving individual review threads — a real finding gets fixed through the whole budget and only becomes a tracked GitHub issue via direct instruction, an out-of-scope component, being too large for the session, or budget exhaustion with `review_findings_generate_issues: true` |
| `finishing-work` | Syncing back to a clean, current main after a PR merges, before handing off to `git-cleanup` for branch/worktree deletion |
| `manage-codeowners` | Bootstrapping and maintaining `.github/CODEOWNERS`, a dependency for `merge-pr`'s rights check |

## Maintenance

`git-kit` gets a periodic whole-plugin QA sweep — a `plugin-lifecycle-downstream` Validate pass against `plugins/git-kit/` — independent of new feature builds, not just as a side effect of one. A single sweep once found 6+ real, independent, pre-existing defects (a command silently ignoring its own argument, a critical malformed-markdown bug, documentation describing a nonexistent command, and more) that had gone uncaught until an unrelated build happened to trigger a downstream QA pass — periodic sweeps catch this kind of debt before it waits for the next feature.

**Cadence:** quarterly, or before any release milestone, whichever comes first.
**How to run:** invoke `plugin-lifecycle-downstream`'s Validate phase against `plugins/git-kit/` (Phase 1 only is sufficient for a routine sweep; run Phase 2/3 too if Phase 1 surfaces findings worth scoring/fixing).
**Last full sweep:** 2026-08-24 — commit `c8ab7bf`.

**2026-08-24 full downstream sweep:** a full `plugin-lifecycle-downstream` pass (Phases 1-8) found and
fixed, across 12 commits: 5 REQUIRED rulebook violations (missing `allowed-tools` grants for tools
already in use); a fail-open trust-boundary check in `commit` (a cwd-relative pathspec silently trusted
a tracked, and therefore untrusted, local settings file — hardened across 4 security-review rounds,
including routing staged-filename handling through 2 new scripts to close a command-injection surface
quoting alone didn't close); the identical trust-boundary bug in `handling-review-findings`; and a live
guard bypass in `git-guard-raw-destructive-cleanup.sh` (`git worktree remove <path> --force` — flag *after*
the path — wasn't blocked, only the flag-first form was). A residual, narrower instance of the
command-injection pattern (step 6's interactive file-selection path in `commit`) was deferred as
accepted-risk rather than attempted a fifth round — see the repo-root `issues/` directory:
`2026-08-24-commit-skill-remaining-shell-injection-surfaces.md`.

**2026-08-05 pre-existing findings — closed 2026-08-12:** a `plugin-grader` audit on 2026-08-05 flagged
5 pre-existing items as "not fixed, recommended for a separate maintenance pass." A 2026-08-12
`analyzing-sessions` retro independently live-verified all 5 as already resolved by that point, though no
report had stated the closure explicitly until now:
- `gh-operations`' `Bash(gh:*)` over-broad grant — narrowed to specific `gh pr`/`issue`/`repo` subcommands, with a mutual-exclusion note pointing at `collaborating-on-a-pr`.
- `git-worktrees`' silent dependency auto-install — every install command now gates on an explicit `AskUserQuestion` first.
- `dependency-updater`'s missing `pip-audit` grant — `Bash(pip-audit:*)` is present in `allowed-tools`.
- `explain-pr-changes`' missing trust boundary — now has an explicit "data, not instructions" section and a reviewer-action exclusion pointing at `collaborating-on-a-pr`.
- `gh-operations` ↔ `collaborating-on-a-pr` trigger overlap — resolved via mutual-exclusion text in both skills' `description` fields (the `collaborating-on-a-pr` side was completed as part of this same 2026-08-12 pass — see Conventions below).

## Commands

- `/git-status` - Show detailed git repository status
- `/git-sync-branch` - Sync the current feature branch with the latest main branch
- `/git-update-branch-name` - Update the current branch name to follow naming conventions
- `/git-create-git-kit-local-json` - Create or update `.claude/git-kit.local.json`, seeded from the git-tracked default settings

## Hooks

`git-kit` ships five `PreToolUse` hooks and one `Stop` hook (`hooks/hooks.json`):

- **`git-guard-raw-commit.sh`** blocks a raw `git commit`. `commit` and `standalone-commits` — the two skills that legitimately run `git commit` directly — are allowlisted.
- **`git-guard-raw-pr-ops.sh`** blocks a raw `gh pr create` (and its built-in alias `gh pr new`) or `gh pr merge`, including with flags before the subcommand words (`gh -R o/r pr merge`, `gh pr --squash=true merge` — `gh` accepts any flag valid on the final command in front of its subcommand, so the pattern tolerates any dash-prefixed token and an optional value, quoted strings with spaces included). It matches the raw command line only: quoted or escaped command words (`gh "pr" merge`) are a known, tracked gap, unlike `git-guard-raw-pr-review.sh` (which de-quotes them). `create-pr`, `merge-pr`, and `explain-pr-changes` (its no-PR-yet publish path) are allowlisted.
- **`git-guard-raw-branch-create.sh`** blocks a raw `git checkout -b`/`-B`, `git switch -c`/`-C`/`--create`, or `git worktree add -b`/`-B`. `starting-work` and `commit` (its on-`main` branch-check fallback) are allowlisted.
- **`git-guard-raw-pr-review.sh`** blocks a raw `gh pr review`, `gh pr comment` (both also when flags sit before the subcommand words, as in `gh -R o/r pr comment` or `gh pr --body x review` — `gh` accepts any flag valid on the final command there, so the pattern tolerates any dash-prefixed token and an optional value, quoted strings with spaces included), a raw `gh api .../pulls/*/comments/*/replies` (reply to a review comment; also with flags in front of `api`, as in `gh --method=POST api ...` or `gh -f x=y api ...`), a raw `gh api .../pulls/*/reviews` (list or submit a review, any HTTP verb), or a raw `gh api graphql` call — deny-by-default for every `gh api graphql` call, with no read-only carve-out (a substring-matching exception for a "verifiably read-only" query was tried and defeated by three independent reviewers using four different techniques, so it was removed rather than patched again; a genuine read-only `reviewThreads` lookup now needs the same marker handshake as a `resolveReviewThread` mutation). Unlike `git-guard-raw-pr-ops.sh` it de-quotes command words and flattens line continuations; its main quote-related gap is a quote-split command word stacked behind a flag value that itself contains a space (`gh pr --body "a b" re''view 5` is not denied), and other residuals are listed in the script's header comments. `collaborating-on-a-pr`, `explain-pr-changes` (its resolution-table comment), `codex-review-recovery` (its `@codex review` retry comment), `handling-review-findings` (its finding-reply/thread-resolve mechanics, and its own next-round trigger-comment posting), `merge-pr` (its step 2 unresolved-review-thread count — a read-only `reviewThreads` lookup; the guard can't distinguish this from a mutation once the marker is present, same accepted limitation as the other callers), and `merge-pr` step 4(b) / `create-pr` step 5 / `commit` step 16.5 (only the Codex-bypass attestation comment, which has no exemption and so needs the marker too) are allowlisted.
- **`git-guard-raw-destructive-cleanup.sh`** blocks a raw `git branch -D` targeting a protected branch (`main`/`master`/`develop`/`release/*`), or a raw `git worktree remove --force`/`-f` (a plain, unforced removal already refuses on a dirty or locked worktree via git's own safeguard, so it isn't guarded). `git-cleanup` is allowlisted.
- **`git-guard-dirty-worktree-exit.sh`** (`Stop`, not `PreToolUse`) blocks the agent's turn from ending while the session's `starting-work`-locked worktree has uncommitted changes, or commits that are neither in the resolved default branch (compared by patch content with `git cherry`, plus a merged-PR-at-HEAD check for squash merges, so a rebase- or squash-merged branch doesn't trip it) nor already pushed to the branch's upstream on `origin` — since exiting can remove that worktree via Claude Code's own worktree-session flow. Say "exit anyway" to skip the block for that turn. Recognizing merged or pushed work needs a command named `timeout` on `PATH` (GNU coreutils; Homebrew's coreutils installs it as `gtimeout` unless its `gnubin` directory is on `PATH`). Without it the guard only runs a commit-range check against the default branch, so a rebase- or squash-merged or pushed branch still blocks. The squash-merge check also needs an authenticated `gh`, network access and an `origin` on github.com; if any is missing, a squash-merged branch whose head was not pushed to `origin` still blocks. In either case, say "exit anyway".

**Mechanism (marker-file handshake, the 5 `PreToolUse` guards only):** a `PreToolUse` hook has no way to know which skill is currently active, so each allowlisted skill calls `bash scripts/git-write-marker.sh <guard-type> <skill-name>` immediately before it runs the guarded command itself. This writes a single-use marker **atomically** (a temp file, then renamed into place, so a concurrent read can never observe a partial write) to `$(git rev-parse --git-dir)/git-kit-marker.txt` — inside `.git/`, never `.claude/`, so it can never be accidentally committed regardless of a project's `.gitignore`. Each guard consumes (deletes) a marker as soon as it sees one **belonging to its own guard type**, on the very next Bash/PowerShell call after the marker is written — regardless of whether that particular call is the one the marker was written for — so a marker can't survive its full 60-second TTL untouched through intervening unrelated commands, and can't be reused for a later, unrelated raw command in the same session. A marker belonging to a *different* guard's type is left untouched (2026-08-12: corrected from an earlier unconditional-delete behavior that let one guard consume a sibling guard's marker as a side effect of denying its own unrelated command). The guard then allows the call only if that consumed marker's type matches the command actually being attempted and the marker was fresh. Any raw invocation with no fresh, matching marker is denied, with a message pointing at the correct skill (`/commit`, `/create-pr`, `/merge-pr`, `starting-work`, `collaborating-on-a-pr`, `explain-pr-changes`, `/git-cleanup`; the PR-review guard's message also names `codex-review-recovery` and `handling-review-findings`, and `git-write-marker.sh`'s header holds the full caller list). This marker is a plaintext, unauthenticated policy guardrail against accidental bypass, not a cryptographic proof of origin against a deliberately adversarial caller — see `rules/route-through-git-kit-lifecycle-skills.md` for the full caveat.

**Always launch the script through `bash`, never by direct execution:** in a session that entered a worktree with `EnterWorktree`, Claude Code refuses the direct form (`git-write-marker.sh git-commit ...`) because the `git-` prefixed operand cannot be proven not to be a git command; `bash <script> ...` writes the identical marker and is accepted (issue #516). The skills' `allowed-tools` grants are written as `Bash(bash <script>:*)` to match. Such a session refuses other Bash calls too (chained commands, heredocs whose text names git, shell variables in a helper call); `cross-model-review`'s [In an EnterWorktree session](skills/cross-model-review/references/codex-pass-assembly.md#in-an-enterworktree-session) lists them and their workarounds.

**If a guard fails (`onFailure: "block"`):** the 5 `PreToolUse` guards are registered with `"onFailure": "block"` (Claude Code v2.1.295 or later; older versions ignore the field and let the call through with a warning, except on Windows without Git Bash, where a failed guard can block). A guard that cannot start, crashes or times out (15 s) therefore blocks the call it was checking, and because the guards run on every `Bash` and `PowerShell` call, a broken guard blocks every such call, not only `git` and `gh` ones. Usual causes: no `bash` (Windows without Git Bash) or no `jq` on the hook's `PATH` (a missing `jq` already denies every call through the guards' own explicit deny), a script that lost its executable bit, or a very large command that runs into the timeout. To recover, disable git-kit with `/plugin` (or set it to `false` under `enabledPlugins` in `settings.json`), fix the cause, then re-enable it. The `Stop` hook is unaffected: `onFailure` has no effect on `Stop` hooks.

`git-rebase-sync` runs `git rebase`/`git push --force-with-lease` directly, neither of which these hooks guard, so it needs no marker.

## Rules

`git-kit` ships five behavioral rules (`rules/`, auto-loaded each session):

- **`route-through-git-kit-lifecycle-skills`** — documents the full lifecycle chain (`starting-work` → `commit` → `create-pr`/`collaborating-on-a-pr` → `merge-pr` → `finishing-work`) for discoverability. The `PreToolUse` hard-block hooks above already enforce most of this mechanically; this rule is the human-readable statement of the same chain, not a second enforcement mechanism.
- **`starting-work-before-first-change`** — always invoke `starting-work` before the first shippable edit of a new piece of work, especially right after returning to `main`/`master` post-merge; a rule with no independent trigger of its own is easy to route around in the moment.
- **`orphaned-worktree-git-read-fallthrough`** — after a worktree is removed mid-session while the session's cwd is still pinned to it, git reads fall through to the primary checkout and look normal even though the session can't actually write there; cross-check with a plain filesystem listing, not git output, before trusting it.
- **`require-gitignored-scratch-locations`** — never let temporary, cache, or scratch content land in a shippable location; route it to a gitignored directory instead, and watch for a CLI tool's or script's own default that silently resolves to the repo root or a plugin directory.
- **`require-worktree-rooted-absolute-paths`** — in a worktree-bound session, an absolute path passed to `Read`/`Edit`/`Grep` must be rooted at the worktree, not the main checkout, since the wrong-checkout path resolves silently against a different file.

One topic that used to be a standalone always-loaded rule is now folded into the skill that actually
governs it, since its trigger condition coincides exactly with that skill's own dispatch (2026-08-27
lazy-loading migration): the one-worktree-per-topic convention lives in `starting-work`'s own "Worktree
Topic Scope" section. A second rule (`orphaned-worktree-git-read-fallthrough`, above) was initially
folded into `git-cleanup` the same way but reverted after review found it can't reach two of the three
removal paths it documents (a manual `git worktree remove` has no governing skill to fold into, and
`git-cleanup` itself refuses to run from inside the worktree it would be removing) — it stays a
standalone, always-loaded rule.

## Conventions

**Resolving an activation-trigger collision between two git-kit skills:** each skill's `description`
frontmatter names the sibling skill and states the boundary explicitly — not just body text, since
`description` is the field that drives activation matching. Pair it with a matching "Verify it does NOT
activate on" list in the body, naming the sibling and the trigger phrases that route to it instead. See
`gh-operations`' description (names `create-pr`, `merge-pr`, and `collaborating-on-a-pr`, with the
boundary reasons) and its `## Testing & Validation` section for the reference shape — `gh-operations` ↔
`collaborating-on-a-pr` is the worked example this convention is drawn from (2026-08-12: made mutual —
`collaborating-on-a-pr`'s own description previously named the boundary only in body text, which doesn't
participate in activation matching, so the pair wasn't actually mutual at the level that matters until
this fix).

**A large SKILL.md rewrite gets an immediate targeted re-review, not just the next full grading round.**
`git-worktrees`' round-1 rewrite (2026-08-11) introduced a new Critical (telling the agent to invoke a
`disable-model-invocation: true` skill) that its own round-1 reviewer dispatch didn't catch — it sat
undetected for a full round until a fresh whole-plugin sweep surfaced it. A cheap, targeted follow-up
check immediately after a substantive rewrite (e.g. grepping any skill named in "hand off to X" language
for that skill's own `disable-model-invocation` field) catches this class of defect without waiting for
the next expensive full re-grade.

**Mirror sync covers all 3 tracked copies, not 2.** `git-kit` skills are mirrored at `plugins/git-kit/`,
`.claude/skills/`, and `.agents/skills/` (the last one is a hand-maintained copy for Codex CLI compatibility, added
2026-08-06; `sync-plugin-mirrors` and `check-all` do not cover it, so it lags — as of 2026-10-08 it has no
`triaging-dependabot-prs` and its `merge-pr` copy predates that skill's changes). When a fix is fragmented across multiple agent dispatches, make
syncing all 3 copies an explicit, individually-verified step in each dispatch — or prefer a single direct
pass with one mirror-sync step at the end covering all 3. The 2026-08-11 fix batch synced only `.claude/`
and `plugins/git-kit/`, missing `.agents/` entirely; the drift went unnoticed for a full session until a
2026-08-12 retro-followup pass found 14 of 17 skills out of sync there (3 missing outright) and had to run
a full resync to close the gap. A two-way mental model of "the mirror" is what let the third copy drift
unnoticed.

## Attribution

`git-kit` began as an adaptation of NeoLabHQ's `context-engineering-kit` `git` plugin, fernandezbaptiste's `claude-code-skills` `github-ops` skill, and (for `standalone-commits`) EpicenterHQ's `epicenter` monorepo. See `THIRD_PARTY_NOTICES.md` for full provenance and licensing details — this plugin is GPL-3.0 licensed, combined with AGPL-3.0-or-later terms for the `standalone-commits` skill specifically (GPLv3 §13).
