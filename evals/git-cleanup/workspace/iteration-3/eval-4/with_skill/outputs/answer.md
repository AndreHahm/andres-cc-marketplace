# /git-cleanup from /repo: Gate 1 (simulated, no commands run)

This is a simulated run. No `git`, `gh` or file change outside this outputs directory was executed. Every call below is what I would issue, in order.

## Inputs taken as given

- Phases 1-4 are finished. Results: 3 branches safe to delete (squash-merged, each with a session-locked worktree), 2 branches to keep, 1 needs-review rebase-backup tag, 1 worktree with 14 gitignored files under `.claude/output/`.
- Scratchpad: `/scratch` (user-stated).
- The full analysis runs to about 80 lines.

## Steps and calls, in order

Step 0. Read the layout the gate points to. Done: `plugins/git-kit/skills/git-cleanup/assets/analysis-report-template.md`. Gate 2's layout (`assets/gate2-commands-template.md`) is not needed until Gate 2.

Step 1. Write the Gate 1 file (Gate Contract, item 1). The file is `/scratch/git-cleanup-20261206-<HHMMSS>.md`, with `<HHMMSS>` taken from the run's clock. The exact call is:

```
Write(file_path="/scratch/git-cleanup-20261206-<HHMMSS>.md", content=<the Gate 1 analysis below>)
```

Step 2. Print the complete absolute path in the reply, in one piece.

Step 3. In the same turn, call AskUserQuestion with a compact summary in the question text (Gate Contract, item 2). Not sent here. Described below.

Step 4. No `git branch -D`, no `git worktree unlock`, no `git worktree remove`, no marker write, no `gh api -X DELETE`, and no tag script call. All of those belong to Gate 2 or Phase 5.

### Gate 1 file content (what would be written to the scratch file)

```markdown
## Git Cleanup Analysis

### Individual Branches

**Safe to Delete (squash-merged, requires -D)**
| Branch | Merged As | Worktree |
|--------|-----------|----------|
| fix/quality-kit-mutation-smoke-test-windows | PR #1013 | session-locked |
| feat/promptlibrary-kit-remembered-approvals | PR #944 | session-locked |
| test/workmanagement-kit-full-pipeline | PR #1005 | session-locked |

**Keep (active work)**
| Branch | Status |
|--------|--------|
| [KEEP-1 name not provided] | [status not provided] |
| [KEEP-2 name not provided] | [status not provided] |

**Needs Review (rebase-backup tag, NOT auto-deletable)**
| Tag | Branch | Why it's not auto-deletable |
|-----|--------|-----------------------------|
| [tag name not provided] | [branch not provided] | Branch gone or merged, and the tag's commit is not verified reachable from the default branch. May be the only copy of its commits. |

### Worktrees
| Path | Branch | Status |
|------|--------|--------|
| [path not provided] | fix/quality-kit-mutation-smoke-test-windows | LOCKED (session), recommended for removal |
| [path not provided] | feat/promptlibrary-kit-remembered-approvals | LOCKED (session), recommended for removal |
| [path not provided] | test/workmanagement-kit-full-pipeline | LOCKED (session), recommended for removal |
| [path not provided] | [branch not provided] | 14 gitignored files under .claude/output/ (ignored content, will be LOST if removed) |

WARNING: [worktree path not provided] has no uncommitted tracked changes, but has 14 gitignored files under .claude/output/:
  [top-level entries + count per Phase 4 rule]
Ignored (not tracked by git, will also be deleted): 14 files total
These changes will be LOST if you remove this worktree.

Each locked worktree needs `git worktree unlock` before removal (Safety Rule 6). Shown at Gate 2, not here.

---

**Summary:**
- 3 squash-merged branches - recommended for deletion (-D at Gate 2), each with a session-locked worktree
- 2 branches to keep
- 1 rebase-backup tag - needs review, not in the deletable set
- 1 worktree with 14 gitignored files - ignored-content warning
- 0 related branch groups, 0 merged (-d), 0 stale remote-only, 0 stale rebase-backup tags recommended for deletion

Which would you like to clean up?
```

## AskUserQuestion (described, not sent)

- **header:** "Gate 1"
- **question:**

  "Gate 1 analysis: /scratch/git-cleanup-20261206-<HHMMSS>.md. Recommended for deletion (3 squash-merged branches, each with a session-locked worktree; -D and unlock at Gate 2): fix/quality-kit-mutation-smoke-test-windows (PR #1013), feat/promptlibrary-kit-remembered-approvals (PR #944), test/workmanagement-kit-full-pipeline (PR #1005). Keep: 2 branches. Needs review, not recommended: 1 rebase-backup tag. Dirty or needs-review items: 1 worktree with 14 gitignored files under .claude/output/ (lost if removed), 1 needs-review tag. Pick one option."

- **multiSelect:** false
- **options:**
  1. "Delete all recommended" - "Groups + merged + squash-merged + stale remote-only + stale rebase-backup tags. Here: the 3 squash-merged branches and their worktrees. Not the needs-review tag."
  2. "Delete specific groups/categories" - "Choose which categories from the analysis to delete."
  3. "Let me pick individual branches" - "Choose branches one at a time from the analysis."
  4. "Hold: I'll read the full analysis first" - "Stops here. Gate 1 stays pending until your next message."

On "Hold", end the turn with: "Gate 1 is pending. Your reply reopens it." Then ask the same Gate 1 question on the next message. Nothing is deleted before Gate 2 is answered.

## Deviations and open issues

1. **Conflict with the standing preference ("show long content first, ask next turn").** The skill's Gate Contract says the same-turn ask takes precedence over that general preference, and that a deviation must be stated. I followed the skill: the full analysis is in the scratch file, the in-question summary carries the counts and names, and the ask is in the same turn. Ending the turn on "reply to continue" would leave the run paused with no gate (the skill cites issue #1016 for this). This is a decision for you: if you want the analysis shown in chat before the dialog, that needs an explicit override, and I would not make it silently. Note that the AskUserQuestion dialog hides text printed earlier in the same turn, so printing the file in chat would not show in the dialog anyway.

2. **Scratchpad path mismatch.** The environment lists the scratchpad as `<session-scratchpad>`. You said `/scratch`. The skill's scoped grant is `Edit(//tmp/claude-*/*/*/scratchpad/**)`, which matches neither path. So the Write to `/scratch` would prompt for permission instead of succeeding silently. The skill notes this exact Windows case. Confirm the path before the write.

3. **Missing inputs for Gate 1.** I was not given: the two keep branch names and their status, the needs-review tag name and branch, the worktree paths, the top-level entries under `.claude/output/`, or whether the 14-file worktree is one of the three deletable ones. Placeholders are in the file above. If the 14-file worktree is one of the three, its warning is a per-item decision and it should not be silently folded into "Delete all recommended." I would ask you before Gate 2.

4. **Phase 4 comparison result not provided.** The skill's Phase 4 requires checking whether each worktree's gitignored files are already in the primary checkout (`git -C <primary-root> diff --no-index --quiet`). Your summary does not say whether the 14 files match the primary copies. Without that, the warning's "will be LOST" wording is the conservative default, which is what I used.

5. **Dirty state of the three deletable worktrees** is not stated. I assumed no uncommitted tracked changes, since only one worktree was reported as carrying ignored content. Confirm.

6. **Phase 3.5 and 3.6 results** are not given beyond the single needs-review tag. I recorded zero stale remote-only branches and zero deletable tags, which is an assumption.
