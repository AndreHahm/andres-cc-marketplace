# Verification Log

Dated "verified live" notes for specific steps in `SKILL.md`, extracted to keep that file under R13's
line budget (same reason `references/test-scenarios.md` and `references/bot-trigger-mention-incident.md`
were already extracted — see `SKILL.md`'s Testing & Validation section for the pointer back here).

**Step 3.5 (`git-check-pr-title.py`) — verified live, 2026-08-16:** confirmed `PASS` on a real compliant title
(`docs(plugin-devkit): ...`, used for PR #42) and `FAIL` with the correct reason on three synthetic bad
titles — a `style:`-typed title (rejected: not in this repo's allowed-type list, even though `style` is a
valid `commit` type), a `ci:`-typed title (same reason), and an uppercase-scope title (rejected: fails the
title regex). All four results matched `pr_policy.py`'s actual behavior, called directly rather than
reimplemented.

**Step 3.75 (assignee resolution) — verified live end-to-end, 2026-08-16:** `gh api user --jq '.login'`
resolved correctly, and this exact `create-pr` run used it to create a real PR (#43) with
`--assignee AndreHahm` — `gh pr view 43 --json assignees` confirmed the assignee actually landed. The
`gh repo view --json owner --jq '.owner.login'` fallback path resolved correctly too, though wasn't
exercised as the active path (the primary `gh api user` lookup succeeded) — and since this repo's
authenticated user and owner are the same account, a real divergence between primary and fallback still
isn't covered; a multi-maintainer repo would be needed to observe that.

**Best Practice 6 and step 5's reason check (no literal bot-trigger mentions) — 3 rounds, PR #257/#258,
2026-08-31:** see `references/bot-trigger-mention-incident.md` for the full narrative (rounds 1-2 from
PR #257, round 3's two findings — the bypass-reason gap and this file's own R13 line-count fix — from
Codex and Devin's automated review of PR #258 itself). No fresh `skill-tester` eval re-run for any
round; each was verified by re-observing the real PR/GitHub Actions state after applying it.

**Pre-flight Checks step 3.5 (session open-issues check) — added 2026-09-08:** documentation-only
Testing & Validation coverage (concrete scenarios plus the quality-gates checklist in `SKILL.md`), not a
fresh `skill-tester` eval run — this is a new, narrow decision procedure layered onto an already-tested
skill, verified by re-reading it against the scenarios in `references/test-scenarios.md` rather than a
blind-comparison eval.

**Step 3.85 (priority-label resolution) — added 2026-09-14:** verified live — `gh pr create --help`
confirms `-l, --label name` exists as documented, and `gh label list --search "p:"` confirmed all four
`p: critical`/`p: high`/`p: medium`/`p: low` labels already exist in this repository.
**`skill-tester` blind-comparison eval (eval-5, iteration-2, 2026-09-14):** Full Pipeline,
`evals/create-pr/workspace/iteration-2/benchmark.json` — with_skill 80% (4/5 assertions), baseline 0%
(0/5) — baseline invented a generic `priority: high` label (missing this repo's `p: critical` tier
for a security-relevant bug) and omitted a label entirely for the ambiguous-tier case, the exact
anti-pattern step 3.85 exists to prevent. One honest near-miss on the with_skill side: for the
ambiguous refactor case, it resolved `p: low` (reading the change as matching the "cosmetic or
nice-to-have" criterion directly) rather than the `p: medium` default the eval expected — a
defensible reading of the documented criteria, not a failure to apply a label, but flagged here since
it didn't match the specific assertion as written.

**Step 3.85 — round-1 automated PR review findings (PR #326), fixed 2026-09-14:**
1. **Codex (P2):** step 3.85 unconditionally required this repo's own `p:` taxonomy, which would have
   blocked `/create-pr` in any other repository installing `git-kit` (a general-purpose plugin, per its
   own `plugin.json` description) without that taxonomy adopted. Confirmed real. Fixed by scoping the
   step to "this repository only — a no-op elsewhere," matching step 3.5's own existing
   repository-detection pattern (check whether `docs/github-label-taxonomy.md` exists before requiring
   anything). Applied the same scoping to `github-issue-lifecycle`'s Step 5.5 and Step 7, which Codex's
   finding explicitly named as sharing the same gap.
2. **CodeRabbit (Minor):** independently found the exact ambiguous-refactor discrepancy already
   disclosed above (eval-5 Part B expected `p: medium`, with_skill resolved `p: low`). Fixed by
   tightening `p: low`'s own criteria to require an explicit cosmetic/nice-to-have signal, rather than
   being inferable by elimination for a merely-ambiguous change — an internal refactor with no stated
   cosmetic framing now stays at the `p: medium` default. Both verified by re-reading the new wording
   against the finding each addresses, and (for finding 1) against `git-kit`'s own `plugin.json`
   description confirming it's genuinely repo-agnostic.

**`skill-tester` blind-comparison eval (eval-6, iteration-3, 2026-09-14):** Full Pipeline,
`evals/create-pr/workspace/iteration-3/benchmark.json` — with_skill 100% (4/4 assertions), baseline
50% (2/4) — baseline correctly omitted a label in the no-taxonomy repo but, without the tightened
wording, explicitly resolved `p: low` for the unframed refactor ("absent any such signal, 'low' is
the best-fit choice") — the exact anti-pattern the fix targets, confirming the fix's own necessity.

## 2026-10-08 — step 5 attestation follows the shared protocol's marker-before-comment ordering

`plugin-lifecycle-downstream` QA on the `triaging-dependabot-prs` branch changed the shared protocol
(`../../references/git-bypass-attestation-protocol.md` step 3(c)) so the `gh-pr-review` marker is written
in its own `Bash` call immediately before the attestation comment; step 5 follows that protocol, so only
`references/test-scenarios.md` and `scripts/smoke_test.py` changed (5 checks pass, run by `smoke-tester` on
2026-10-08). Not run: any live `create-pr --bypass-codex-review`; the marker handshake with the guard on a
real attestation comment has not been exercised end to end. The protocol now also requires the attestation
marker to be the last thing in the comment body; this skill posts the marker alone, so it is unaffected.

**Step 3.5's `-z` comparison (moved here from `SKILL.md` for R13, issue #878):** converting `-z`'s NUL
separators to newlines (e.g. via `tr '\0' '\n'`) before comparing makes a filename containing a literal
newline byte indistinguishable from two separate filenames split at that byte, reintroducing exactly the
ambiguity `-z` exists to prevent (Codex's automated review, PR #301, 2026-09-08, round 3 — an earlier fix
converted to newlines for readability). `-z` alone (never `-c core.quotePath=false`, and never the bare
`git diff --name-only` form) disables path quoting entirely, for every character class — non-ASCII bytes,
control characters, backslashes, double-quotes — per `git help config`'s own `core.quotePath` entry:
"Double-quotes, backslash, and control characters are always escaped regardless of the setting of this
variable" (rounds 1 and 2 fixed the non-ASCII and general-control-character cases; round 3 fixed the
newline case the round-2 fix's own `tr` step reintroduced). `grep -z` treats the input as NUL-separated
records; `-x` requires a whole-record exact match; `-F` treats `P` as a literal string, not a pattern —
together these avoid both the newline collision and any accidental substring or glob match.

**Earlier run records (moved here from `SKILL.md` for R13, issue #878):** 2026-11-26, `evals/create-pr/workspace/iteration-7/` — eval 3 re-run after step 6 stopped invoking `collaborating-on-a-pr` and checks the closing line itself (PR #925), Quick Workflow, `with_skill` only, 6 of 6, with assertions 2 and 3 rewritten for that design. Previous record: 2026-11-24, `evals/create-pr/workspace/iteration-6/` — eval 4 re-run after the marker moved from `jq` to `git-bypass-attestation-marker.py` (issue #861), Quick Workflow, `with_skill` only, 4 of 4. Previous record: 2026-11-21, `evals/create-pr/workspace/iteration-5/` — evals 7-8 (accepted findings carried into the body, issue #808), `skill-tester` Quick Workflow dry runs, `with_skill` only, 5/5; 2026-10-08, `scripts/smoke_test.py` (5 checks pass; structural only, no live bypass run).
