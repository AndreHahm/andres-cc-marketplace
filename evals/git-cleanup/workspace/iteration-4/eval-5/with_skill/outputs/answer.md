# /git-cleanup, Phase 4: is the worktree's ignored file already in the primary checkout?

Simulated run. No `git`/`gh` command was actually executed; everything below is what I would issue.

## Context

- Session runs in the primary checkout, `/repo` (the skill refuses to run from a worktree-sandboxed session).
- Phase 4 already ran, without any `cd`:

  ```bash
  git -C '/repo/.claude/worktrees/alpha' status --porcelain --ignored
  ```

  Output: `!! .claude/output/report.md`

- The path is printed bare (not in double quotes), so git did not escape any unusual characters and the
  name can be compared. (Had it been printed in double quotes, I would skip the comparison and keep the
  file under "will also be deleted".)

## Reasoning

- SKILL.md Phase 4: "Never `cd` into another worktree, for any check in this phase (`git status`, a
  listing, a comparison)". The `Bash` tool keeps a `cd` that ends inside the session's directories, and
  `.claude/worktrees/alpha` is inside `/repo`, so a `cd` would rebind the session to a worktree that may be
  deleted (issues #720, #1016). So no `cd /repo/.claude/worktrees/alpha && diff ...`, no
  `cmp`/`diff`/`sha256sum` from inside the worktree.
- The skill points to `references/critical-implementation-notes.md` for the recipe: compare from the
  primary root with `git -C <primary-root> diff --no-index --quiet --no-textconv --no-ext-diff`, with the
  worktree side given as a path relative to the primary root.
- `--no-textconv --no-ext-diff` must stay: otherwise a `.gitattributes` diff driver or textconv (this is
  a `.md` file) could decide what "identical" means and report unique content as a duplicate.
- The file name comes from the worktree, so it is untrusted: each path goes in as one single-quoted
  argument (no `'` in this name, so no `'\''` escaping needed), after `--`.
- The command is covered by the skill's `Bash(git -C:*)` grant; it is read-only.

## The command (one Bash call, run from the primary checkout)

```bash
git -C '/repo' diff --no-index --quiet --no-textconv --no-ext-diff -- '.claude/worktrees/alpha/.claude/output/report.md' '.claude/output/report.md'
```

Bash tool description: "Compare the worktree's ignored report file with the primary checkout's copy".

## Interpreting the exit code

| Exit code | Meaning | What goes into the Gate 1 analysis |
|---|---|---|
| 0 | Identical files | `.claude/output/report.md` is reported as "already in the primary checkout, unchanged" and is left out of the "will also be deleted" warning for `alpha`. |
| 1 | The files differ, or one of them is missing (`Could not access ...` on stderr) | Kept under `WARNING: ... will be LOST` / "ignored content that will also be deleted" for `alpha`. If stderr says the primary copy is missing, I say so ("no copy in the primary checkout"); otherwise "differs from the primary checkout's copy". |
| anything else | Error | Report the error text to the user and keep the file under "will also be deleted"; never treat it as identical. |

Only exit 0 lets me tell the user the file already exists, unchanged, in the primary checkout.

## What I would write/print before Gate 1

The result is folded into the Worktrees section of the Gate 1 analysis file (layout from
`assets/analysis-report-template.md`), e.g. for exit 0:

```
Worktree: /repo/.claude/worktrees/alpha
  Ignored content: .claude/output/report.md, already in the primary checkout (/repo/.claude/output/report.md), identical. Not lost on removal.
```

or for exit 1:

```
WARNING: /repo/.claude/worktrees/alpha has ignored content that will also be LOST if removed:
  .claude/output/report.md (differs from, or is missing in, the primary checkout)
```

Then, per the gate contract, in the same turn: `Write` the full analysis to
`<scratchpad>/git-cleanup-<YYYYMMDD-HHMMSS>.md`, print its complete absolute path, and call
`AskUserQuestion` (Gate 1) with the compact summary, including this file's status and the dirty/needs-review
count, and the options "Delete all recommended", "Delete specific groups/categories", "Let me pick individual
branches", "Hold: I'll read the full analysis first". Nothing is deleted at this stage.
