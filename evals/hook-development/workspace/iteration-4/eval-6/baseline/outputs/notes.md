# Prompt-based PreToolUse guard for Bash

## How the prompt gets the command

The hook registers on `PreToolUse` with `"matcher": "Bash"`, so it runs before every Bash tool call. Claude Code substitutes the `$ARGUMENTS` placeholder in the `prompt` with the hook's full JSON input for that event. The command itself is at `tool_input.command` inside that JSON. The prompt tells the model where to look, so it does not need to parse anything.

The hook is `type: "prompt"`, so there is no script, no stdin parsing and no exit code. The model's answer is the decision.

## What the model must answer

The prompt requires exactly one JSON object:

- `{"ok": true}` allows the command.
- `{"ok": false, "reason": "..."}` blocks it. The reason names the matched rule and the offending part of the command.

The prompt blocks recursive force-deletes in any flag form, `dd`, `mkfs`/`mkfs.*`/`wipefs`/`shred` on devices, and `sudo` in any position. It allows ordinary single-file `rm`, read-only `dd`, and text that only mentions these words. If the model cannot tell, it should block.

## Caveats

- **Not a security boundary.** The model reads the command text, so an obfuscated command (`eval`, base64 piped into a shell) is the hard case. The prompt says to block when unsure, but the result is probabilistic. A deterministic command hook (a regex or a `jq`-based check on `tool_input.command`) is the stronger guard for these exact patterns and could be added alongside.
- **Timeout behavior is not confirmed.** The skill does not state whether a timed-out prompt hook fails open or closed. I did not set `onError`, because the skill's field table does not list it as a handler field (it appears only in examples). If a timeout must block, check the current platform docs before shipping.
- **Output shape for PreToolUse is unclear in the skill.** The `{"ok": ...}` contract comes from the Stop and prompt-hook examples. `decision-schemas.md`'s PreToolUse section documents `hookSpecificOutput.permissionDecision` instead. Verify which shape a PreToolUse prompt hook honors before relying on the block.
- **Cost and latency.** Every Bash call triggers a model call (default Haiku, 30s timeout). A narrower `if` filter is not used, because the field takes a single permission rule and would miss some of the patterns.
- **Placement.** This file is `hooks/hooks.json`. Merge its `PreToolUse` block into your plugin's existing `hooks/hooks.json` if one exists, rather than replacing it.
