# Confirmation Comments for Copied Waivers (step 5.5, issue #987)

A person never writes or edits a review confirmation line: the agent drafts it, shows it verbatim in an
`AskUserQuestion`, and posts it from the user's own `gh` login only after approval. CI accepts a waiver
for a finding on a gate-critical path, on a path not spelled the canonical way, or one
`security-reviewer` raised only with such a comment from an account with the `maintain` or `admin`
role that was never edited (`docs/ci.md`, where the repository has it).

When step 2 copied a waiver or `tracked` line into the body, check which of them CI accepts only with a
confirmation comment: a line whose rule is `security-reviewer` or that waives a finding
`security-reviewer` raised under another rule, whose path is gate-critical (R3 in
`docs/ci-codex-review-user-requirements.md`, in a repository that has it), or whose path is not
spelled the canonical way; a `tracked #<issue>` line needs one for each such path it should cover.
When you cannot tell who raised the finding or whether its path is canonical, draft it: CI ignores a
confirmation it does not need. Before drafting any, read your role:
`gh repo view <owner>/<repo> --json viewerPermission -q .viewerPermission`. On anything but `MAINTAIN`
or `ADMIN`, or when the read fails, CI would ignore your comment: post none, and say that a maintainer
must approve and post each line and that those findings keep blocking in CI until then. Otherwise draft each exact line (`- confirmed <rule> <path> @<fingerprint>`, the waiver's own rule,
path without its `:<line>` and fingerprint, since CI matches a confirmation on those three only;
`- confirmed tracked #<issue> <path>`) and show all of them verbatim in one
`AskUserQuestion` ("Post these lines as a new comment from your account" / "Don't post them"), each
next to the full waiver line it confirms (its kind and reason) and, when known, the waived finding and
its severity: a confirmation is the maintainer's control over that waiver, so the question shows what
is being waived, not only the confirmation line.

Only on approval:

1. `Write` exactly the approved lines to a scratchpad file.
2. Run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/git-write-marker.sh" gh-pr-review-wrapper create-pr` in its own
   `Bash` call.
3. Run `python3 -I "${CLAUDE_PLUGIN_ROOT}/scripts/git-review-api.py" confirm --owner <owner> --repo
   <repo> --pr <number> --body-file <that path>`, with `<owner>/<repo>` parsed from the new PR's `url`.

It posts nothing unless every line is a well-formed confirmation (exit 2): report that and never post
the line another way. A comment starts no CI run, so a confirmation applies from the next run: for a
draft, the full review when it is marked ready; for a ready PR, the next push or body edit (the run
step 4 started when it created the PR read no confirmation yet). Say which. Never tell the user to post
such a line; if they decline, say the finding keeps blocking in CI.
