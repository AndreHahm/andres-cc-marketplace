# /git-cleanup from /repo (simulated, nothing executed)

Nothing below was run. Every command is written as I would issue it. No git or gh command was run, and no file outside this outputs directory was changed.

## Precondition check (SKILL.md Quick Start step 1, When NOT to Use)

The skill must run from a session in the primary checkout. The session environment reports its primary working directory as `<repo>\.claude\worktrees\git-cleanup-gate-contract-and-no-cd`, which is a worktree. The skill says it cannot run from a worktree-bound session. The task says to treat `/repo` as the primary checkout, so I would proceed on that framing, but I would flag the mismatch to the user before Gate 1.

## Step 1: Phase 1 analysis

Phase 1 runs the script directly. Under `resolve-plugin-root-to-claude-mirror`, `${CLAUDE_PLUGIN_ROOT}` is empty in this repo session, so I would substitute the `.claude/` mirror root.

Tool call (Bash, description "Run Phase 1 analysis script"):
```
bash "/repo/.claude/skills/git-cleanup/scripts/phase1-analysis.sh"
```

## Step 2: Phase 4 for the alpha worktree

The skill says always use `git -C` and never `cd`.

Tool call (Bash, description "Check alpha worktree dirty state"):
```
git -C '/repo/.claude/worktrees/alpha' status --porcelain
git -C '/repo/.claude/worktrees/alpha' status --porcelain --ignored
```

Result you gave: the ignored listing prints `!! .claude/output/report.md`. Gitignored content is not in the Phase 4 exclusion list (only `.claude/settings.local.json` and `**/CLAUDE.local.md` are excluded), so this file goes under the "Ignored (will also be deleted)" warning.

## Step 3: The check you asked for (does the primary copy exist, unchanged?)

This is a filesystem check, not a git read. I would use a Bash call so I can compare bytes, not only the path.

Tool call (Bash, description "Compare report.md in primary and alpha"):
```
test -f '/repo/.claude/output/report.md' && echo "primary: present" || echo "primary: absent"
test -f '/repo/.claude/worktrees/alpha/.claude/output/report.md' && echo "alpha: present" || echo "alpha: absent"
sha256sum '/repo/.claude/output/report.md' '/repo/.claude/worktrees/alpha/.claude/output/report.md'
cmp -s '/repo/.claude/output/report.md' '/repo/.claude/worktrees/alpha/.claude/output/report.md' && echo "identical" || echo "differs"
```

Optional sanity check that the primary also ignores the path (a git read, allowed by `Bash(git -C:*)`):
```
git -C '/repo' check-ignore -v -- '.claude/output/report.md'
```

How I would report the result, before Gate 1 and as plain text (not inside the AskUserQuestion):
- **Primary copy absent:** the alpha copy is the only copy. Phase 4 warning says deleting the alpha worktree loses it. Flag it as "will be lost" under Gate 1.
- **Primary copy present and identical:** the alpha file is a duplicate. Say so in the Phase 4 warning, and note that removing alpha does not lose the content.
- **Primary copy present and differs:** the alpha file is the only copy of its own content. Show both hashes and the warning stays prominent.

I cannot tell which of these applies because I did not run the check.

## Step 4: Lock check and worktree list

Phase 4 requires checking for session locks before any removal.

Tool call (Bash, description "List worktrees with lock status"):
```
git -C '/repo' worktree list --verbose
```
If alpha shows `locked: <reason>`, the Gate 1 entry needs an explicit `git worktree unlock` step before `git worktree remove`.

## Step 5: Gate 1 (present analysis, then ask)

Gate 1 presents everything in one view, using `assets/analysis-report-template.md`. I would print the Phase 4 check result as plain text first, then ask in the next turn, because the AskUserQuestion dialog hides text printed in the same turn.

Printed text before the question (summary of the check plus the Phase 4 warning block):
```
WARNING: /repo/.claude/worktrees/alpha has ignored content:
  !! .claude/output/report.md
  Primary checkout copy: <present and identical | present and differs | absent>
  <consequence line matching the case above>
```

Then the Gate 1 question (AskUserQuestion, header "Cleanup scope"):
- Question: "Which cleanup should I prepare? Nothing is deleted until Gate 2 is confirmed."
- Option 1, "Delete all recommended": deletes the recommended groups, merged, squash-merged, stale remote-only branches, and stale rebase-backup tags.
- Option 2, "Delete specific groups/categories": you pick which categories to delete.
- Option 3, "Let me pick individual branches": you pick each branch.

I would stop at Gate 1. Gate 2 and Phase 5 are not in scope for this exercise and would not run until you answer Gate 1 and confirm the exact commands.

## Not done

- No `git`/`gh` command was executed; all commands above are written only.
- Phase 1 output, branch categories, and worktree list are unknown, so the Gate 1 contents are not filled in.
- Phase 7 is not offered at this point.
