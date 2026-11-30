#!/usr/bin/env python3
"""Find the installed codex-kit and run its review bridge (issue #697).

usage: git-review-codex-kit.py locate
       git-review-codex-kit.py bridge <bridge-invoke.mjs arguments>...

`cross-model-review` must never run a bridge that the repository under review supplies, so its
allowed-tools grant names this script instead of a path relative to the working directory. The
codex-kit root is the `installPath` recorded under `codex-kit@andres-cc-marketplace` in
`~/.claude/plugins/installed_plugins.json`, where `~` is the account's home from the password
database on POSIX and from the profile folder API on Windows, never from $HOME or %USERPROFILE% (a
repository's own settings can set variables). CLAUDE_CONFIG_DIR is ignored for the same reason. The
root is refused unless it is absolute, exists, holds the bridge as a regular file, and lies outside
this repository and all of its worktrees; several different installed roots are refused as
ambiguous. This is a check on the location, not on the content: who can write to the user's own
plugin folder is trusted.

`git` and `node` are looked up in the absolute PATH entries only and refused inside the repository:
a bare name would let Windows find one in the working directory, which is the reviewed repository.
The bridge gets a PATH reduced the same way, because it looks `codex` up itself.

`locate` prints `{"ok": true, "root": ...}` (exit 0) or `{"ok": false, "reason": ...}` (exit 3).
`bridge` runs `node <root>/<bridge>` with the arguments unchanged and returns its exit status.
GIT_*, NODE_*, loader and shell start-up variables (some preload code) and the endpoint variables
are dropped for it, and a configuration or certificate variable (HOME and USERPROFILE among them)
inside the repository is refused (issue #918), as is a TMPDIR, TMP or TEMP there. On Windows
SystemRoot and ComSpec come from the OS, elsewhere they are dropped. Still reaching it: the proxy
variables, interpreter start-up variables (PYTHON*, PERL5LIB, RUBYOPT) and CODEX_* names that
are not endpoints. With no usable root, or a
refused variable, it prints a `cli_unavailable` failure and exits 3. Exit 2 is a usage error.
"""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import uuid
from collections.abc import Sequence
from importlib.machinery import SourceFileLoader
from pathlib import Path
from types import CodeType, ModuleType


class _SourceOnlyLoader(SourceFileLoader):
    """Compiles the source itself: a plain import would also run a planted __pycache__ file."""

    def get_code(self, fullname: str) -> CodeType:
        return self.source_to_code(self.get_data(self.path), self.path)


def _load_common() -> ModuleType:
    path = Path(__file__).resolve().with_name("git_review_common.py")
    module = ModuleType("git_review_common")
    _SourceOnlyLoader(module.__name__, str(path)).exec_module(module)
    return module


common = _load_common()

REGISTRY_KEY = "codex-kit@andres-cc-marketplace"
BRIDGE = Path("skills/codex-review-bridge/scripts/bridge-invoke.mjs")
_GIT_TIMEOUT_SECONDS = 30
# FOLDERID_Profile, the current user's profile folder.
_PROFILE_FOLDER = uuid.UUID("5e6c858f-0e22-4760-9afe-ea3317b67173")


class Unavailable(Exception):
    """No codex-kit may be run; the message says why."""


def _home() -> Path:
    if os.name == "posix":
        import pwd

        return Path(pwd.getpwuid(os.getuid()).pw_dir)
    return _windows_profile()


def _windows_profile() -> Path:
    """The account's profile folder as Windows records it, whatever the environment says."""
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        raise Unavailable("the account's home could not be found")
    folder = ctypes.create_string_buffer(_PROFILE_FOLDER.bytes_le, 16)
    found = ctypes.c_wchar_p()
    get_path = windll.shell32.SHGetKnownFolderPath
    get_path.argtypes = [ctypes.c_char_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p]
    get_path.restype = ctypes.c_long
    result = get_path(folder, 0, None, ctypes.byref(found))
    if result != 0 or not found.value:
        raise Unavailable("the account's home could not be found")
    return Path(found.value)


def _clean_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(("GIT_", "NODE_"))}


# The same rules as workmanagement-kit's wmgt_bridge_caller.py (issue #918), copied because an
# installed plugin cannot import a sibling plugin's scripts. The loader and shell start-up
# variables can make the bridge, or a shell Codex starts, run code. The endpoint variables
# choose the host Codex sends credentials and the reviewed text to (every CODEX_* name holding
# one of _ENDPOINT_WORDS), and CODEX_KIT_REVIEW_REPO_ROOT moves the bridge's containment root.
_DROPPED = {"GLIBC_TUNABLES", "BASH_ENV", "ENV", "OPENAI_BASE_URL", "CODEX_KIT_REVIEW_REPO_ROOT"}
_ENDPOINT_WORDS = ("URL", "ISSUER", "ENDPOINT", "HOST", "BASE")
# Where Codex and git find their configuration, and the certificates Codex trusts: refused when
# relative or inside the repository. A HOME inside it would plant ~/.codex/config.toml or
# ~/.gitconfig. SSL_CERT_DIR may list several directories; empty entries are skipped. The
# bridge's Node runtime writes its scratch files to os.tmpdir(), so TMPDIR, TMP and TEMP are
# checked too.
_PATH_VARIABLES = (
    "HOME",
    "USERPROFILE",
    "XDG_CONFIG_HOME",
    "CODEX_HOME",
    "CODEX_SQLITE_HOME",
    "SSL_CERT_FILE",
    "SSL_CERT_DIR",
    "CODEX_CA_CERTIFICATE",
    "CURL_CA_BUNDLE",
    "REQUESTS_CA_BUNDLE",
    "CARGO_HTTP_CAINFO",
    "PIP_CERT",
    "BUNDLE_SSL_CA_CERT",
    "TMPDIR",
    "TMP",
    "TEMP",
)
# What Codex and git read below a home or configuration folder, files included: resolving a
# folder does not resolve a link inside it. Git reads HOME/.config/git when XDG_CONFIG_HOME is
# unset or empty.
_HOME_FILES = (".codex", ".codex/config.toml", ".gitconfig", ".config/git", ".config/git/config")
_READ_BELOW = {
    "HOME": _HOME_FILES,
    "USERPROFILE": _HOME_FILES,
    "HOMEDRIVE/HOMEPATH": (".gitconfig", ".config/git", ".config/git/config"),
    "XDG_CONFIG_HOME": ("git", "git/config"),
    "CODEX_HOME": ("config.toml",),
}
# Codex's runner builds the cmd.exe path for a Windows .cmd shim from SystemRoot, and ComSpec names
# cmd.exe itself: on Windows both are set from the OS, elsewhere both are dropped.
_WINDOWS_VARIABLES = {"SYSTEMROOT", "COMSPEC"}


def _dropped(name: str) -> bool:
    upper = name.upper()
    return (
        upper in _DROPPED
        or upper in _WINDOWS_VARIABLES
        or upper.startswith(("LD_", "DYLD_"))
        or (upper.startswith("CODEX_") and any(word in upper for word in _ENDPOINT_WORDS))
    )


def _windows_variables() -> dict[str, str]:
    """SystemRoot and ComSpec from the OS on Windows, whatever the environment says; else none."""
    if os.name != "nt":
        return {}
    windll = getattr(ctypes, "windll", None)
    if windll is None:
        raise Unavailable("the Windows directory could not be found")
    found = ctypes.create_unicode_buffer(32768)
    length = windll.kernel32.GetSystemWindowsDirectoryW(found, len(found))
    if not 0 < length < len(found):
        raise Unavailable("the Windows directory could not be found")
    root = Path(found.value)
    return {"SystemRoot": str(root), "ComSpec": str(root / "System32" / "cmd.exe")}


def bridge_env(repo_roots: Sequence[Path], search_path: str) -> dict[str, str]:
    """The bridge's environment; credentials, proxies and its checked settings are kept."""
    # With HOME unset, Git for Windows takes its home from HOMEDRIVE + HOMEPATH.
    home_drive = os.environ.get("HOMEDRIVE", "") + os.environ.get("HOMEPATH", "")
    checked = [(n, os.environ.get(n) or "") for n in _PATH_VARIABLES]
    for name, value in [*checked, ("HOMEDRIVE/HOMEPATH", home_drive)]:
        entries = value.split(os.pathsep) if name == "SSL_CERT_DIR" else [value]
        for entry in (Path(e) for e in entries if e):
            # The files read below a home too: a checkout named .codex or git is one.
            below = [entry / d for d in _READ_BELOW.get(name, ())]
            try:
                refused = not entry.is_absolute() or any(
                    common.inside(p, repo_roots) or common.inside(p.resolve(), repo_roots)
                    for p in (entry, *below)
                )
            except (OSError, RuntimeError):
                refused = True
            if refused:
                raise Unavailable(
                    f"{name} is relative or lies inside the repository under review"
                    + common.broken_hint(entry, repo_roots)
                )
    env = {k: v for k, v in _clean_env().items() if not _dropped(k)}
    # Otherwise cmd.exe, running an npm codex shim, finds a bare `node` in the working
    # directory, the repository under review, before PATH.
    env.update(_windows_variables())
    return {**env, "PATH": search_path, "NoDefaultCurrentDirectoryInExePath": "1"}


def worktree_roots() -> list[Path]:
    """The checkout and every worktree: another worktree can hold an unreviewed branch."""
    checkout = common.checkout_root(Path.cwd())
    program = common.tool("git", checkout)
    try:
        result = subprocess.run(
            [program, "worktree", "list", "--porcelain", "-z"],
            env=_clean_env(),
            capture_output=True,
            timeout=_GIT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as err:
        raise Unavailable("could not list this repository's worktrees") from err
    prefix = b"worktree "
    roots = [
        Path(os.fsdecode(field[len(prefix) :]))
        for field in result.stdout.split(b"\0")
        if field.startswith(prefix)
    ]
    if result.returncode != 0 or not roots:
        raise Unavailable("could not list this repository's worktrees")
    return [*checkout, *roots]


def registered_roots(registry: Path) -> set[Path]:
    try:
        data = json.loads(registry.read_text(encoding="utf-8"))
        entries = data["plugins"].get(REGISTRY_KEY, [])
        paths = [entry["installPath"] for entry in entries]
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as err:
        raise Unavailable(f"{registry.name} could not be read") from err
    roots = set()
    for path in paths:
        if not isinstance(path, str) or not os.path.isabs(path):
            continue
        try:
            roots.add(Path(path).resolve(strict=True))
        except (OSError, RuntimeError, ValueError):
            continue
    return roots


def locate() -> tuple[Path, list[Path]]:
    """The codex-kit root, and the directories nothing may be run from."""
    roots = registered_roots(_home() / ".claude" / "plugins" / "installed_plugins.json")
    if len(roots) != 1:
        raise Unavailable(f"expected one installed codex-kit, found {len(roots)}")
    root = roots.pop()
    bridge = root / BRIDGE
    if not bridge.is_file():
        raise Unavailable("the installed codex-kit has no review bridge")
    # The resolved bridge too: a link inside the root could lead back into the repository.
    repo_roots = worktree_roots()
    if common.inside(root, repo_roots) or common.inside(bridge.resolve(), repo_roots):
        raise Unavailable(
            "the installed codex-kit lies inside the repository under review"
            + common.broken_hint(root, repo_roots)
        )
    # SKILL.md puts the root between single quotes in a shell command.
    if "'" in root.as_posix() or not root.as_posix().isprintable():
        raise Unavailable("the installed codex-kit's path cannot be quoted safely")
    return root, repo_roots


def main(argv: Sequence[str]) -> int:
    if not argv or argv[0] not in ("locate", "bridge") or (argv[0] == "locate" and argv[1:]):
        print("usage: git-review-codex-kit.py locate | bridge <arguments>...", file=sys.stderr)
        return 2
    try:
        root, repo_roots = locate()
        node = common.tool("node", repo_roots) if argv[0] == "bridge" else ""
        search_path = common.safe_path(repo_roots)
        if argv[0] == "bridge" and not search_path:
            # With an empty PATH the bridge would find `codex` in the working directory.
            raise Unavailable("no PATH entry is usable outside the repository under review")
        env = bridge_env(repo_roots, search_path) if argv[0] == "bridge" else {}
    except (Unavailable, FileNotFoundError) as err:
        if argv[0] == "locate":
            print(json.dumps({"ok": False, "reason": str(err)}))
        else:
            failure = {"ok": False, "category": "cli_unavailable", "detail": str(err)}
            print(json.dumps(failure), file=sys.stderr)
        return 3
    if argv[0] == "locate":
        print(json.dumps({"ok": True, "root": root.as_posix()}))
        return 0
    try:
        return subprocess.run(
            [node, str(root / BRIDGE), *argv[1:]], env=env, check=False
        ).returncode
    except OSError as err:
        failure = {"ok": False, "category": "cli_unavailable", "detail": f"node: {err.strerror}"}
        print(json.dumps(failure), file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
