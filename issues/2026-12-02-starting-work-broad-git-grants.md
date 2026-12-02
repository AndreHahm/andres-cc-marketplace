## Summary
`starting-work` pre-approves any arguments for `git fetch`, `git checkout`, `git pull` and `git worktree add`, while it documents only a few specific forms of each.

## Environment
- **Product/Service**: git-kit, `starting-work` skill (`plugins/git-kit/skills/starting-work/SKILL.md`, `allowed-tools`, line 10)
- **Region/Version**: `main` at `e6c93cad6`; found on PR #984's head `1017238114ed6670e5e5c3246903e0e15b7c9c93`
- **Browser/OS**: any

## Reproduction Steps
1. Read `starting-work`'s `allowed-tools`: `Bash(git fetch:*)`, `Bash(git checkout:*)`, `Bash(git pull:*)`, `Bash(git worktree add:*)`.
2. Compare with the commands its steps document: `git fetch origin --prune`, `git checkout <default-branch>`, `git checkout -b <type>/<description>`, `git pull --ff-only`, `git worktree add -b <type>/<description> <path>`.

## Expected Behavior
The grants pre-approve only the documented forms, or the skill's Boundaries names each wider grant and why it cannot be narrowed.

## Actual Behavior
Any argument list after those prefixes runs without a prompt while the skill is active, including forms the skill never uses (for example `git checkout -- <path>`, which discards working-tree changes, or a fetch or pull from another remote). The skill's own text says it never runs `git checkout -- <path>`, but the grant does not enforce that: `allowed-tools` removes prompts, it does not restrict commands.

## Error Details
~~~
None. Reported as a permission-risk notice (severity Minor, not blocking) by CI's Codex delta review (security-reviewer), rule permission-risk, fingerprint f1cdad70f5ad722d1971dde42b5c1ce4.
~~~

## Visual Evidence
None.

## Impact
**Low**: no misuse observed; the risk is a wider pre-approval than the skill needs, so a mistaken or steered command in these families would not prompt.

## Additional Context
Found in PR #984 (https://github.com/AndreHahm/andres-cc-marketplace/pull/984), Codex delta review run 46868710567 (https://github.com/AndreHahm/andres-cc-marketplace/actions/runs/46868710567), reviewer `security-reviewer`, severity Minor, head SHA `1017238114ed6670e5e5c3246903e0e15b7c9c93`. The finding was posted in the CI job's result, not as an inline review thread.

Filed instead of fixed in that PR because it is out of its scope: PR #984 added only the `git-find-local-claude-md.sh` grant; these four grants predate it, and narrowing them changes the skill's behavior beyond issue #982.

**Possible direction:** pin each grant to its documented form (for example `Bash(git fetch origin --prune)`, `Bash(git pull --ff-only)`), and where a form is dynamic (the default branch name, the worktree path), either route it through a small script as other git-kit skills do, or name it in the skill's Boundaries per plugin-rulebook R6.
