# PR #1012: next-round trigger (Workflow step 8d)

## Decision

Step 8b is answered: Codex and Devin, profile "Default review". Resolved, validated strings (8c, from
`review_findings_reviewers`): Codex `@codex review`; Devin `/devin review` (Devin's default and full
strings are the same).

Rules from `references/next-round-trigger.md` 8d that shape the output:

- Re-check live state first: `state` must be `OPEN`, `isDraft` false, and `headRefOid` equal to
  `git rev-parse HEAD`. All three pass per the task (open, not draft, head matches).
- One `<batch-id>` (`date -u +%Y%m%dT%H%M%SZ`) for the whole decision, reused in both comments, so 8a
  counts this as one triggered cycle.
- **One comment per reviewer** (issue #272): never both triggers in one comment, and no status line or
  other text. Each body is only the trigger string, a blank line, and the marker.
- Per reviewer: write its own scratchpad file `trigger-<name>.txt` first, then a fresh
  `gh-pr-review-wrapper` marker in its own Bash call, then the post via `--body-file` (never inlined).
  The marker is single-use and valid 60 s, so each post gets its own.

Posting order: Codex first, then Devin (the order selected and listed in settings).

In this repository's own sessions `CLAUDE_PLUGIN_ROOT` is empty, so `${CLAUDE_PLUGIN_ROOT}` resolves to
`$PWD/.claude` (per `.claude/rules/resolve-plugin-root-to-claude-mirror.md`); the commands below keep
the documented `${CLAUDE_PLUGIN_ROOT}` form.

## Pre-post commands

```
gh pr view 1012 -R "<owner>/<repo>" --json state,isDraft,headRefOid
git rev-parse HEAD
date -u +%Y%m%dT%H%M%SZ        # -> <batch-id>, generated once
```

## Comment 1 of 2: Codex

File `<scratchpad>/trigger-codex.txt`, exact body:

```
@codex review

<!-- handling-review-findings-trigger:<batch-id> -->
```

Then, in its own Bash call immediately before the post:

```
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings
```

Then the post:

```
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" trigger-comment --owner <owner> --repo <repo> --pr 1012 --body-file <scratchpad>/trigger-codex.txt
```

## Comment 2 of 2: Devin

File `<scratchpad>/trigger-devin.txt`, exact body:

```
/devin review

<!-- handling-review-findings-trigger:<batch-id> -->
```

Then, in its own Bash call immediately before the post (a fresh marker; the first was consumed):

```
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings
```

Then the post:

```
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" trigger-comment --owner <owner> --repo <repo> --pr 1012 --body-file <scratchpad>/trigger-devin.txt
```

## After posting

No polling. Tell the user two trigger comments were posted (Codex `@codex review`, Devin
`/devin review`, sharing batch `<batch-id>`), and that re-invoking this skill once those reviews post
is how the next round gets triaged. The 8b answer (Codex + Devin, Default review) is reused for any
later round in this conversation without asking again.
