#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Read-only wrapper around `gh api` -- enforces GET-only requests.

`gh api`'s own CLI grammar has no way to express "GET-only" at the tool-permission
level: Claude Code's `Bash(gh api:*)` grant permits any argument, and `gh api`
itself switches to a write request the moment `-f`/`-F` is given, or `--method`/
`-X` names anything other than GET (verified against `gh api --help`: "The
default HTTP request method is GET normally and POST if any parameters were
added"). A skill that only ever needs to read GitHub state and grants
`Bash(gh api:*)` directly is broader than what it actually uses, with nothing at
the permission layer narrowing that back down -- a textual "this skill only
ever issues read calls" disclosure in the skill's own prose is not something
the tool-permission system can verify or enforce.

This wrapper closes that gap for the three workmanagement-kit skills that only
ever need a read: they grant `Bash(${CLAUDE_PLUGIN_ROOT}/scripts/wmgt_gh_api_readonly.py:*)`
instead of `Bash(gh api:*)`, so the permission grant itself is exactly as wide
as what they use, not wider.

Usage: wmgt_gh_api_readonly.py <endpoint> [--jq <expr>] [--paginate]

Only `--jq` (read-side filtering) and `--paginate` (read-side pagination) are
permitted past the endpoint -- an explicit allowlist, not a denylist of known
write flags, so an unrecognized future `gh api` flag fails closed rather than
silently passing through untested. `--method` is always forced to `GET`
internally; a caller cannot override it.

The endpoint itself is allowlisted too: it must be a repository path,
`repos/<owner>/<repo>` optionally followed by `/<more path>` and a `?query`
(gh's `{owner}`/`{repo}` placeholders are fine). A full URL, a path outside
`repos/`, a `..` segment, a `%` in the path (so `%2e%2e` cannot stand in for `..`),
a backslash or whitespace is refused, so the wrapper
cannot be pointed at another host or another API area. Only printable ASCII is
accepted, and a `{...}` placeholder only as a whole `{owner}` or `{repo}` segment
(gh fills those from the working repository's remote). The child process gets the
environment without GH_HOST and GH_REPO, the two variables that name a host or
repository directly; GH_CONFIG_DIR and the token variables still pass through.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

_ALLOWED_FLAGS = {"--jq", "--paginate"}

# repos/<owner>/<repo>[/<path>][?<query>] -- no scheme, host, backslash, whitespace or fragment.
_ENDPOINT_RE = re.compile(
    r"repos/[^/\s?#%\x5c]+/[^/\s?#%\x5c]+(?:/[^\s?#%\x5c]*)?(?:\?[^\s#\x5c]*)?"
)

# Rejects any jq filter that reads the process environment -- gh's bundled jq
# supports env/$ENV/$__loc__, which would let a --jq value dump credentials
# (e.g. GITHUB_TOKEN) into this read-only wrapper's stdout.
_JQ_ENV_LEAK_RE = re.compile(r"\benv\b|\$ENV\b|\$__loc__\b")

_PLACEHOLDERS = {"{owner}", "{repo}"}
# Variables that pick gh's host or repository; dropped from the child environment.
_DROPPED_ENV = {"GH_HOST", "GH_REPO"}


def _endpoint_ok(endpoint: str) -> bool:
    if not (endpoint.isascii() and endpoint.isprintable()) or not _ENDPOINT_RE.fullmatch(endpoint):
        return False
    segments = endpoint.split("?", 1)[0].split("/")
    if ".." in segments:
        return False
    return all(("{" not in s and "}" not in s) or s in _PLACEHOLDERS for s in segments)


def main(argv: list[str]) -> int:
    if not argv:
        print("wmgt_gh_api_readonly.py: missing endpoint argument", file=sys.stderr)
        return 2

    endpoint = argv[0]
    rest = argv[1:]

    if not _endpoint_ok(endpoint):
        print(
            f"wmgt_gh_api_readonly.py: rejected endpoint {endpoint!r} -- only "
            "repos/<owner>/<repo>[/<path>][?<query>] is permitted (no URL, no '..')",
            file=sys.stderr,
        )
        return 1

    if endpoint.startswith("-"):
        print(
            f"wmgt_gh_api_readonly.py: rejected endpoint {endpoint!r} -- endpoint must "
            "not look like a flag",
            file=sys.stderr,
        )
        return 1

    i = 0
    while i < len(rest):
        token = rest[i]
        if token not in _ALLOWED_FLAGS:
            print(
                f"wmgt_gh_api_readonly.py: rejected argument {token!r} -- only "
                f"{sorted(_ALLOWED_FLAGS)} are permitted through this read-only "
                "wrapper; --method/-f/-F/-X/--input and any other flag are refused",
                file=sys.stderr,
            )
            return 1
        if token == "--jq":
            if i + 1 >= len(rest):
                print("wmgt_gh_api_readonly.py: --jq requires a value", file=sys.stderr)
                return 2
            jq_expr = rest[i + 1]
            if _JQ_ENV_LEAK_RE.search(jq_expr):
                print(
                    f"wmgt_gh_api_readonly.py: rejected --jq value {jq_expr!r} -- "
                    "env/$ENV/$__loc__ access is refused to prevent this "
                    "read-only wrapper from being used to dump the process "
                    "environment",
                    file=sys.stderr,
                )
                return 1
            i += 2
        else:
            i += 1

    cmd = ["gh", "api", "--method", "GET", endpoint, *rest]
    env = {k: v for k, v in os.environ.items() if k.upper() not in _DROPPED_ENV}
    result = subprocess.run(cmd, env=env)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
