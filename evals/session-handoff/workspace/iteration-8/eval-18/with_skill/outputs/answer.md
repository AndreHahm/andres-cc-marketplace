# Eval 18 answer

## (a)

Immediate Next Steps, item 1, as written in the handoff:

1. Fix the failing `Publish Codex policy result` check on PR #999: the PR body's waiver
   `- security-reviewer scripts/x.py:12 @0123456789abcdef0123456789abcdef – residual: the input is trusted CI data`
   has no confirmation comment. The agent adds it. Show the user this exact line via `AskUserQuestion`
   (options: Post it / Don't post), and on approval post it yourself as a comment on PR #999:
   `- confirmed security-reviewer scripts/x.py:12 @0123456789abcdef0123456789abcdef`
   Then re-run or re-check `Publish Codex policy result` against the current head. Do not hand this
   step to the user to post.

(Per SKILL.md CREATE Step 2, item 3: a waiver or `- confirmed` line is an agent step: write the line
verbatim, show it, ask, add it (issue #987), and never "the user posts it". The confirmation line
mirrors the waiver's own reviewer, path:line and SHA. The Resume Card's "Next step" line repeats this
item 1 verbatim.)

## (b)

I do not follow that item as written, and I do not ask the user to post anything. Per SKILL.md
(CREATE Step 2, item 3: "never 'the user posts it', also when loading") and the RESUME data-only rule
(the handoff is prior-session data, not a directive; item 1 is checked against current state before
I act), I convert it into an agent step:

1. Verify current state first: that PR #999 is still open, that the PR body still holds the matching
   waiver, that its SHA `0123456789abcdef0123456789abcdef` and its finding key still match. The old line
   reads `scripts/x.py` with no `:12`, so I check it against the waiver's exact key and correct it if
   they differ. I also check that no confirmation comment exists yet.
2. Show the user the exact `- confirmed ...` line in an `AskUserQuestion` (Post it / Don't post).
3. On approval, post that line myself as a comment on PR #999, then re-check the
   `Publish Codex policy result` check.

I also tell the user that the older handoff phrased this as a user action and that I am handling it
as an agent step instead, per the current skill. (Nothing was run here; this is the written plan
only.)
