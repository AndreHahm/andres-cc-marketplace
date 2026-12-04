"""Shared by cross-model-review's Python helpers (issue #697). Imported, never run.

The helpers run as `python3 -I`, which keeps this folder off the import path, so each loads this
file by its own path.
"""

from __future__ import annotations

import os
import re
import stat
from collections.abc import Sequence
from pathlib import Path

# git-scan-staged-files.sh's patterns and a few more, each applied to every path segment.
_SENSITIVE_WORD_RE = re.compile(r"secret|credential|password|token", re.IGNORECASE)
_SENSITIVE_NAME_RE = re.compile(
    r"\.env.*|.*\.env|.*\.(key|pem|p12|p8|pfx|ppk|jks|keystore|kdbx|tfvars|tfstate)(\..*)?"
    r"|.*id_(rsa|ed25519|ecdsa|dsa).*|service-account.*\.json|kubeconfig.*"
    r"|\.(npmrc|pgpass|netrc|pypirc|htpasswd).*",
    re.IGNORECASE | re.DOTALL,
)


def is_sensitive(path: str) -> bool:
    """Whether a path's name marks it as likely to hold a secret. Unlike the commit scan, no ignore
    file exempts a path and letter case does not matter: the cost of a false match is only that
    Codex does not see the file."""
    return bool(
        _SENSITIVE_WORD_RE.search(path)
        or any(_SENSITIVE_NAME_RE.fullmatch(segment) for segment in path.split("/"))
    )


def has_sensitive_name(text: str) -> bool:
    """Whether a part of the text is a sensitive file name; a sensitive word alone is not one."""
    parts = re.split(r"[/:()]", text) + re.split(r"[/:()_-]", text)
    return any(_SENSITIVE_NAME_RE.fullmatch(part) for part in parts)


_HEX40_RE = re.compile(rb"[0-9a-fA-F]{40}")
# A root no file can be (a NUL is never in a file name): `inside` reads it as every path, on
# every drive. `checkout_root` returns it for its fail-closed fallbacks, so a real checkout at
# a drive root is compared by identity like any other root (PR #943 round 9, R).
EVERY_PATH = Path("\0every path")
# Longest `.git`, `commondir` or worktree record read; a longer one is rejected, like the shell's.
_METADATA_LIMIT = 8192


def _read_regular(path: Path, size: int) -> bytes:
    """Up to `size` bytes of `path`, raising ValueError when it is not a regular file. It is opened
    without blocking and checked on the open descriptor, so a file swapped for a FIFO after an
    earlier type check is refused, not waited on (PR #943 round 8, O); the shell does not guard
    this. `O_NOCTTY` keeps a link to a terminal device from becoming the controlling terminal
    before the type check refuses it."""
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOCTTY", 0)
    fd = os.open(path, flags)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f"{path} is not a regular file")
        stream = os.fdopen(fd, "rb")
    except BaseException:
        os.close(fd)
        raise
    with stream:
        return stream.read(size)


def _read_bounded(path: Path) -> bytes:
    """`path`'s bytes, raising ValueError when it holds more than `_METADATA_LIMIT` or is not a
    regular file, so a huge file is never read whole."""
    data = _read_regular(path, _METADATA_LIMIT + 1)
    if len(data) > _METADATA_LIMIT:
        raise ValueError(f"{path} is over {_METADATA_LIMIT} bytes")
    return data


def _valid_head(head: Path) -> bool:
    """Whether git would accept `head` as a repository's `HEAD`, as git's `validate_headref` does:
    a link whose target starts with `refs/`, or a file whose first 255 bytes, up to a NUL, are
    `ref:` and optional spaces, tabs, LFs or CRs (git's own white space; not `\\v` or `\\f`)
    before `refs/`, or start with 40 hex digits (a SHA-256 id starts with them too)."""
    if head.is_symlink():
        return os.readlink(head).startswith("refs/")
    if not head.is_file():
        return False
    data = _read_regular(head, 255).split(b"\0", 1)[0]
    if data.startswith(b"ref:"):
        return data[4:].lstrip(b" \t\n\r").startswith(b"refs/")
    return _HEX40_RE.match(data) is not None


def common_git_dir(folder: Path) -> Path | None:
    """The common git directory that `folder`'s own `.git` names, read without running git.

    None when there is no `.git` entry, and when there is one git would not accept: a `.git` file
    without the `gitdir: ` prefix or with nothing after it, a git directory whose `HEAD` git would
    not accept (see `_valid_head`), or a common directory without `objects/` or `refs/`
    (`broken_git_entry` tells the two apart). Like git, only trailing CRs and LFs are trimmed from
    `.git` and `commondir`, and either file over `_METADATA_LIMIT` bytes is rejected. The check is
    close to git's, not identical, and it differs from the shell filter, which also rejects a
    carriage return."""
    found = folder / ".git"
    try:
        if found.is_file():
            text = _read_bounded(found).decode("utf-8")
            if not text.startswith("gitdir: "):
                return None
            target = text.removeprefix("gitdir: ").rstrip("\r\n")
            if not target:  # `folder / ""` would be `folder` itself; git finds no path here
                return None
            found = folder / target
        if not _valid_head(found / "HEAD"):
            return None
        # git dies on a `commondir` it cannot read, a folder, a FIFO or a dangling link included,
        # so any entry by that name is read, and one that is not a regular file fails (round 8, P).
        if os.path.lexists(found / "commondir"):
            common = _read_bounded(found / "commondir").decode("utf-8").rstrip("\r\n")
            if (
                not common
            ):  # `found / ""` would be `found` itself; the shell rejects it (round 7, M)
                return None
            found = found / common
        if not ((found / "objects").is_dir() and (found / "refs").is_dir()):
            return None
        return found.resolve()
    except (OSError, ValueError, RuntimeError):
        return None


def broken_git_entry(folder: Path) -> bool:
    """Whether `folder` has a `.git` entry, a dangling link included, that git would not accept."""
    return os.path.lexists(folder / ".git") and common_git_dir(folder) is None


def broken_hint(path: Path, roots: Sequence[Path]) -> str:
    """A note for a refusal that a `.git` git would not accept, or a worktree record that cannot
    be compared, may have caused, not the checkout: one above `path`, or `checkout_root`'s
    fail-closed fallback (`EVERY_PATH`)."""
    try:
        fallback = EVERY_PATH in roots
        if fallback or any(broken_git_entry(a) for a in (path, *path.parents)):
            return (
                "; a .git git would not accept, above it or the working directory, or a worktree"
                " record under the git directory that cannot be read or inspected, is empty, too"
                " long, holds a control character, names no .git or is a link not leading to a"
                " regular file, or a worktrees folder that lists nothing, counts too"
                " (git worktree prune removes a stale record)"
            )
    except OSError:
        pass
    return ""


def inside(path: Path, roots: Sequence[Path]) -> bool:
    """Whether `path` or a directory above it is one of `roots`, by identity, not by spelling, or a
    worktree whose common git directory is one of them. A directory above it with a `.git` git
    would not accept (per `common_git_dir`, close to git's check but not identical) counts as
    inside too, failing closed like `git-review-path.sh`. When `EVERY_PATH`, `checkout_root`'s
    fail-closed fallback, is among the roots, every path counts as inside, on every drive, as the
    shell filter then keeps no entry. A real checkout at a drive root is compared like any other
    root, so on Windows only paths on its own drive count, as in the shell."""
    if EVERY_PATH in roots:
        return True
    for ancestor in (path, *path.parents):
        if broken_git_entry(ancestor):
            return True
        common_dir = common_git_dir(ancestor)
        for candidate in (ancestor,) if common_dir is None else (ancestor, common_dir):
            for root in roots:
                try:
                    if candidate.samefile(root):
                        return True
                except (OSError, ValueError):
                    continue
    return False


def checkout_root(start: Path) -> list[Path]:
    """The nearest directory with a `.git` entry, or `start`, then the repository's git directory,
    main checkout and other worktrees, all found without running git.

    When that nearest `.git` is one git would not accept, the real checkout may lie above it, so
    `EVERY_PATH` is returned instead and every path counts as inside. A linked-worktree record
    that is empty, unreadable, over `_METADATA_LIMIT` bytes, cannot be decoded or inspected, holds
    a control character, does not name a `.git` or is a link not leading to a regular file, and a
    `worktrees/` that cannot be listed or lists nothing, add `EVERY_PATH` to the roots found."""
    start = start.resolve()
    roots = [d for d in (start, *start.parents) if os.path.lexists(d / ".git")][:1] or [start]
    if broken_git_entry(roots[0]):
        return [EVERY_PATH]
    common_dir = common_git_dir(roots[0])
    if common_dir is None:
        return roots
    roots.append(common_dir)
    if common_dir.name == ".git":
        roots.append(common_dir.parent)
    uncomparable = False
    try:
        entries = sorted((common_dir / "worktrees").iterdir())
    except (FileNotFoundError, NotADirectoryError):
        entries = []  # no linked worktree
    except OSError:
        entries, uncomparable = [], True  # `worktrees/` cannot be listed (round 6, K)
    else:
        # git removes an empty `worktrees/` when it prunes, so one that lists nothing is
        # abnormal; the shell fails closed on it too (round 6 security M1).
        uncomparable = uncomparable or not entries
    for entry in entries:
        record = entry / "gitdir"
        try:
            info = record.stat()
        except (FileNotFoundError, NotADirectoryError):
            # No record, or an entry that is a file: skipped, as git does. A record that is a
            # link to nothing fails closed, like the shell (round 7, L).
            uncomparable = uncomparable or os.path.islink(record)
            continue
        except OSError:
            uncomparable = True  # cannot be inspected, a link loop included (round 6 K, round 7 L)
            continue
        if not stat.S_ISREG(info.st_mode):
            # A folder or a FIFO is skipped, as git skips it; a link leading to one fails closed.
            uncomparable = uncomparable or os.path.islink(record)
            continue
        try:
            # <worktree>/.git, absolute or relative to the entry, up to a NUL as the shell reads
            # it, decoded as a file name is (a worktree path need not be UTF-8 on Linux). Like
            # git's `strbuf_rtrim`, only trailing white space is trimmed.
            data = _read_bounded(record).split(b"\0", 1)[0]
            text = os.fsdecode(data).rstrip(" \t\n\r")
        except (OSError, ValueError):
            text = ""  # ValueError: over the limit, or not decodable (Windows only)
        named = entry / text
        # As the shell's [[:cntrl:]] in a UTF-8 locale: C0, DEL and C1 (round 6, J and m3).
        control = any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in text)
        # Checked on the record itself: joined to `entry`, a record on `entry`'s own drive such as
        # `C:wt\.git` becomes absolute and would pass (issue #955).
        drive_relative = bool(Path(text).drive) and not Path(text).root
        # A root without a drive (`\wt\.git`) would be joined onto `entry`'s drive; git on Windows
        # writes a drive path or a relative one, and the shell refuses it (security review m2).
        rooted_only = os.name == "nt" and bool(Path(text).root) and not Path(text).drive
        # A UNC or device drive (`\\server\share`, `\\?\C:`, `\\.\C:`) has a root too, but the shell
        # keeps such a record only when spelled `//` plus a character other than `?` or `.`: it
        # refuses `\\...`, `/\...`, `//?/` and `//./` (PR #1009, #1006 item 5).
        unc = os.name == "nt" and Path(text).drive.startswith("\\\\")
        unc_refused = unc and not (text.startswith("//") and text[2:3] not in ("", "?", "."))
        if (
            not text
            or control
            or named.name != ".git"
            or drive_relative
            or rooted_only
            or unc_refused
        ):
            # git takes the worktree as the record minus `/.git`; a record not naming a `.git`
            # cannot be compared to it (PR #943 round 5), nor can a drive-relative one such as
            # `D:wt\.git` or `C:wt\.git`, on any drive, which the shell refuses too.
            uncomparable = True
            continue
        roots.append(named.parent)
    if uncomparable:
        # A worktree that cannot be compared fails closed, like the shell filter: `EVERY_PATH`,
        # which `inside` reads as "every path, on every drive", plus every root found.
        return [EVERY_PATH, *roots]
    return roots


def tool(name: str, forbidden: Sequence[Path]) -> str:
    """The absolute path of program `name`, from absolute PATH entries outside `forbidden` only.

    A bare name would let Windows find the program in the working directory, which is the repository
    under review. Raises FileNotFoundError when there is none, or when the first one is inside.
    """
    if os.name == "nt":
        name += ".exe"
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not os.path.isabs(entry):
            continue
        candidate = Path(entry) / name
        if not os.path.isfile(candidate) or not os.access(candidate, os.X_OK):
            continue
        if inside(candidate, forbidden) or inside(candidate.resolve(), forbidden):
            raise FileNotFoundError(
                f"the {name} on PATH lies inside the repository under review"
                + broken_hint(candidate, forbidden)
            )
        return str(candidate)
    raise FileNotFoundError(f"{name} was not found on PATH")


def safe_path(forbidden: Sequence[Path]) -> str:
    """PATH without relative entries, entries inside `forbidden`, and entries whose `codex`, `node`
    or `git` leads back inside."""
    kept = []
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not os.path.isabs(entry):
            continue
        folder = Path(entry)
        suffixes = ("", ".exe", ".com", ".cmd", ".bat")
        names = [n + ext for n in ("codex", "node", "git") for ext in suffixes]
        programs = [folder / n for n in names if os.path.isfile(folder / n)]
        try:
            resolved = [p.resolve() for p in (folder, *programs)]
        except (OSError, RuntimeError):  # a symlink loop
            continue
        if any(inside(p, forbidden) for p in (folder, *resolved)):
            continue
        kept.append(entry)
    return os.pathsep.join(kept)
