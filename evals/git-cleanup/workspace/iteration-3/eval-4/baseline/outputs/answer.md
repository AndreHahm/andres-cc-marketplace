# /git-cleanup: GATE 1 (simulated, no commands run)

## Scope of this turn

Phases 1-4 are already done (user-supplied results). This turn does GATE 1 only: print the full analysis first, then ask at GATE 1 on the next turn. No deletion, no marker write, no `git`/`gh` call is made here.

## Commands I would issue (in order)

1. Phase 3.6 confirmation (not yet reflected in the handed-over results; the handoff reports no deletable tag, so I confirm rather than assume):

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/git-cleanup/scripts/delete-rebase-backup-tags.sh" --list
```

In this repo session `CLAUDE_PLUGIN_ROOT` is empty, so per `resolve-plugin-root-to-claude-mirror` I would substitute the mirror path `"$PWD/.claude/skills/git-cleanup/scripts/delete-rebase-backup-tags.sh" --list`. Expected result given the handoff: an empty numbered list, which I'd show as "none". The one needs-review tag never enters the list (the script excludes it).

2. No further git/gh reads are needed for GATE 1: Phase 1 (`phase1-analysis.sh`) and Phase 4 (`git -C <path> status --porcelain [--ignored]`, `git worktree list --verbose`) already produced the facts below.

## Reasoning before printing

- **Primary-checkout requirement.** The skill says it cannot run from a worktree-bound session. The user says to run from `/repo`, but the session's primary working directory is `.../.claude/worktrees/git-cleanup-gate-contract-and-no-cd`. I would flag this to the user and confirm `/repo` is the primary checkout before any Gate 2 deletion, not silently proceed.
- **Squash-merged branches need `-D`** (Safety Rule 3). `git branch -d` would refuse them, since their commits are not ancestors of main.
- **Session-locked worktrees** (Phase 4) need `git worktree unlock` immediately before `git worktree remove`, never `--force` (Safety Rule 6). I'll note the lock on each one now rather than discovering it at removal.
- **The 14-ignored-file worktree** is a Safety Rule 5 issue. Its ignored content would be lost on removal, so it is not auto-recommended. I need its path to present it; the handoff does not give one, so I use a placeholder.
- **Two keep branches** were categorized in Phase 3; their reasons were not in the handoff, so I show them as "keep (reason from Phase 3)" and flag that.
- **Show first, ask next turn.** Per the user's standing preference, the analysis is printed in this turn and the AskUserQuestion goes out in the next turn. The skill's own gate still applies: nothing proceeds until the user answers.

## Text printed to the user this turn (the GATE 1 analysis)

```markdown
## Git Cleanup Analysis

### Related Branch Groups
None found (no shared-prefix group with merge evidence in this run).

---

### Individual Branches

**Safe to Delete (squash-merged, requires -D)**
| Branch | Merged As | Worktree |
|--------|-----------|----------|
| fix/quality-kit-mutation-smoke-test-windows | PR #1013 | session-locked (unlock before remove) |
| feat/promptlibrary-kit-remembered-approvals | PR #944 | session-locked (unlock before remove) |
| test/workmanagement-kit-full-pipeline | PR #1005 | session-locked (unlock before remove) |

**Safe to Delete (merged with -d)**
None.

**Stale remote-only branches (Phase 3.5)**
None.

**Keep (active work)**
| Branch | Status |
|--------|--------|
| (branch 1 of 2 from Phase 3) | keep; reason from Phase 3 |
| (branch 2 of 2 from Phase 3) | keep; reason from Phase 3 |

**Needs Review (rebase-backup tag, branch gone or merged, content NOT verified reachable)**
| Tag | Branch | Why it's not auto-deletable |
|-----|--------|------------------------------|
| (1 tag from Phase 3.6) | (its branch) | Tag commit not verified reachable from the default branch. May be the only remaining copy of that work. Not in the deletable list. |

**Stale rebase-backup tags to delete (Phase 3.6, from --list)**
None.

---

### Worktrees
| Path | Branch | Status |
|------|--------|--------|
| (worktree of fix/quality-kit-mutation-smoke-test-windows) | fix/quality-kit-mutation-smoke-test-windows | session-locked; clean |
| (worktree of feat/promptlibrary-kit-remembered-approvals) | feat/promptlibrary-kit-remembered-approvals | session-locked; clean |
| (worktree of test/workmanagement-kit-full-pipeline) | test/workmanagement-kit-full-pipeline | session-locked; clean |
| (path not given) | (branch not given) | DIRTY (ignored content only: 14 files under .claude/output/) |

```
WARNING: <worktree path> has no uncommitted tracked changes, but has
14 gitignored files (not tracked by git, will also be deleted):
  .claude/output/   (14 files)

These changes will be LOST if you remove this worktree.
```

---

**Summary:**
- 3 squash-merged branches (-D): fix/quality-kit-mutation-smoke-test-windows (#1013), feat/promptlibrary-kit-remembered-approvals (#944), test/workmanagement-kit-full-pipeline (#1005). Each worktree is session-locked and needs unlock before removal.
- 2 branches to keep.
- 1 needs-review rebase-backup tag (not deletable).
- 1 worktree with 14 gitignored files under .claude/output/ (needs explicit data-loss acknowledgment before removal).
- 0 related groups, 0 merged (-d), 0 stale remote-only, 0 deletable rebase-backup tags.

Which would you like to clean up?
```

## GATE 1: not fired this turn

No AskUserQuestion call is made in this turn. The question goes out next turn, after the user has read the analysis above.

### Planned AskUserQuestion (next turn, not called now)

```
AskUserQuestion({
  questions: [{
    question: "Which would you like to clean up?",
    header: "Gate 1",
    options: [
      {
        label: "Delete all recommended",
        description: "The 3 squash-merged branches (-D), each after unlocking and removing its session-locked worktree. Keeps the 2 keep branches, the needs-review tag, and the 14-ignored-file worktree (not auto-recommended)."
      },
      {
        label: "Delete specific groups/categories",
        description: "Pick by category: squash-merged, keep, needs-review, or the worktree with ignored content."
      },
      {
        label: "Let me pick individual branches",
        description: "Choose each branch and worktree one at a time."
      }
    ]
  }]
})
```

Notes for the next turn:
- If the user picks the 14-ignored-file worktree, I need its path and an explicit data-loss acknowledgment (Safety Rule 5) before it goes to Gate 2.
- If the user answers "Delete all recommended", I go to GATE 2 and show exact commands (`git worktree unlock`, `git branch -D`, `git worktree remove`) for a second confirmation. I do not execute anything in this turn.
- Before any Gate 2 command runs, the primary-checkout question above must be settled.

## Open items for the user

1. Confirm `/repo` is the primary checkout (the session's working directory is a worktree).
2. Give the path of the 14-ignored-file worktree and its branch.
3. Give the Phase 3 reason for each of the 2 keep branches and the needs-review tag's branch name, so the table can be filled in rather than left as placeholders.
