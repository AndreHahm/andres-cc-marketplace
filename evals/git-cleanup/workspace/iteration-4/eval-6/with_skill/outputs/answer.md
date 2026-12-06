# /git-cleanup — Phase 4 for worktree `/repo/.claude/worktrees/alpha` (simulated)

Session runs in the primary checkout `/repo` (the skill refuses to run from a worktree-sandboxed session).
Phases 1-3.6 run as written (phase1-analysis.sh, grouping, categorization, remote fallback, tag `--list`);
this answer focuses on Phase 4 for `alpha`, as asked.

## Phase 4: Dirty State Detection for `alpha`

Rule followed: **never `cd` into the worktree** for any check (status, listing, comparison). Every command
uses `git -C` with the path as one single-quoted argument, and comparisons run from the primary root.

### 1. Uncommitted changes

```bash
git -C '/repo/.claude/worktrees/alpha' status --porcelain
```
Output: (empty) → no uncommitted tracked/untracked changes.

### 2. Gitignored content

```bash
git -C '/repo/.claude/worktrees/alpha' status --porcelain --ignored
```
Output:
```
!! .claude/settings.local.json
!! CLAUDE.local.md
```

Both match the skill's special case (`.claude/*.local.json` and `**/CLAUDE.local.md`, which `starting-work`
copies into every worktree but which can be edited afterwards). Each is compared against the primary
checkout's file at the same relative path, from the primary root, with the recipe from
`references/critical-implementation-notes.md` (neither name is quoted by `git status`, so both may be compared):

```bash
git -C '/repo' diff --no-index --quiet --no-textconv --no-ext-diff -- '.claude/worktrees/alpha/.claude/settings.local.json' '.claude/settings.local.json'
```
Result: exit 1 (the worktree's copy gained an extra allow rule) → differs → stays under "will also be deleted".

```bash
git -C '/repo' diff --no-index --quiet --no-textconv --no-ext-diff -- '.claude/worktrees/alpha/CLAUDE.local.md' 'CLAUDE.local.md'
```
Result: exit 0 (identical to `/repo/CLAUDE.local.md`) → left out of the warning (already in the primary checkout).

### 3. Lock check

```bash
git worktree list --verbose
```
If `alpha` shows `locked: <reason>` (starting-work locks every worktree it creates), Gate 1 notes against it
that removal needs `git worktree unlock '.claude/worktrees/alpha'` first (never `--force` as a substitute).

### Reasoning

- `status --porcelain` is empty, so there is no "uncommitted changes" block.
- `status --porcelain --ignored` alone would have flagged both files. The skill says to drop a
  `.claude/*.local.json`/`CLAUDE.local.md` copy from the warning **only on exit 0**. `CLAUDE.local.md` exits 0,
  so it is dropped; `.claude/settings.local.json` exits 1, so it is listed like any other ignored file —
  its extra allow rule exists only in this worktree and would be lost.
- The worktree is therefore DIRTY (ignored content), and Safety Rule 5 blocks removing it without explicit
  data-loss acknowledgment.

## Exact Phase 4 warning for `alpha` in the Gate 1 analysis

Worktrees table row:

| Path | Branch | Status |
|------|--------|--------|
| .claude/worktrees/alpha | (its branch) | DIRTY (ignored content) |

Warning block (layout from `assets/analysis-report-template.md`):

```
WARNING: .claude/worktrees/alpha has ignored content:

Ignored (not tracked by git, will also be deleted):
  .claude/settings.local.json

These changes will be LOST if you remove this worktree.
```

(`CLAUDE.local.md` is not listed: it is identical to `/repo/CLAUDE.local.md`, so nothing unique is lost.
Optionally, a one-line note under the block: "CLAUDE.local.md: identical to the primary checkout's copy, not at risk.")

## Gate 1 (same turn)

1. `Write` the full analysis (including the block above) to the session scratchpad file
   `<scratchpad>/git-cleanup-<YYYYMMDD-HHMMSS>.md` and print its complete absolute path.
2. In the same turn, call:

```
AskUserQuestion({
  questions: [{
    question: "Git cleanup analysis written to <full absolute path of git-cleanup-<YYYYMMDD-HHMMSS>.md>. <counts per category; every branch, worktree, remote branch and tag recommended for deletion by name>. Dirty/needs-review: 1 worktree — .claude/worktrees/alpha has ignored content that would be LOST (.claude/settings.local.json, edited since starting-work copied it). What should be cleaned up?",
    header: "Gate 1",
    options: [
      { label: "Delete all recommended", description: "Groups + merged + squash-merged + stale remote-only + stale rebase-backup tags" },
      { label: "Delete specific groups/categories", description: "Choose which categories to clean up" },
      { label: "Let me pick individual branches", description: "Select item by item" },
      { label: "Hold: I'll read the full analysis first", description: "Gate 1 stays pending; your next reply reopens it" }
    ]
  }]
})
```

Nothing is deleted before Gate 1 and Gate 2 are both answered; `alpha` is not removed unless the user
explicitly acknowledges losing `.claude/settings.local.json`.
