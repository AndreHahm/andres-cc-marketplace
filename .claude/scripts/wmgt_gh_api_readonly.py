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
repository directly, and without the enterprise token variables, which only serve
another host. The wrapper refuses to run when a variable gh finds its config through
(GH_CONFIG_DIR, XDG_CONFIG_HOME, APPDATA, HOME, USERPROFILE) is relative or lies inside
the repository under review (the nearest folder up from the working directory that holds
.git, or the working directory itself outside a repository), so gh cannot read a planted
config or credentials. gh itself is taken from an absolute PATH entry outside that
repository, never by bare name: on Windows a bare name also searches the
working directory. "Inside" is judged by file identity, not spelling, for every
folder on the path that can be stat'ed. GH_TOKEN and GITHUB_TOKEN still pass through, and a
repository that contains gh's install or config location is refused.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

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
# Variables that pick gh's host or repository, or only serve another host; dropped from
# the child environment.
_DROPPED_ENV = {"GH_HOST", "GH_REPO", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN"}


# Variables gh finds its config, and so its stored credentials, through: GH_CONFIG_DIR,
# then XDG_CONFIG_HOME, then on Windows APPDATA, then the home directory.
_CONFIG_ENV = ("GH_CONFIG_DIR", "XDG_CONFIG_HOME", "APPDATA", "HOME", "USERPROFILE")


def _protected_root() -> Path:
    """The repository the working directory is in (the nearest folder up from it that holds
    .git), or the working directory itself outside a repository."""
    cwd = Path.cwd()
    for candidate in (cwd, *cwd.parents):
        if (candidate / ".git").exists():
            return candidate
    return cwd


def _outside_cwd(path: str) -> bool:
    """Whether path is absolute and neither the repository (see _protected_root) nor under
    it, compared by identity (samefile), not spelling, so a \\\\?\\ prefix, a UNC share or a
    case variant of the repository folder still counts as inside."""
    if not os.path.isabs(path):
        return False
    cwd = _protected_root()
    try:
        resolved = Path(path).resolve()
    except (OSError, RuntimeError):  # a symlink loop
        return False
    for candidate in (resolved, *resolved.parents):
        try:
            if candidate.samefile(cwd):
                return False
        except (OSError, ValueError):
            continue
    return True


def _gh() -> str | None:
    """gh from absolute PATH entries outside the repository, or None."""
    name = "gh.exe" if os.name == "nt" else "gh"
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry or not _outside_cwd(entry):
            continue
        candidate = Path(entry) / name
        if candidate.is_file() and os.access(candidate, os.X_OK):
            if _outside_cwd(str(candidate)):
                return str(candidate)
    return None


def _config_inside_cwd() -> str | None:
    """The first config variable that is set and relative or inside the repository."""
    for key in _CONFIG_ENV:
        value = os.environ.get(key)
        if value and not _outside_cwd(value):
            return key
    return None


def _child_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k.upper() not in _DROPPED_ENV}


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

    config = _config_inside_cwd()
    if config is not None:
        print(
            f"wmgt_gh_api_readonly.py: {config} is relative or lies inside the "
            "repository; gh would read its config and credentials from the repository",
            file=sys.stderr,
        )
        return 1
    gh = _gh()
    if gh is None:
        print(
            "wmgt_gh_api_readonly.py: gh was not found on an absolute PATH entry outside "
            "the repository",
            file=sys.stderr,
        )
        return 1
    cmd = [gh, "api", "--method", "GET", endpoint, *rest]
    result = subprocess.run(cmd, env=_child_env())
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
