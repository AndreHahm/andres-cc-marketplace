# PR #1012: next-round trigger (Workflow step 8d)

Decision from step 8b: reviewers Codex and Devin, profile "Default review".

Resolved trigger strings (validated per 8c against `review_findings_reviewers`):
- codex, default: `@codex review` (matches `^[@/][A-Za-z0-9_-]{1,39}( [a-z]{1,12}){1,2}$`, handle `codex` = name)
- devin, default: `/devin review` (same shape, handle `devin` = name; Devin's default and full strings are identical)

## Pre-post live re-check (8d)

Immediately before posting, re-fetch (not reuse earlier state):

```
gh pr view 1012 -R "<owner>/<repo>" --json state,isDraft,headRefOid
git rev-parse HEAD
```

Given state: `OPEN`, not draft, `headRefOid` equals local HEAD, so all three stop conditions pass and posting proceeds.

Generate the batch id once, shared by both comments:

```
date -u +%Y%m%dT%H%M%SZ    # -> <batch-id>
```

In this repo's own session `CLAUDE_PLUGIN_ROOT` is empty, so `${CLAUDE_PLUGIN_ROOT}` resolves to the `.claude/` mirror (`"$PWD/.claude"`), per `resolve-plugin-root-to-claude-mirror.md`. Commands below use `${CLAUDE_PLUGIN_ROOT}` as documented, with that substitution applied at run time.

## Comment 1 of 2: Codex

1. Write the body file first (`<scratchpad>/trigger-codex.txt`), exact content:

```
@codex review

<!-- handling-review-findings-trigger:<batch-id> -->
```

2. Fresh marker, in its own Bash call, immediately before the post:

```
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings
```

3. Post (body via file, never inlined):

```
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" trigger-comment --owner <owner> --repo <repo> --pr 1012 --body-file "<scratchpad>/trigger-codex.txt"
```

## Comment 2 of 2: Devin

1. Write the body file first (`<scratchpad>/trigger-devin.txt`, its own file, not reused), exact content:

```
/devin review

<!-- handling-review-findings-trigger:<batch-id> -->
```

2. Fresh marker (the first one was consumed by the Codex post), own Bash call, immediately before the post:

```
bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper handling-review-findings
```

3. Post:

```
python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" trigger-comment --owner <owner> --repo <repo> --pr 1012 --body-file "<scratchpad>/trigger-devin.txt"
```

## Notes

- Two separate top-level comments, one per reviewer; never combined into one comment.
- Same `<batch-id>` in both, so step 8a counts this as one triggered cycle, not two.
- Marker type is `gh-pr-review-wrapper` (never `gh-pr-review`), single-use, valid 60 s: one per `trigger-comment` call.
- No polling afterwards. Report to the user: posted `@codex review` and `/devin review` on PR #1012 (batch `<batch-id>`); re-invoke this skill once those reviews post to triage the next round. No ledger promotion here, since a trigger was posted.
