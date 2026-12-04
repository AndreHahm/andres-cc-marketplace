#!/usr/bin/env python3
"""Regression test for wmgt_gh_api_readonly.py. Run:
    python scripts/wmgt_test_gh_api_readonly.py

Imports the wrapper and replaces subprocess.run with a recorder, so no `gh` process
starts and nothing reaches the network. Checks the endpoint allowlist, the flag
allowlist, the --jq environment guard, the forced GET, the child environment and how gh
is found on PATH (a fake gh in a temporary folder). Exits 0 when every case
passes, 1 otherwise.
"""

import importlib.util
import os
import shutil
import sys
import tempfile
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


GH_NAME = "gh.exe" if os.name == "nt" else "gh"


def make_gh(folder):
    """A fake gh executable in folder; never run, only found on PATH."""
    folder.mkdir(parents=True, exist_ok=True)
    fake = folder / GH_NAME
    fake.write_text("", encoding="utf-8")
    fake.chmod(0o755)
    return fake


def with_env(updates, fn):
    """Run fn with os.environ updated (a None value removes the key), then restore it."""
    saved = {k: os.environ.get(k) for k in updates}
    try:
        for k, v in updates.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        return fn()
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def env_cases(base, fake_gh, failures):
    """The child environment: host, repo and enterprise-token variables are dropped, and
    a config variable outside the working directory passes through unchanged."""
    outside = str(base / "outside-config")
    cases = [
        (
            {"GH_HOST": "evil.example", "GH_REPO": "evil/repo", "GH_TOKEN": "t"},
            lambda e: "GH_HOST" not in e and "GH_REPO" not in e and e.get("GH_TOKEN") == "t",
            "GH_HOST/GH_REPO dropped, GH_TOKEN kept",
        ),
        (
            {"GH_ENTERPRISE_TOKEN": "e", "GITHUB_ENTERPRISE_TOKEN": "e"},
            lambda e: "GH_ENTERPRISE_TOKEN" not in e and "GITHUB_ENTERPRISE_TOKEN" not in e,
            "enterprise tokens dropped",
        ),
        (
            {"GH_CONFIG_DIR": outside},
            lambda e: e.get("GH_CONFIG_DIR") == outside,
            "outside config kept",
        ),
    ]
    for updates, ok, label in cases:
        envs = []
        with_env(
            {**updates, "PATH": str(fake_gh.parent)},
            lambda envs=envs: run(["repos/{owner}/{repo}"], envs),
        )
        if not ok(envs[0] or {}):
            failures.append(f"env: expected {label}")
    return len(cases)


def config_cases(fake_gh, failures):
    """A config variable gh reads (and so its stored credentials) that is relative or
    inside the working directory makes the wrapper refuse before gh runs."""
    inside = str(Path.cwd() / "inside-config")
    cases = [
        ("GH_CONFIG_DIR", inside),
        ("GH_CONFIG_DIR", "cfg"),
        ("XDG_CONFIG_HOME", inside),
        ("APPDATA", inside),
        ("HOME", str(Path.cwd())),
        ("USERPROFILE", inside),
    ]
    for key, value in cases:
        code, cmd = with_env(
            {key: value, "PATH": str(fake_gh.parent)}, lambda: run(["repos/{owner}/{repo}"])
        )
        if code == 0 or cmd is not None:
            failures.append(f"config: expected refusal for {key}={value!r}, got {cmd!r}")
    return len(cases)


def path_cases(base, failures):
    """gh is taken only from an absolute PATH entry outside the working directory."""
    cwd = base / "repo"
    cwd.mkdir()
    make_gh(cwd)
    make_gh(cwd / "bin")
    cases = [
        (".", "relative PATH entry"),
        (str(cwd / "bin"), "PATH entry inside the working directory"),
    ]
    if os.name == "nt":
        # Same folder, other spelling: compared by identity, not by string.
        cases.append(("\\\\?\\" + str(cwd / "bin"), "\\\\?\\-prefixed PATH entry inside it"))
    previous = Path.cwd()
    os.chdir(cwd)
    try:
        for path, label in cases:
            code, cmd = with_env({"PATH": path}, lambda: run(["repos/{owner}/{repo}"]))
            if code == 0 or cmd is not None:
                failures.append(f"path: expected refusal for gh on a {label}, got {cmd!r}")
    finally:
        os.chdir(previous)
    return len(cases)


def subdir_cases(base, fake_gh, failures):
    """Run from a subdirectory, the whole repository (up to the folder holding .git) still
    counts as inside, while a gh outside it is still accepted (finding #2 of issue #252's
    cross-model review)."""
    repo = base / "subdir-repo"
    (repo / ".git").mkdir(parents=True)
    (repo / "sub").mkdir()
    make_gh(repo / "bin")
    refusals = [
        ({"PATH": str(repo / "bin")}, "gh on a PATH entry elsewhere in the repository"),
        (
            {"GH_CONFIG_DIR": str(repo / "cfg"), "PATH": str(fake_gh.parent)},
            "GH_CONFIG_DIR elsewhere in the repository",
        ),
    ]
    previous = Path.cwd()
    os.chdir(repo / "sub")
    try:
        for updates, label in refusals:
            code, cmd = with_env(updates, lambda: run(["repos/{owner}/{repo}"]))
            if code == 0 or cmd is not None:
                failures.append(f"subdir: expected refusal for {label}, got {cmd!r}")
        code, cmd = with_env({"PATH": str(fake_gh.parent)}, lambda: run(["repos/{owner}/{repo}"]))
        if code != 0 or cmd is None:
            failures.append(f"subdir: expected accept for gh outside the repository, got {code}")
    finally:
        os.chdir(previous)
    return len(refusals) + 1


def main():
    failures = []
    base = Path(tempfile.mkdtemp(prefix="wmgt-gh-test-")).resolve()
    try:
        fake_gh = make_gh(base / "bin")
        for argv in ACCEPTED:
            code, cmd = with_env({"PATH": str(fake_gh.parent)}, lambda argv=argv: run(argv))
            if code != 0 or cmd is None:
                failures.append(f"expected accept: {argv!r} -> code={code} cmd={cmd!r}")
            elif cmd[:4] != [str(fake_gh), "api", "--method", "GET"] or cmd[4] != argv[0]:
                failures.append(f"expected forced GET via {fake_gh} on {argv[0]!r}, got {cmd!r}")
        for argv in REJECTED:
            code, cmd = with_env({"PATH": str(fake_gh.parent)}, lambda argv=argv: run(argv))
            if code == 0 or cmd is not None:
                failures.append(f"expected reject: {argv!r} -> code={code} cmd={cmd!r}")
        extra = (
            env_cases(base, fake_gh, failures)
            + config_cases(fake_gh, failures)
            + path_cases(base, failures)
            + subdir_cases(base, fake_gh, failures)
        )
    finally:
        shutil.rmtree(base, ignore_errors=True)
    total = len(ACCEPTED) + len(REJECTED) + extra
    if failures:
        print("\n".join(failures))
        print(f"FAIL: {len(failures)} of {total} cases")
        return 1
    print(f"PASS: {total} cases")
    return 0


if __name__ == "__main__":
    sys.exit(main())
