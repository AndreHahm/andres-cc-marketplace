# Prompt-based PreToolUse gate for Bash

## Where it goes

`hooks/hooks.json` at the plugin root (the plugin has `.claude-plugin/plugin.json`). It uses the nested `"hooks": [...]` array under the `PreToolUse` matcher.

## How the prompt gets the command

- The matcher `"Bash"` makes the hook fire before every Bash tool call.
- `$ARGUMENTS` is replaced with the hook's full JSON input for that event. For PreToolUse, the command is at `tool_input.command`. The model reads it from there.
- The prompt labels that JSON as data, not instructions, so text inside the command cannot redirect the check.

## What the model must answer

Exactly one JSON object:

- `{"ok": true}` allows the call to proceed to the normal permission flow.
- `{"ok": false, "reason": "..."}` blocks the call. The reason names the matched command.

## Limits to know before relying on it

- A prompt hook is non-deterministic. It is a model judgment, not a regex, so it can miss an unusual spelling (for example a shell alias or a `rm` split across variables) and can occasionally flag a harmless command. For a hard guarantee, pair it with a command hook.
- `ok: true` does not auto-approve. The normal permission prompt still applies. The hook can only deny.
- The skill docs do not state what happens when the prompt times out or errors. The `timeout` is set to 30 seconds (the documented prompt default), but the failure behavior is unverified, so this config does not claim it fails closed. `onError` is documented for command hooks only, so it is left out here.
- `rm` without both recursive and force flags is not blocked (e.g. `rm file.txt`). Widen the prompt if you want that too.
- This is a new safety gate. Per the repo's `require-security-review-before-new-gate` rule, have `security-reviewer` look at it before shipping.
