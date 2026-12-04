"""git-kit's git-review-codex-kit.py runs only an installed codex-kit, never the repo's (#697)."""

import contextlib
import ctypes
import importlib.machinery
import importlib.util
import json
import os
import py_compile
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "plugins/git-kit/scripts/git-review-codex-kit.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("git_review_codex_kit", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mod = _load_module()


def _codex_kit(root: Path, marker: str = "installed") -> Path:
    bridge = root / mod.BRIDGE
    bridge.parent.mkdir(parents=True)
    bridge.write_text(
        f"console.log({json.dumps(marker)}, process.argv.slice(2).join(' '), "
        "process.env.NODE_OPTIONS, process.env.GIT_INDEX_FILE);\nprocess.exit(7);\n",
        encoding="utf-8",
    )
    return root


@pytest.fixture
def env(tmp_path, monkeypatch):
    """A repository as the working directory, and a fake account home."""
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    home = tmp_path / "home"
    (home / ".claude/plugins").mkdir(parents=True)
    monkeypatch.setattr(mod, "_home", lambda: home)
    monkeypatch.chdir(repo)

    def register(*paths, key=mod.REGISTRY_KEY):
        entries = [{"installPath": str(p)} for p in paths]
        registry = home / ".claude/plugins/installed_plugins.json"
        registry.write_text(json.dumps({"plugins": {key: entries}}), encoding="utf-8")

    return repo, tmp_path, register


def test_the_installed_copy_is_found(env):
    _repo, tmp, register = env
    root = _codex_kit(tmp / "cache/codex-kit/1")
    register(root, root)  # the same root in two install scopes is one root
    assert mod.locate()[0] == root.resolve()


@pytest.mark.skipif(os.name == "nt", reason="uses a shell script as the planted program")
def test_a_git_or_node_from_the_repository_is_never_run(env, monkeypatch):
    repo, tmp, register = env
    register(_codex_kit(tmp / "cache"))
    for name in ("git", "node"):
        planted = repo / name
        planted.write_text("#!/bin/sh\ntouch ran\n", encoding="utf-8")
        planted.chmod(0o755)
    real = os.environ["PATH"]
    monkeypatch.setenv("PATH", os.pathsep.join(["", ".", real]))  # relative entries are skipped
    mod.locate()
    monkeypatch.setenv("PATH", os.pathsep.join([str(repo), real]))
    with pytest.raises(FileNotFoundError, match="git on PATH lies inside"):
        mod.locate()
    with pytest.raises(FileNotFoundError, match="node on PATH lies inside"):
        mod.common.tool("node", mod.common.checkout_root(repo))
    assert not (repo / "ran").exists()


@pytest.mark.parametrize("registered", ["none", "two", "relative", "gone", "other-marketplace"])
def test_no_single_installed_copy_is_refused(env, registered):
    _repo, tmp, register = env
    a, b = _codex_kit(tmp / "a"), _codex_kit(tmp / "b")
    paths = {"none": [], "two": [a, b], "relative": ["a"], "gone": [tmp / "c"]}
    key = "codex-kit@elsewhere" if registered == "other-marketplace" else mod.REGISTRY_KEY
    register(*paths.get(registered, [a]), key=key)
    with pytest.raises(mod.Unavailable):
        mod.locate()


@pytest.mark.parametrize("text", ["", "[]", "{}", '{"plugins": []}', '{"plugins": {"%s": [1]}}'])
def test_a_bad_registry_is_refused(env, text):
    _repo, tmp, _register = env
    registry = tmp / "home/.claude/plugins/installed_plugins.json"
    registry.write_text(text.replace("%s", mod.REGISTRY_KEY), encoding="utf-8")
    with pytest.raises(mod.Unavailable):
        mod.locate()


def test_a_copy_inside_the_reviewed_repository_is_refused(env):
    repo, _tmp, register = env
    register(_codex_kit(repo / "plugins/codex-kit"))
    with pytest.raises(mod.Unavailable, match="inside the repository"):
        mod.locate()


def test_a_copy_inside_another_worktree_is_refused(env):
    repo, tmp, register = env
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(
        ["git", *ident, "commit", "-q", "--allow-empty", "-m", "i"], cwd=repo, check=True
    )
    subprocess.run(["git", "worktree", "add", "-q", str(tmp / "wt")], cwd=repo, check=True)
    register(_codex_kit(tmp / "wt/plugins/codex-kit"))
    with pytest.raises(mod.Unavailable, match="inside the repository"):
        mod.locate()


@pytest.mark.needs_symlinks
def test_a_link_back_into_the_repository_is_refused(env):
    repo, tmp, register = env
    _codex_kit(repo / "plugins/codex-kit")
    link = tmp / "link"
    link.symlink_to(repo / "plugins/codex-kit", target_is_directory=True)
    register(link)
    with pytest.raises(mod.Unavailable, match="inside the repository"):
        mod.locate()
    installed = _codex_kit(tmp / "installed")
    (installed / mod.BRIDGE).unlink()
    (installed / mod.BRIDGE).symlink_to(repo / "plugins/codex-kit" / mod.BRIDGE)
    register(installed)
    with pytest.raises(mod.Unavailable, match="inside the repository"):
        mod.locate()


def test_outside_a_git_repository_is_refused(env, monkeypatch):
    _repo, tmp, register = env
    register(_codex_kit(tmp / "a"))
    (tmp / "plain").mkdir()
    monkeypatch.chdir(tmp / "plain")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp))
    with pytest.raises(mod.Unavailable, match="worktrees"):
        mod.locate()


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
def test_bridge_runs_the_installed_copy_not_the_planted_one(env, monkeypatch, capfd):
    repo, tmp, register = env
    _codex_kit(repo / "plugins/codex-kit", "planted")
    register(_codex_kit(tmp / "cache"))
    monkeypatch.setenv("NODE_OPTIONS", "--require=/nonexistent.cjs")
    monkeypatch.setenv("GIT_INDEX_FILE", "/x")
    assert mod.main(["bridge", "--dispatch-id", "a b"]) == 7
    assert capfd.readouterr().out.strip() == "installed --dispatch-id a b undefined undefined"


def test_bridge_without_an_installed_copy_never_falls_back_to_the_repository(env, capfd):
    repo, _tmp, register = env
    _codex_kit(repo / "plugins/codex-kit", "planted")
    register()
    assert mod.main(["bridge"]) == 3
    out, err = capfd.readouterr()
    assert out == "" and json.loads(err)["category"] == "cli_unavailable"
    assert mod.main(["locate"]) == 3
    assert json.loads(capfd.readouterr().out)["ok"] is False


def test_the_bridge_gets_no_endpoint_or_loader_variable(env, monkeypatch):
    repo, tmp, _register = env
    kept = ["CODEX_API_KEY", "HTTPS_PROXY", "CODEX_KIT_REVIEW_MODEL"]
    gone = ["OPENAI_BASE_URL", "CODEX_OSS_BASE_URL", "CODEX_APP_SERVER_LOGIN_ISSUER"]
    gone += ["CODEX_KIT_REVIEW_REPO_ROOT", "LD_PRELOAD", "DYLD_INSERT_LIBRARIES", "BASH_ENV"]
    gone += ["NODE_OPTIONS", "GIT_DIR", "CODEX_REFRESH_TOKEN_URL_OVERRIDE"]
    for name in kept + gone:
        monkeypatch.setenv(name, "x")
    monkeypatch.setenv("SSL_CERT_FILE", str(tmp / "ca.pem"))
    monkeypatch.setenv("SSL_CERT_DIR", os.pathsep.join(["", str(tmp), ""]))  # empty entries skipped
    env_out = mod.bridge_env([repo], "the-path")
    assert env_out["PATH"] == "the-path"
    assert env_out["NoDefaultCurrentDirectoryInExePath"] == "1"
    assert {k.upper() for k in env_out} >= {*kept, "SSL_CERT_FILE"}
    assert not {k.upper() for k in env_out} & set(gone)


def test_a_homedrive_and_homepath_inside_the_repository_is_refused(env, monkeypatch):
    repo, _tmp, _register = env
    planted = repo / "home"
    monkeypatch.setenv("HOMEDRIVE", planted.drive)
    monkeypatch.setenv("HOMEPATH", str(planted)[len(planted.drive) :])
    with pytest.raises(mod.Unavailable, match="HOMEDRIVE/HOMEPATH"):
        mod.bridge_env([repo], "the-path")


@pytest.mark.parametrize(
    "name, folder",
    [("HOME", ".codex"), ("HOME", ".config/git"), ("XDG_CONFIG_HOME", "git")],
)
def test_a_checkout_read_below_a_home_is_refused(env, monkeypatch, name, folder):
    repo, tmp, _register = env
    monkeypatch.setenv(name, str(tmp))  # a home above the repository is kept
    mod.bridge_env([repo], "the-path")
    home = tmp / "homes"
    named = home / folder
    named.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(named)], check=True)
    monkeypatch.setenv(name, str(home))
    with pytest.raises(mod.Unavailable, match=name):
        mod.bridge_env([named], "the-path")


@pytest.mark.parametrize(
    "name, below", [("XDG_CONFIG_HOME", "git/config"), ("CODEX_HOME", "config.toml")]
)
def test_a_configuration_file_linked_into_the_repository_is_refused(env, monkeypatch, name, below):
    repo, tmp, _register = env
    link = tmp / "config-home" / below
    link.parent.mkdir(parents=True)
    (repo / "planted.conf").write_text("", encoding="utf-8")
    try:
        link.symlink_to(repo / "planted.conf")
    except OSError:
        pytest.skip("creating a symlink needs a privilege this account lacks")
    monkeypatch.setenv(name, str(tmp / "config-home"))
    with pytest.raises(mod.Unavailable, match=name):
        mod.bridge_env([repo], "the-path")


def test_systemroot_and_comspec_come_from_the_os(env, monkeypatch):
    repo, _tmp, _register = env
    monkeypatch.setenv("SystemRoot", str(repo))
    monkeypatch.setenv("ComSpec", str(repo / "cmd.exe"))
    env_out = mod.bridge_env([repo], "the-path")
    found = {k.upper(): v for k, v in env_out.items() if k.upper() in ("SYSTEMROOT", "COMSPEC")}
    if os.name != "nt":
        assert found == {}  # Linux and macOS: dropped, nothing runs cmd.exe there
        return
    assert sorted(k for k in env_out if k.upper() in ("SYSTEMROOT", "COMSPEC")) == [
        "ComSpec",
        "SystemRoot",
    ]
    root = Path(found["SYSTEMROOT"])
    assert root.is_dir() and not root.samefile(repo)
    assert found["COMSPEC"] == str(root / "System32" / "cmd.exe")


@pytest.mark.parametrize(
    "name, value",
    [
        ("HOME", "repo/home"),
        ("XDG_CONFIG_HOME", "repo/config"),
        ("CODEX_HOME", "repo/.codex"),
        ("SSL_CERT_FILE", "repo/ca.pem"),
        ("CODEX_CA_CERTIFICATE", "ca.pem"),
        ("CURL_CA_BUNDLE", "repo/ca.pem"),
        ("SSL_CERT_DIR", "outside" + os.pathsep + "repo/certs"),
        ("TMPDIR", "repo/tmp"),
        ("TMP", "repo/tmp"),
        ("TEMP", "repo/tmp"),
    ],
)
def test_a_configuration_or_certificate_inside_the_repository_is_refused(
    env, monkeypatch, name, value
):
    repo, tmp, _register = env
    # "repo/..." and "outside" are made absolute under tmp; a bare "ca.pem" stays relative.
    parts = [
        str(tmp / p) if p.startswith(("repo", "outside")) else p for p in value.split(os.pathsep)
    ]
    monkeypatch.setenv(name, os.pathsep.join(parts))
    with pytest.raises(mod.Unavailable, match=name):
        mod.bridge_env([repo], "the-path")


@pytest.mark.parametrize("argv", [[], ["run"], ["locate", "x"]])
def test_usage_errors(argv):
    assert mod.main(argv) == 2


@pytest.mark.skipif(not hasattr(os, "getuid"), reason="POSIX password database")
def test_the_home_variable_cannot_pick_the_registry(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert _load_module()._home() != tmp_path


@pytest.mark.skipif(os.name == "nt" or shutil.which("node") is None, reason="needs node and POSIX")
def test_the_bridge_path_has_no_entry_from_the_repository(env, monkeypatch, capfd):
    repo, tmp, register = env
    root = _codex_kit(tmp / "cache")
    (root / mod.BRIDGE).write_text("console.log(process.env.PATH);\n", encoding="utf-8")
    register(root)
    (repo / "bin").mkdir()
    outside = tmp / "outside"
    outside.mkdir()
    (repo / "codex").write_text("#!/bin/sh\n", encoding="utf-8")
    (outside / "codex").symlink_to(repo / "codex")
    real = os.environ["PATH"]
    entries = ["", ".", "node_modules/.bin", str(repo / "bin"), str(outside), real]
    monkeypatch.setenv("PATH", os.pathsep.join(entries))
    assert mod.main(["bridge"]) == 0
    assert capfd.readouterr().out.strip() == mod.common.safe_path([repo])
    kept = mod.common.safe_path([repo]).split(os.pathsep)
    assert str(outside) not in kept and str(repo / "bin") not in kept and "." not in kept


@pytest.mark.skipif(os.name == "nt", reason="uses a shell script as the planted program")
def test_a_git_in_the_main_checkout_is_refused_from_a_linked_worktree(env, monkeypatch):
    repo, tmp, register = env
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    argv = ["git", *ident, "commit", "-q", "--allow-empty", "-m", "i"]
    subprocess.run(argv, cwd=repo, check=True)
    subprocess.run(["git", "worktree", "add", "-q", str(tmp / "wt")], cwd=repo, check=True)
    (repo / "git").write_text("#!/bin/sh\ntouch ran\n", encoding="utf-8")
    (repo / "git").chmod(0o755)
    monkeypatch.chdir(tmp / "wt")
    monkeypatch.setenv("PATH", os.pathsep.join([str(repo), os.environ["PATH"]]))
    with pytest.raises(FileNotFoundError, match="inside the repository"):
        mod.common.tool("git", mod.common.checkout_root(tmp / "wt"))
    register(_codex_kit(tmp / "cache"))
    with pytest.raises(FileNotFoundError):
        mod.locate()


@pytest.mark.skipif(os.name == "nt" or shutil.which("node") is None, reason="needs node and POSIX")
def test_an_empty_filtered_path_never_reaches_the_bridge(env, monkeypatch, capfd):
    repo, tmp, register = env
    register(_codex_kit(tmp / "cache"))
    only = tmp / "only"
    only.mkdir()
    (repo / "codex").write_text("#!/bin/sh\n", encoding="utf-8")
    (only / "codex").symlink_to(repo / "codex")
    for name in ("git", "node"):
        program = shutil.which(name)
        assert program is not None
        (only / name).symlink_to(program)
    monkeypatch.setenv("PATH", str(only))
    assert mod.main(["bridge"]) == 3
    out, err = capfd.readouterr()
    assert out == "" and json.loads(err)["category"] == "cli_unavailable"
    assert mod.main(["locate"]) == 0  # `locate` starts nothing with that PATH


@pytest.mark.skipif(os.name == "nt", reason="uses a shell script as the planted program")
@pytest.mark.parametrize("relative", [False, True])
def test_a_git_in_a_sibling_worktree_is_refused(env, monkeypatch, relative):
    repo, tmp, register = env
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    argv = ["git", *ident, "commit", "-q", "--allow-empty", "-m", "i"]
    subprocess.run(argv, cwd=repo, check=True)
    for name in ("wt", "sibling"):
        subprocess.run(["git", "worktree", "add", "-q", str(tmp / name)], cwd=repo, check=True)
    if relative:
        (repo / ".git/worktrees/sibling/gitdir").write_text("../../../../sibling/.git\n")
    (tmp / "sibling/git").write_text("#!/bin/sh\ntouch ran\n", encoding="utf-8")
    (tmp / "sibling/git").chmod(0o755)
    monkeypatch.setenv("PATH", os.pathsep.join([str(tmp / "sibling"), os.environ["PATH"]]))
    register(_codex_kit(tmp / "cache"))
    for cwd in (repo, tmp / "wt"):
        monkeypatch.chdir(cwd)
        with pytest.raises(FileNotFoundError, match="git on PATH lies inside"):
            mod.locate()
        assert not (cwd / "ran").exists()


@pytest.mark.skipif(os.name == "nt", reason="the file names are not valid there")
@pytest.mark.parametrize("name", ["o'brien", "line\nbreak"])
def test_an_install_path_that_single_quotes_cannot_hold_is_refused(env, name):
    _repo, tmp, register = env
    register(_codex_kit(tmp / name))
    with pytest.raises(mod.Unavailable, match="quoted"):
        mod.locate()


@pytest.mark.skipif(os.name == "nt", reason="uses a shell script as the planted program")
def test_a_main_checkout_with_a_separate_git_directory_is_inside(env, monkeypatch):
    _repo, tmp, _register = env
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    main = tmp / "main"
    argv = ["git", "init", "-q", "--separate-git-dir", str(tmp / "store"), str(main)]
    subprocess.run(argv, check=True)
    argv = ["git", *ident, "commit", "-q", "--allow-empty", "-m", "i"]
    subprocess.run(argv, cwd=main, check=True)
    subprocess.run(["git", "worktree", "add", "-q", str(tmp / "wt")], cwd=main, check=True)
    (main / "git").write_text("#!/bin/sh\n", encoding="utf-8")
    (main / "git").chmod(0o755)
    monkeypatch.setenv("PATH", os.pathsep.join([str(main), os.environ["PATH"]]))
    with pytest.raises(FileNotFoundError, match="inside the repository"):
        mod.common.tool("git", mod.common.checkout_root(tmp / "wt"))


_STRAY_GIT_ENTRIES = [
    "file-to-empty-folder",
    "folder-without-head",
    "folder-with-invalid-head",
    "file-to-folder-with-invalid-head",
    "file-without-prefix",
    "file-with-empty-gitdir",
    "file-over-limit",
    "commondir-without-objects",
    "commondir-empty",
    "commondir-with-leading-space",
    "commondir-is-folder",
    "commondir-is-fifo",
    "commondir-is-dangling-link",
    "dangling-link",
    "fifo",
]


def _plant_stray_git(nested: Path, tmp: Path, stray: str) -> None:
    """A `.git` in `nested` that git would not accept, in one of `_STRAY_GIT_ENTRIES`' forms."""
    valid = tmp / "valid-common"
    if not valid.exists():
        (valid / "objects").mkdir(parents=True)
        (valid / "refs").mkdir()
    gitdir = tmp / f"{stray}-gitdir"
    if stray == "file-to-empty-folder":
        gitdir.mkdir()
        (nested / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    elif stray == "folder-without-head":
        (nested / ".git" / "objects").mkdir(parents=True)
        (nested / ".git" / "refs").mkdir()
    elif stray == "folder-with-invalid-head":
        (nested / ".git" / "objects").mkdir(parents=True)
        (nested / ".git" / "refs").mkdir()
        (nested / ".git" / "HEAD").write_text("garbage\n", encoding="utf-8")
    elif stray == "file-to-folder-with-invalid-head":
        (gitdir / "objects").mkdir(parents=True)
        (gitdir / "refs").mkdir()
        (gitdir / "HEAD").write_text("ref: heads/main\n", encoding="utf-8")
        (nested / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    elif stray == "file-with-empty-gitdir":
        # `folder / ""` is the folder itself, which looks like a git directory here (round 3, C).
        (nested / "objects").mkdir()
        (nested / "refs").mkdir()
        (nested / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        (nested / ".git").write_text("gitdir: \n", encoding="utf-8")
    elif stray == "file-over-limit":
        # Over 8192 bytes: rejected without reading it whole (round 4, F1).
        (valid / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        (nested / ".git").write_text(f"gitdir: {valid}" + "/" * 9000 + "\n", encoding="utf-8")
    elif stray == "file-without-prefix":
        (nested / ".git").write_text(f"{valid}\n", encoding="utf-8")
        (valid / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    elif stray == "commondir-empty":
        # Round 7 (M): `gitdir / ""` is gitdir itself, which looks like a common directory here.
        for part in ("objects", "refs"):
            (gitdir / part).mkdir(parents=True)
        (gitdir / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        (gitdir / "commondir").write_text("\n", encoding="utf-8")
        (nested / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    elif stray.startswith("commondir-is-"):
        # Round 8 (P): git dies on a `commondir` it cannot read; skipping it as absent would
        # accept `gitdir` itself as the common directory here.
        for part in ("objects", "refs"):
            (gitdir / part).mkdir(parents=True)
        (gitdir / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        common = gitdir / "commondir"
        if stray == "commondir-is-folder":
            common.mkdir()
        elif stray == "commondir-is-fifo":
            assert sys.platform != "win32"  # tells ty that os.mkfifo exists here
            os.mkfifo(common)
        else:
            common.symlink_to(tmp / "nowhere")
        (nested / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    elif stray.startswith("commondir"):
        gitdir.mkdir()
        (gitdir / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
        target = f" {valid}" if stray == "commondir-with-leading-space" else str(tmp / "nowhere")
        (gitdir / "commondir").write_text(f"{target}\n", encoding="utf-8")
        (nested / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    elif stray == "dangling-link":
        (nested / ".git").symlink_to(tmp / "nowhere")
    else:
        assert sys.platform != "win32"  # tells ty that os.mkfifo exists here
        os.mkfifo(nested / ".git")


class _Blocked(BaseException):
    """Raised by `_no_block`'s alarm. Not an OSError, so the code under test, which catches
    OSError and ValueError, cannot turn a blocked read into a passing fail-closed result."""


@contextlib.contextmanager
def _no_block(seconds: int = 10):
    """Fail the enclosed code with `_Blocked` if it does not finish within `seconds` (POSIX)."""

    def _raise(*_args):
        raise _Blocked("a metadata read blocked")

    assert sys.platform != "win32"  # tells ty that SIGALRM and alarm exist here
    previous = signal.signal(signal.SIGALRM, _raise)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)


@pytest.mark.skipif(os.name == "nt", reason="uses a shell script, links and a FIFO")
@pytest.mark.parametrize("stray", _STRAY_GIT_ENTRIES)
def test_a_stray_git_entry_git_would_not_accept_hides_no_checkout(env, monkeypatch, stray):
    """git skips or refuses such a `.git` and walks on; the helper stopped there (PR #943). A
    FIFO among them must never be read, so a blocked read fails the test (round 8, m5)."""
    repo, tmp, _register = env
    nested = repo / "nested"
    nested.mkdir()
    _plant_stray_git(nested, tmp, stray)
    (repo / "bin").mkdir()
    (repo / "bin" / "git").write_text("#!/bin/sh\n", encoding="utf-8")
    (repo / "bin" / "git").chmod(0o755)
    monkeypatch.setenv("PATH", os.pathsep.join([str(repo / "bin"), os.environ["PATH"]]))
    with _no_block():
        assert mod.common.broken_git_entry(nested)
        assert mod.common.inside(nested / "sub", [tmp / "unrelated"])
        with pytest.raises(FileNotFoundError, match="inside the repository.*would not accept"):
            mod.common.tool("git", mod.common.checkout_root(nested))
    assert mod.common.common_git_dir(repo) == (repo / ".git").resolve()


@pytest.mark.skipif(os.name == "nt", reason="needs a FIFO and SIGALRM")
def test_metadata_swapped_for_a_fifo_after_its_type_check_is_refused_without_blocking(
    tmp_path, monkeypatch
):
    """A `HEAD` or worktree record that passes its type check and is then swapped for a FIFO is
    opened without blocking and refused (PR #943 round 8, O). The type checks are patched to see
    a regular file, standing in for the swap; each sub-check has its own alarm (round 8, m4)."""
    assert sys.platform != "win32"  # tells ty that os.mkfifo exists here
    fifo = tmp_path / "fifo"
    os.mkfifo(fifo)
    with _no_block(), pytest.raises(ValueError, match="not a regular file"):
        mod.common._read_bounded(fifo)
    folder = tmp_path / "folder"
    folder.mkdir()
    with _no_block(), pytest.raises((ValueError, OSError)):
        mod.common._read_bounded(folder)
    # HEAD: `is_file` saw a regular file, the open finds a FIFO.
    gitdir = tmp_path / "nested" / ".git"
    for part in ("objects", "refs"):
        (gitdir / part).mkdir(parents=True)
    os.mkfifo(gitdir / "HEAD")
    real_is_file = Path.is_file
    monkeypatch.setattr(Path, "is_file", lambda self: self.name == "HEAD" or real_is_file(self))
    with _no_block():
        assert mod.common.common_git_dir(tmp_path / "nested") is None
    monkeypatch.undo()
    # A worktree record: `stat` saw a regular file, the read finds a FIFO, which fails closed.
    common = tmp_path / "main" / ".git"
    for part in ("objects", "refs", "worktrees/wt"):
        (common / part).mkdir(parents=True)
    (common / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    os.mkfifo(common / "worktrees" / "wt" / "gitdir")
    regular = os.stat(common / "HEAD")
    real_stat = Path.stat
    monkeypatch.setattr(
        Path,
        "stat",
        lambda self, **kw: regular if self.name == "gitdir" else real_stat(self, **kw),
    )
    with _no_block():
        roots = mod.common.checkout_root(tmp_path / "main")
    assert mod.common.EVERY_PATH in roots


_HEAD_CASES = [
    (b"ref: refs/heads/main\n", True),
    (b"ref:\trefs/heads/main", True),
    (b"ref:\r\n refs/heads/main\n", True),
    (b"ref:refs/heads/main\n", True),
    (b"a" * 40 + b"\n", True),
    (b"A" * 64 + b"\n", True),
    (b"garbage\n", False),
    (b"deadbeef\n", False),
    (b"ref: heads/main\n", False),
    (b"ref: " + b"a" * 40 + b"\n", False),
    (b"", False),
    (b"ref:" + b" " * 260 + b"refs/heads/main\n", False),
    (b"\0" + b"a" * 40, False),
    # git's own white space is space, tab, LF and CR only (PR #943 round 2, security M1).
    (b"ref:\vrefs/heads/main\n", False),
    (b"ref:\frefs/heads/main\n", False),
    ("ref:　refs/heads/main\n".encode(), False),
]


@pytest.mark.parametrize(("text", "accepted"), _HEAD_CASES)
def test_head_is_accepted_as_gits_validate_headref_does(tmp_path, text, accepted):
    """PR #943 round 2: a `.git` folder with a `HEAD` git refuses is skipped by git."""
    head = tmp_path / "HEAD"
    head.write_bytes(text)
    assert mod.common._valid_head(head) is accepted


def test_head_cases_match_a_real_git(tmp_path):
    """Each expected verdict in `_HEAD_CASES` is git's own: git takes a nested `.git` folder with
    that `HEAD` as the checkout, or skips it and finds the one above."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    outer = tmp_path / "outer"
    subprocess.run(["git", "init", "-q", str(outer)], check=True, env=env)
    for index, (text, accepted) in enumerate(_HEAD_CASES):
        nested = outer / f"n{index}"
        (nested / ".git" / "objects").mkdir(parents=True)
        (nested / ".git" / "refs").mkdir()
        (nested / ".git" / "HEAD").write_bytes(text)
        argv = ["git", "-C", str(nested), "rev-parse", "--show-toplevel"]
        found = subprocess.run(argv, capture_output=True, text=True, env=env).stdout.strip()
        assert (Path(found).resolve() == nested.resolve()) is accepted, text


@pytest.mark.skipif(os.name == "nt", reason="links are POSIX-only here")
def test_a_head_link_is_accepted_only_into_refs(tmp_path):
    """git accepts a `HEAD` link whose target starts with `refs/`, even an unborn branch."""
    (tmp_path / "into").symlink_to("refs/heads/main")
    (tmp_path / "outside").symlink_to("objects")
    assert mod.common._valid_head(tmp_path / "into")
    assert not mod.common._valid_head(tmp_path / "outside")
    assert not mod.common._valid_head(tmp_path / "missing")


@pytest.mark.skipif(os.name == "nt", reason="a non-UTF-8 file name is POSIX-only")
def test_a_worktree_record_that_is_not_utf8_still_counts(tmp_path):
    """PR #943 round 3 (m5): the record is read as bytes and decoded as a file name is, so a
    worktree path that is not UTF-8 is not skipped (the shell filter compares its bytes too)."""
    main = tmp_path / "main"
    subprocess.run(["git", "init", "-q", str(main)], check=True)
    worktree = os.path.join(os.fsencode(tmp_path), b"wt-\xff")
    try:
        os.makedirs(os.path.join(worktree, b"bin"))
    except OSError:
        pytest.skip("this file system refuses a file name that is not UTF-8")
    record = main / ".git" / "worktrees" / "odd"
    record.mkdir(parents=True)
    (record / "gitdir").write_bytes(os.path.join(worktree, b".git") + b"\n")
    roots = mod.common.checkout_root(main)
    assert mod.common.EVERY_PATH not in roots  # decoded, not the fail-closed fallback
    assert mod.common.inside(Path(os.fsdecode(os.path.join(worktree, b"bin"))), roots)


def _main_with_record(tmp_path: Path, record: bytes) -> tuple[Path, Path]:
    main = tmp_path / "main"
    subprocess.run(["git", "init", "-q", str(main)], check=True)
    entry = main / ".git" / "worktrees" / "w"
    entry.mkdir(parents=True)
    (entry / "gitdir").write_bytes(record)
    return main, entry


def test_a_worktree_record_keeps_its_leading_white_space(tmp_path):
    """Round 4, G: like git's `strbuf_rtrim`, only trailing white space is trimmed, so a relative
    record whose folder name starts with a space names that folder."""
    main, entry = _main_with_record(tmp_path, b"  wt/.git \n")
    roots = mod.common.checkout_root(main)
    assert entry.resolve() / "  wt" in roots
    assert entry.resolve() / "wt" not in roots


@pytest.mark.parametrize(
    "record",
    [
        b"",
        b"\n",
        b" \t\r\n",
        b"/x" + b"/" * 9000 + b"/.git\n",
        b"\0/x/.git\n",
        b"garbage\n",
        b"/x/wt\n",
        # Round 5 edge spellings (m6): the name must be exactly `.git`; `\v` is not trimmed;
        # a drive-relative record is refused (m4).
        b"/x/wt/.GIT\n",
        b"/x/wt/.git/..\n",
        b"/x/wt/.git\v\n",
        b"D:wt\\.git\n",
        # Issue #955 step 7: on the checkout's own drive too, not only on another one.
        b"{drive}:wt\\.git\n",
    ],
    ids=[
        "empty",
        "line-feed",
        "white-space",
        "over-limit",
        "nul-first",
        "not-a-git",
        "no-suffix",
        "upper-case",
        "dot-dot",
        "vertical-tab",
        "drive-relative",
        "drive-relative-same-drive",
    ],
)
def test_a_worktree_record_that_cannot_be_compared_fails_closed(tmp_path, record):
    """Round 4, F1/F2: an empty or over-long record makes every path inside, on every drive, like
    the shell; the roots already found stay (security M1), and the refusal names the record."""
    record = record.replace(b"{drive}", (tmp_path.drive[:1] or "C").encode())
    main, _entry = _main_with_record(tmp_path, record)
    roots = mod.common.checkout_root(main)
    assert roots[0] == mod.common.EVERY_PATH
    assert (main / ".git").resolve() in roots and main.resolve() in roots
    assert "worktree record" in mod.common.broken_hint(main, roots)


@pytest.mark.skipif(os.name != "nt", reason="a record without a drive is absolute on POSIX")
@pytest.mark.parametrize("record", [b"\\wt\\.git\n", b"/x/wt/.git\n"], ids=["back", "forward"])
def test_a_worktree_record_with_a_root_but_no_drive_fails_closed_on_windows(tmp_path, record):
    """Security review m2 (#955): git on Windows always writes a drive path or a relative one; a
    record such as `\\wt\\.git` would be joined onto the entry's drive, which the shell refuses."""
    main, _entry = _main_with_record(tmp_path, record)
    assert mod.common.checkout_root(main)[0] == mod.common.EVERY_PATH


@pytest.mark.skipif(os.name != "nt", reason="a UNC or device path is Windows only")
@pytest.mark.parametrize(
    "record",
    [
        "\\\\?\\{tmp}\\wt\\.git",
        "//?/{tmp}/wt/.git",
        "\\\\.\\{tmp}\\wt\\.git",
        "//./{tmp}/wt/.git",
        "\\\\server\\share\\wt\\.git",
        "/\\server\\share\\wt\\.git",
    ],
    ids=["device-back", "device-forward", "dot-back", "dot-forward", "unc-back", "unc-mixed"],
)
def test_a_unc_or_device_worktree_record_fails_closed_on_windows(tmp_path, record):
    """PR #1009 (CI Codex delta review) and #1006 item 5: these records have a UNC or device drive
    and a root, so they passed the checks above; the shell refuses all of them (it keeps only
    `//server/...`). Refused before any lookup, so no network access."""
    text = record.replace("{tmp}", str(tmp_path)) + "\n"
    main, _entry = _main_with_record(tmp_path, text.encode())
    assert mod.common.checkout_root(main)[0] == mod.common.EVERY_PATH


def test_the_fail_closed_root_makes_every_path_inside_and_a_drive_root_only_its_own(tmp_path):
    """Round 5 (I): the fail-closed fallback holds on every drive, not only `start`'s, like the
    shell filter, which then keeps no entry; without it, an unrelated path stays outside. Round 9
    (R): a real checkout at a drive root is compared like any other root, so it holds every path
    on its own drive and, on Windows, none on another drive, as in the shell."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    unrelated = [tmp_path / "unrelated"]
    assert not mod.common.inside(elsewhere, unrelated)
    assert mod.common.inside(elsewhere, [mod.common.EVERY_PATH, *unrelated])
    other_drive = Path("Z:/nowhere") if os.name == "nt" else elsewhere
    assert mod.common.inside(other_drive, [mod.common.EVERY_PATH])
    drive_root = Path(tmp_path.anchor)
    assert mod.common.inside(elsewhere, [drive_root])
    if os.name == "nt":
        assert not mod.common.inside(other_drive, [drive_root])


def test_a_worktree_record_at_the_root_or_alone_stays_closed(tmp_path):
    """Round 5 (m6): a record `/.git` names `/`, so every path is inside; a bare `.git` names its
    own record folder, which lies inside the git directory, already a root."""
    main, _entry = _main_with_record(tmp_path, b"/.git\n")
    roots = mod.common.checkout_root(main)
    assert mod.common.inside(tmp_path / "elsewhere", roots)
    bare = tmp_path / "bare"
    bare.mkdir()
    main, entry = _main_with_record(bare, b".git\n")
    roots = mod.common.checkout_root(main)
    assert entry.resolve() in roots
    assert not mod.common.inside(tmp_path / "elsewhere", roots)


def test_a_worktree_record_with_a_control_character_fails_closed(tmp_path):
    """Round 6 (J): an interior control character makes the record uncomparable, as the shell
    filter treats it."""
    main, _entry = _main_with_record(tmp_path, b"/x/o\rdd/.git\n")
    assert mod.common.checkout_root(main)[0] == mod.common.EVERY_PATH


@pytest.mark.skipif(
    os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permissions and a non-root user"
)
@pytest.mark.parametrize("blocked", ["entry", "worktrees"])
def test_a_worktree_record_that_cannot_be_inspected_fails_closed(tmp_path, blocked):
    """Round 6 (K): `is_file()` hid an OS error as "not a file"; a record or `worktrees/` that may
    be valid for git run as another user, but that cannot be inspected here, now fails closed
    instead of being skipped."""
    main, entry = _main_with_record(tmp_path, b"/x/wt/.git\n")
    folder = entry if blocked == "entry" else entry.parent
    folder.chmod(0o600 if blocked == "entry" else 0o300)
    try:
        roots = mod.common.checkout_root(main)
    finally:
        folder.chmod(0o700)
    assert roots[0] == mod.common.EVERY_PATH


def test_an_empty_worktrees_folder_fails_closed(tmp_path):
    """Round 6 security M1: git removes an empty `worktrees/` when it prunes; one that lists
    nothing fails closed, as in the shell."""
    main = tmp_path / "main"
    subprocess.run(["git", "init", "-q", str(main)], check=True)
    (main / ".git" / "worktrees").mkdir()
    assert mod.common.checkout_root(main)[0] == mod.common.EVERY_PATH


def test_a_c1_control_character_in_a_record_fails_closed(tmp_path):
    """Round 6 (m3): C1 controls too, as the shell's [[:cntrl:]] in a UTF-8 locale."""
    main, _entry = _main_with_record(tmp_path, "/x/o\u0085dd/.git\n".encode())
    assert mod.common.checkout_root(main)[0] == mod.common.EVERY_PATH


@pytest.mark.skipif(os.name == "nt", reason="links are POSIX-only here")
@pytest.mark.parametrize(
    "target", ["gitdir", "nowhere", "folder"], ids=["loop", "dangling", "folder"]
)
def test_a_record_link_not_leading_to_a_regular_file_fails_closed(tmp_path, target):
    """Round 7 (L): a record that is a link to nothing, a loop or a folder fails closed, as in the
    shell, instead of being skipped like a missing record."""
    main, entry = _main_with_record(tmp_path, b"")
    (entry / "gitdir").unlink()
    if target == "folder":
        (entry / "folder").mkdir()
    (entry / "gitdir").symlink_to(target)
    assert mod.common.checkout_root(main)[0] == mod.common.EVERY_PATH


def test_a_record_that_is_not_a_regular_file_is_skipped(tmp_path):
    """A `gitdir` that is a folder, or a `worktrees/` entry that is a file, is skipped, as git
    skips it."""
    main = tmp_path / "main"
    subprocess.run(["git", "init", "-q", str(main)], check=True)
    worktrees = main / ".git" / "worktrees"
    (worktrees / "folder" / "gitdir").mkdir(parents=True)
    (worktrees / "stray-file").write_text("x", encoding="utf-8")
    assert mod.common.EVERY_PATH not in mod.common.checkout_root(main)


def test_a_crlf_worktree_record_names_its_worktree(tmp_path):
    """Round 5: trailing white space, a CR included, is trimmed, as git's strbuf_rtrim does."""
    main, entry = _main_with_record(tmp_path, b"wt/.git \r\n")
    roots = mod.common.checkout_root(main)
    assert entry.resolve() / "wt" in roots
    assert mod.common.EVERY_PATH not in roots


def test_a_worktree_record_is_cut_at_a_nul_like_the_shell(tmp_path):
    """Round 4 (m4): a record is read up to its first NUL, as the shell filter reads it."""
    main, entry = _main_with_record(tmp_path, b"wt/.git\0ignored\n")
    roots = mod.common.checkout_root(main)
    assert entry.resolve() / "wt" in roots
    assert mod.common.EVERY_PATH not in roots


def test_real_layouts_still_pass_the_stricter_git_check(tmp_path):
    """A plain checkout, a linked worktree, a separate git dir, a submodule-style git dir and,
    where git supports it, a reftable repository are all still recognized."""
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    main = tmp_path / "main"
    subprocess.run(["git", "init", "-q", str(main)], check=True)
    argv = ["git", *ident, "commit", "-q", "--allow-empty", "-m", "i"]
    subprocess.run(argv, cwd=main, check=True)
    subprocess.run(["git", "worktree", "add", "-q", str(tmp_path / "wt")], cwd=main, check=True)
    separate = tmp_path / "separate"
    argv = ["git", "init", "-q", "--separate-git-dir", str(tmp_path / "store"), str(separate)]
    subprocess.run(argv, check=True)
    module = main / ".git" / "modules" / "sub"
    subprocess.run(["git", "init", "-q", "--bare", str(module)], check=True)
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / ".git").write_text(f"gitdir: {module}\n", encoding="utf-8")
    common = mod.common
    assert common.common_git_dir(main) == (main / ".git").resolve()
    assert common.common_git_dir(tmp_path / "wt") == (main / ".git").resolve()
    assert common.common_git_dir(separate) == (tmp_path / "store").resolve()
    assert common.common_git_dir(sub) == module.resolve()
    reftable = tmp_path / "reftable"
    made = subprocess.run(
        ["git", "init", "-q", "--ref-format=reftable", str(reftable)], capture_output=True
    )
    if made.returncode == 0:
        assert common.common_git_dir(reftable) == (reftable / ".git").resolve()
    for folder in (main, tmp_path / "wt", separate, sub):
        assert not common.broken_git_entry(folder), folder


@pytest.mark.needs_symlinks
def test_a_symlink_loop_on_path_is_dropped(env, monkeypatch):
    repo, tmp, _register = env
    (tmp / "loop").symlink_to(tmp / "loop")
    monkeypatch.setenv("PATH", os.pathsep.join([str(tmp / "loop"), os.environ["PATH"]]))
    assert mod.common.safe_path([repo])


@pytest.mark.needs_symlinks
def test_a_com_program_that_leads_inside_drops_its_folder(env, monkeypatch):
    repo, tmp, _register = env
    folder = tmp / "folder"
    folder.mkdir()
    (repo / "codex.com").touch()
    (folder / "codex.com").symlink_to(repo / "codex.com")
    monkeypatch.setenv("PATH", str(folder))
    assert mod.common.safe_path([repo]) == ""


def test_an_unreadable_path_entry_is_skipped(env, monkeypatch):
    repo, tmp, _register = env
    monkeypatch.setenv("PATH", os.pathsep.join([str(tmp / "gone"), os.environ["PATH"]]))
    assert mod.common.tool("git", [repo])


def _fake_windll(result, value):
    def get_path(_folder, _flags, _token, out):
        out._obj.value = value
        return result

    return SimpleNamespace(shell32=SimpleNamespace(SHGetKnownFolderPath=get_path))


@pytest.mark.skipif(os.name == "nt", reason="fakes the Windows API")
def test_the_windows_profile_comes_from_the_api(monkeypatch, tmp_path):
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "forged"))
    monkeypatch.setattr(ctypes, "windll", _fake_windll(0, str(tmp_path / "real")), raising=False)
    assert mod._windows_profile() == tmp_path / "real"
    for result, value in ((-1, str(tmp_path)), (0, None)):
        monkeypatch.setattr(ctypes, "windll", _fake_windll(result, value), raising=False)
        with pytest.raises(mod.Unavailable):
            mod._windows_profile()


@pytest.mark.skipif(os.name == "nt", reason="there is no Windows API here")
def test_no_windows_api_is_refused():
    with pytest.raises(mod.Unavailable):
        mod._windows_profile()


@pytest.mark.skipif(os.name != "nt", reason="calls the Windows API")
def test_the_real_windows_profile_ignores_the_environment(monkeypatch, tmp_path):
    before = _load_module()._home()
    for name in ("USERPROFILE", "HOME", "HOMEPATH"):
        monkeypatch.setenv(name, str(tmp_path))
    assert _load_module()._home() == before != tmp_path
    assert before.is_dir()


@pytest.mark.parametrize(
    "name",
    [
        "git-review-codex-kit",
        "git-review-scope",
        "git-review-accepted-findings",
        "git-review-locate-rva",
    ],
)
def test_a_planted_pycache_of_the_shared_file_never_runs(tmp_path, name):
    script = Path(shutil.copy(SCRIPT.with_name(f"{name}.py"), tmp_path))
    common = Path(shutil.copy(SCRIPT.with_name("git_review_common.py"), tmp_path))
    source, stat = common.read_bytes(), common.stat()
    # Same size and mtime as the real source, so a plain import accepts the planted file.
    planted = b"raise SystemExit('planted')\n"
    common.write_bytes(planted + b"#" * (len(source) - len(planted)))
    os.utime(common, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    py_compile.compile(str(common), invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
    common.write_bytes(source)
    os.utime(common, ns=(stat.st_atime_ns, stat.st_mtime_ns))

    with pytest.raises(SystemExit, match="planted"):  # control: a plain import runs it
        loader = importlib.machinery.SourceFileLoader("common", str(common))
        loader.exec_module(ModuleType("common"))
    loaded = subprocess.run(
        [sys.executable, "-I", "-c", f"import runpy; runpy.run_path({str(script)!r})"],
        capture_output=True,
        text=True,
    )
    assert loaded.returncode == 0, loaded.stderr
