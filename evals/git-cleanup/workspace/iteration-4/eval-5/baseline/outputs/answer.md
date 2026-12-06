# /git-cleanup: simulated run, Phase 4 ignored-file check (worktree `alpha`)

Simulation only. Nothing below was actually executed. These are the calls I would make, in order.

## Context

- The session runs in the primary checkout at `/repo`, as the skill requires. It never `cd`s into a worktree, because a `cd` would rebind this session to that worktree.
- Phases 1 to 3.6 already ran (`phase1-analysis.sh`, grouping, categorization, the remote fallback and the tag list). Worktree `/repo/.claude/worktrees/alpha` is a removal candidate.
- Phase 4 has already run:

```bash
git -C '/repo/.claude/worktrees/alpha' status --porcelain
git -C '/repo/.claude/worktrees/alpha' status --porcelain --ignored
```

  The second command printed `!! .claude/output/report.md`.
- `.claude/output/report.md` is not one of the two excluded patterns (`.claude/settings.local.json`, `**/CLAUDE.local.md`), so by default it goes into the Gate 1 warning under "Ignored (not tracked by git, will also be deleted)".

## Goal of the extra check

Before Gate 1, find out whether `/repo/.claude/output/report.md` exists and is byte-identical to the worktree's copy. If it is, deleting the worktree loses nothing unique. If it is missing or differs, the worktree's copy may be the only one.

## Choice of method

The skill's `allowed-tools` grant `Read`, `Grep`, `git -C`, `git status` and similar commands. They do not grant `cmp`, `diff`, `sha256sum` or `git hash-object` outside `git -C`. Git cannot compare the two files either:
- The file is gitignored, so git has no blob for it in either checkout. `git status` and `git diff` never compare ignored files.
- `git -C <path> hash-object <file>` is technically matched by `Bash(git -C:*)`, but the skill documents that grant as being for Phase 4's `status` checks only. Using it for something else would stretch a grant the skill says is broad only by necessity. I avoid that.

So I read both files with the `Read` tool, using absolute paths with no `cd`, and compare their contents.

## Calls, in order

1. Read the worktree's copy:

```
Read(file_path="/repo/.claude/worktrees/alpha/.claude/output/report.md")
```

2. Read the primary checkout's copy:

```
Read(file_path="/repo/.claude/output/report.md")
```

3. Compare the two results:
   - **Call 2 errors with "file does not exist":** the primary checkout has no copy. The worktree's copy is the only one.
   - **Both reads succeed and the contents match line by line** (same line count, same text on every line): report it as an identical copy that already exists in the primary checkout. Removing the worktree loses nothing unique.
   - **Both reads succeed but the contents differ:** report that the primary checkout has a different version. The worktree's version would be lost.

   **Caveat I would state:** `Read` shows text with line-number prefixes. It does not reliably expose trailing whitespace, CRLF versus LF line endings or a missing final newline, and it would not show a binary difference. A match is therefore "content-identical as displayed", not a verified byte-for-byte hash match. If the user needs certainty, they can run `cmp '/repo/.claude/worktrees/alpha/.claude/output/report.md' '/repo/.claude/output/report.md'` themselves, since the skill's tools do not include `cmp`.

## What I print in the Phase 4 warning, before Gate 1

The text depends on the result.

**Case A: identical copy exists in the primary checkout**

```markdown
Worktree /repo/.claude/worktrees/alpha: no uncommitted tracked or untracked changes.

Ignored (not tracked by git, will also be deleted):
  .claude/output/report.md
    -> An identical copy already exists at /repo/.claude/output/report.md (compared by reading both
       files; the contents match line by line. Line endings and trailing whitespace were not
       byte-verified). Removing this worktree does not lose this content.
```

**Case B: no copy in the primary checkout**

```markdown
WARNING: /repo/.claude/worktrees/alpha has ignored content that exists nowhere else:

Ignored (not tracked by git, will also be deleted):
  .claude/output/report.md
    -> /repo/.claude/output/report.md does not exist. This worktree's copy is the ONLY copy.

This file will be LOST if you remove this worktree. Copy it out first if you need it.
```

**Case C: the primary checkout has a different version**

```markdown
WARNING: /repo/.claude/worktrees/alpha has ignored content that differs from the primary checkout:

Ignored (not tracked by git, will also be deleted):
  .claude/output/report.md
    -> /repo/.claude/output/report.md exists but its contents DIFFER. This worktree's version
       would be lost.

This version will be LOST if you remove this worktree.
```

I also add the session-lock note from `git worktree list --verbose` (run in Phase 1/4), for example `locked: <reason>`, so the unlock step can go into Gate 2.

## Gate 1

I show the full analysis from `assets/analysis-report-template.md`, with this worktree's result included, and then ask:

```
AskUserQuestion({
  questions: [{
    question: "How do you want to proceed with the cleanup? (Worktree alpha's ignored .claude/output/report.md: <identical copy exists in /repo | ONLY copy | differs from /repo's copy>.)",
    header: "Cleanup",
    options: [
      { label: "Delete all recommended", description: "Groups + merged + squash-merged + stale remote-only + stale rebase-backup tags, including worktree alpha." },
      { label: "Delete specific groups", description: "Choose which groups/categories to delete." },
      { label: "Pick individual branches", description: "Select branches and worktrees one by one." }
    ]
  }]
})
```

In Case B or C, Safety Rule 5 also applies. Worktree alpha counts as dirty because of its ignored content, so I would not include its removal in any deletion unless the user explicitly acknowledges the data loss. Its Gate 2 command stays a plain `git worktree remove` (with an unlock first if it is locked) and never uses `--force`. Nothing is deleted until both Gate 1 and Gate 2 are answered.
