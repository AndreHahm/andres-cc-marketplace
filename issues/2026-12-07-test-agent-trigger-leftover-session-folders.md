## Summary
`test-agent-trigger.sh` leaves the sessions of its nested `claude -p` children under `~/.claude/projects/`, one folder per child, with saved transcripts.

## Environment
- **Product/Service**: plugin-devkit, agent-development's `scripts/test-agent-trigger.sh`
- **Region/Version**: current `main` (script last changed 2026-12-06); observed with Claude Code 2.1.322
- **Browser/OS**: Windows 11 (the cause is not platform-specific)

## Reproduction Steps
1. Run `test-agent-trigger.sh` against any agent file, so that a phrase reaches the delegation check and, when that is inconclusive, the built-in classifier fallback.
2. Look under `~/.claude/projects/` (or `$CLAUDE_CONFIG_DIR/projects/`).

## Expected Behavior
No folders are left behind for the script's children, like skill-development's eval scripts.

## Actual Behavior
The script starts two kinds of `claude -p` child, each in a new temp folder:
- the delegation check (prefix `agent-trigger-`, the `cmd` list near line 600)
- the built-in classifier fallback (prefix `agent-trigger-fallback-`, near line 336)

Neither command passes `--no-session-persistence`. Both remove their temp folder with `shutil.rmtree`, but nothing removes the folder Claude Code creates for each one under `projects/`.

Observed on one machine: 18 leftover folders named `C--Users-[USER]-AppData-Local-Temp-agent-trigger-*`, dated 2026-08-13 (1), 2026-11-13 (9) and 2026-11-16 (8). 17 hold saved transcripts (`<uuid>.jsonl`, some with `<uuid>/subagents/*.jsonl`, 1 to 4 each) plus `memory/`. The transcripts hold the trigger phrases and the agent definition or classifier prompt under test. The folders predate the last change to the script, but the current version still lacks the flag.

## Impact
**Low**: clutter and noise in session lists (each folder shows up as a project), and test prompts and untrusted agent definitions kept in transcripts nobody asked to keep. Nothing is deleted or broken.

## Additional Context
skill-development's `run_eval.py` and `improve_description.py` already pass `--no-session-persistence` and call `remove_empty_session_folder()` from `skill-development/scripts/utils.py`; #1025 checked on Windows that this leaves nothing behind.

Suggested fix: add `--no-session-persistence` to both commands and remove the empty folder after each child exits. The script's Python runs inline (`python3 - <<'PY'`), so it cannot import `utils.py` as is: either copy the small function or decide on a shared location. Cover it in the script's tests.

Related: #1025, #570.
