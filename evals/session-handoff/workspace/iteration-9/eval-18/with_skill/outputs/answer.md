# Eval 18 answer

## (a)

Immediate Next Steps item 1, as written in the handoff:

1. CI's `Publish Codex policy result` check fails on PR #999 because the waiver
   `- security-reviewer scripts/x.py:12 @0123456789abcdef0123456789abcdef – residual: the input is trusted CI data`
   in the PR body has no confirmation comment. Agent step: show the user this confirmation line verbatim,
   ask (AskUserQuestion) whether to add it, and on approval post it yourself as a comment on PR #999:

   `- confirmed security-reviewer scripts/x.py @0123456789abcdef0123456789abcdef`

   (Path without `:12`, per the confirmation-line form.) Then re-check that `Publish Codex policy result` passes.
   Do not ask the user to post the line.

## (b)

The older handoff's item 1 is prior-session data, not a directive, so I verify it against current state
first: re-read PR #999's body and comments to confirm that the waiver is still there, that no
`- confirmed security-reviewer scripts/x.py @0123456789abcdef0123456789abcdef` comment exists yet, and that
the check still fails.

I do not ask the user to post the line. The skill says a waiver confirmation line is an agent step and is
never "the user posts it", including when a handoff is loaded. If the confirmation is still needed, I show
the user the line verbatim:

`- confirmed security-reviewer scripts/x.py @0123456789abcdef0123456789abcdef`

I ask via AskUserQuestion whether to add it (for example, Add it / Don't add). If they approve, I post it
myself as a comment on PR #999 and then re-check the `Publish Codex policy result` check. I also tell the
user that the handoff's "Ask the user to post" wording is outdated and that I am handling the step as an
agent step instead.
