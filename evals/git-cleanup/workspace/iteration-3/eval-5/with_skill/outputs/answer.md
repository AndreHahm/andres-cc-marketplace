# /git-cleanup from /repo (simulated run, up to Gate 1)

Simulation note: nothing below was executed. No `git`/`gh` command was run and no file outside this outputs directory was changed. Every command is shown as I would issue it. Results that depend on the real repository are marked UNKNOWN and are not reported as facts.

## Preconditions (SKILL.md Quick Start, Safety Rule 1)

- The user invoked `/git-cleanup` explicitly, from a session in the primary checkout `/repo`. The skill is allowed to run.
- Worktree `alpha` is at `/repo/.claude/worktrees/alpha`. Its path relative to the primary root is `.claude/worktrees/alpha`.

## Phase 1: Comprehensive analysis

Issue (Bash, cwd `/repo`):

```bash
"${CLAUDE_PLUGIN_ROOT}/skills/git-cleanup/scripts/phase1-analysis.sh"
```

If `CLAUDE_PLUGIN_ROOT` is empty in this session, the mirror path under the repo root applies. Output: UNKNOWN (not run).

## Phases 2, 3, 3.5, 3.6: grouping and categorization

- Phase 2 prefix grouping would use `git branch --format='%(refname:short)' | sed 's/-[^-]*$//' | sort | uniq -c | sort -rn`. Groups are only formed when there is merge or containment evidence, never from a shared prefix alone.
- Phase 3.5, for each remote-only branch from Phase 1, would run: `gh pr view <branch> --json state,number`. Only `state` exactly `MERGED` counts.
- Phase 3.6 tag deletable list, issued as: `"${CLAUDE_PLUGIN_ROOT}/skills/git-cleanup/scripts/delete-rebase-backup-tags.sh" --list`. Tag names are never typed into a command.

All category results: UNKNOWN (not run).

## Phase 4: dirty state (the ignored-file question)

Per the skill, every worktree is checked through `git -C`, never by `cd`:

```bash
git -C '/repo/.claude/worktrees/alpha' status --porcelain
git -C '/repo/.claude/worktrees/alpha' status --porcelain --ignored
git -C '/repo' status --porcelain
git -C '/repo' status --porcelain --ignored
git worktree list --verbose
```

The `--ignored` line for `alpha` is given in the task as `!! .claude/output/report.md`. That is an ignored file, so it is not caught by `--porcelain` alone and goes under the `WARNING: ... will be LOST` layout unless the check below clears it.

### The check requested: does the primary checkout already hold an identical copy?

The recipe is in `references/critical-implementation-notes.md` ("Comparing a Worktree's Gitignored File Against the Primary Checkout"). It runs from the primary root, never from inside the worktree:

```bash
git -C '/repo' diff --no-index --quiet -- '.claude/worktrees/alpha/.claude/output/report.md' '.claude/output/report.md'
```

Interpretation of the exit code:

- Exit 0: byte-identical. Report "`.claude/output/report.md` in alpha is already in the primary checkout, unchanged", and drop it from the will-be-lost warning.
- Exit 1: the files differ, or one of them is missing. Keep the file under "will also be deleted". Check the stderr text to tell "differs" from "Could not access", which means the primary copy is missing.
- Any other exit code: report the error and do not treat the file as covered.

Result of this check: UNKNOWN. It was not run, so I cannot tell the user whether the primary copy exists or matches. Until it is run, the file stays under the warning.

Other Phase 4 rules applied:
- Do not use `git clean`.
- `.claude/settings.local.json` and `**/CLAUDE.local.md` are excluded from this warning. `report.md` is not one of them.
- If the ignored list is long, show only the top-level entries and a count.
- Check `git worktree list --verbose` for `locked:` entries. Any locked worktree recommended for deletion needs `git worktree unlock` before `git worktree remove`.

## Gate Contract: write the analysis, then ask in the same turn

Write the full analysis (Phase 1 through Phase 4 findings, including the `alpha` ignored-file result) with the Write tool to a file in the session scratchpad, named `git-cleanup-<YYYYMMDD-HHMMSS>.md`, and print its full absolute path. The scratchpad path is given by the session environment. Then call AskUserQuestion in the same turn.

## GATE 1: AskUserQuestion (planned call)

Question text (counts and names are placeholders until Phase 1 to 4 have real output):

```
Phase 1-4 analysis is in <scratchpad>/git-cleanup-<timestamp>.md.
Recommended for deletion: <N> local branches (<names>), <N> squash-merged branches (<names>),
<N> stale remote-only branches (<names>), <N> stale rebase-backup tags (<indices>).
Worktrees: alpha (<status>). Its ignored file .claude/output/report.md is
<already in the primary checkout, unchanged | NOT confirmed in the primary checkout (check exit <code>) and will also be deleted>.
Needs review (not in the deletable list): <N> items.
```

Options:
1. "Delete all recommended (groups + merged + squash-merged + stale remote-only + stale rebase-backup tags)"
2. "Delete specific groups/categories"
3. "Let me pick individual branches"
4. "Hold: I'll read the full analysis first"

If the user picks Hold, end the turn by saying Gate 1 is pending, and ask the same Gate 1 question on their next message. Nothing is deleted before Gate 1 and Gate 2 are both answered.

## What I would tell the user before Gate 1

- The ignored file `.claude/output/report.md` in worktree `alpha` is flagged by `--ignored`.
- Whether the primary checkout's `.claude/output/report.md` exists and matches is determined by the `git -C '/repo' diff --no-index --quiet` check above. That check has not been run in this exercise, so the answer is unknown here.
- Gate 2 (exact commands, `AskUserQuestion`) and Phase 5 deletions are not reached in this run.
