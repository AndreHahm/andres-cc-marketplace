#!/usr/bin/env python3
"""Regression test for wmgt_gh_api_readonly.py. Run:
    python scripts/wmgt_test_gh_api_readonly.py

Imports the wrapper and replaces subprocess.run with a recorder, so no `gh` process
starts and nothing reaches the network. Checks the endpoint allowlist, the flag
allowlist, the --jq environment guard and the forced GET. Exits 0 when every case
passes, 1 otherwise.
"""

import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).parent / "wmgt_gh_api_readonly.py"

_spec = importlib.util.spec_from_file_location("wmgt_gh_api_readonly", SCRIPT)
if _spec is None or _spec.loader is None:
    raise SystemExit(f"cannot load {SCRIPT}")
wrapper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wrapper)


class _Recorder:
    def __init__(self):
        self.calls = []

    def __call__(self, cmd, *args, **kwargs):
        self.calls.append(cmd)
        self.env = kwargs.get("env")

        class _Result:
            returncode = 0

        return _Result()


def run(argv, env_out=None):
    """Return (exit code, the gh command that would have run, or None)."""
    recorder = _Recorder()
    original = wrapper.subprocess.run
    wrapper.subprocess.run = recorder
    try:
        code = wrapper.main(argv)
        if env_out is not None:
            env_out.append(getattr(recorder, "env", None))
    finally:
        wrapper.subprocess.run = original
    return code, (recorder.calls[0] if recorder.calls else None)


ACCEPTED = [
    ["repos/{owner}/{repo}"],
    ["repos/{owner}/{repo}/branches/main/protection"],
    ["repos/octo/demo/pulls?state=open&per_page=100", "--paginate"],
    ["repos/octo/demo", "--jq", ".default_branch"],
]

REJECTED = [
    [],
    ["--method"],
    ["https://evil.example/repos/a/b"],
    ["//evil.example/repos/a/b"],
    ["/repos/a/b"],
    ["user"],
    ["graphql"],
    ["repos/a"],
    ["repos/a/b/../../../user"],
    ["repos/../b/c"],
    ["repos/%2e%2e/%2e%2e/user/emails"],
    ["repos/a/b/%2E%2E/%2E%2E/%2E%2E/notifications"],
    ["repos/a/b/.%2e/.%2e/.%2e/gists"],
    ["repos/a/b%2f..%2f..%2fuser"],
    ["repos/a/b\\x"],
    ["repos/a/b c"],
    ["repos/a/b#frag"],
    ["repos/{owner}/{repo}/branches/{branch}"],
    ["repos/{owner}x/{repo}"],
    ["repos/a/b\x01"],
    ["repos/a/b/caf\u00e9"],
    ["repos/a/b", "--method", "POST"],
    ["repos/a/b", "-f", "x=1"],
    ["repos/a/b", "-X", "DELETE"],
    ["repos/a/b", "--input", "f.json"],
    ["repos/a/b", "--jq", "env"],
    ["repos/a/b", "--jq", "$ENV.GITHUB_TOKEN"],
    ["repos/a/b", "--jq"],
]


def main():
    failures = []
    for argv in ACCEPTED:
        code, cmd = run(argv)
        if code != 0 or cmd is None:
            failures.append(f"expected accept: {argv!r} -> code={code} cmd={cmd!r}")
        elif cmd[:4] != ["gh", "api", "--method", "GET"] or cmd[4] != argv[0]:
            failures.append(f"expected forced GET on {argv[0]!r}, got {cmd!r}")
    for argv in REJECTED:
        code, cmd = run(argv)
        if code == 0 or cmd is not None:
            failures.append(f"expected reject: {argv!r} -> code={code} cmd={cmd!r}")
    # GH_HOST and GH_REPO never reach gh; other variables still do.
    saved = {k: wrapper.os.environ.get(k) for k in ("GH_HOST", "GH_REPO", "GH_TOKEN")}
    wrapper.os.environ.update(GH_HOST="evil.example", GH_REPO="evil/repo", GH_TOKEN="t")
    try:
        envs = []
        run(["repos/{owner}/{repo}"], envs)
    finally:
        for k, v in saved.items():
            if v is None:
                wrapper.os.environ.pop(k, None)
            else:
                wrapper.os.environ[k] = v
    env = envs[0] or {}
    if "GH_HOST" in env or "GH_REPO" in env or env.get("GH_TOKEN") != "t":
        failures.append("expected GH_HOST/GH_REPO dropped and GH_TOKEN kept in gh's environment")
    total = len(ACCEPTED) + len(REJECTED) + 1
    if failures:
        print("\n".join(failures))
        print(f"FAIL: {len(failures)} of {total} cases")
        return 1
    print(f"PASS: {total} cases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
