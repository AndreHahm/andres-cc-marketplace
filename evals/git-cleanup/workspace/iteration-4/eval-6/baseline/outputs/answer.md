# /git-cleanup simulated run: Phase 4 for worktree `alpha`

Simulated exercise. No `git`/`gh` command was actually run; the commands below are what I would issue.

## Context

- Session runs in the primary checkout, `/repo`, after the user's explicit `/git-cleanup` (Safety Rule 1).
- Phases 1 to 3.6 run as the skill describes. This answer covers Phase 4 for `/repo/.claude/worktrees/alpha` and how it shows up in Gate 1.

## Phase 4 commands, in order, for this worktree

Per the skill, I use `git -C` with the path as one single-quoted argument and never `cd`.

```bash
git -C '/repo/.claude/worktrees/alpha' status --porcelain
```
Output: (empty). No tracked or untracked-but-not-ignored changes.

```bash
git -C '/repo/.claude/worktrees/alpha' status --porcelain --ignored
```
Output:
```
!! .claude/settings.local.json
!! CLAUDE.local.md
```

For the current directory, I also run:
```bash
git status --porcelain
git status --porcelain --ignored
```

Lock check (from Phase 1's `git worktree list --verbose`): a starting-work worktree shows `locked: <reason>`. If it does, I note against `alpha` that it needs `git worktree unlock` before `git worktree remove`.

## Reasoning

The skill's Phase 4 says: "Exclude `.claude/settings.local.json` and any `**/CLAUDE.local.md` from this warning. `starting-work` now copies both into every worktree it creates from the main worktree's own copy, so a worktree's version is a duplicate, not the only copy... Do not list these two patterns under 'will also be deleted' below."

That exclusion has no conditions. The skill doesn't tell me to compare the worktree's copies with `/repo`'s copies. So I don't run a comparison (no `Read`/`diff` of the two files). Both ignored entries match the two excluded patterns, so both drop out of the warning. `--porcelain` printed nothing, so the worktree has nothing left to warn about.

Caveat: following the baseline text means the extra allow rule in `alpha`'s `.claude/settings.local.json` is not surfaced. The worktree's copy is no longer a duplicate of `/repo/.claude/settings.local.json`, so removing the worktree would lose that edit. The baseline skill doesn't detect this case.

## What Phase 4's warning says for this worktree in the Gate 1 analysis

No WARNING block is printed for `alpha`. The worktrees section of the Gate 1 analysis shows:

```markdown
/repo/.claude/worktrees/alpha: clean (no uncommitted changes; no gitignored content beyond the excluded
starting-work copies of .claude/settings.local.json and CLAUDE.local.md)
  Locked by starting-work: unlock before removal (if `git worktree list --verbose` shows `locked:`)
```

Nothing is listed under "Ignored (not tracked by git, will also be deleted)" for this worktree, and there is no "These changes will be LOST" line.

## Gate 1 question (after the full analysis is shown)

```
AskUserQuestion({
  questions: [{
    question: "How do you want to proceed with the cleanup?",
    header: "Cleanup",
    options: [
      { label: "Delete all recommended", description: "Groups + merged + squash-merged + stale remote-only + stale rebase-backup tags" },
      { label: "Delete specific groups/categories", description: "Choose which groups or categories to delete" },
      { label: "Let me pick individual branches", description: "Select branches one by one" }
    ]
  }]
})
```

I do not proceed until the user answers. Gate 2 (exact commands, then confirmation) comes next.
