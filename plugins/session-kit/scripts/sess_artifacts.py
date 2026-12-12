"""Find and remove per-session artifacts that outlive their session transcript.

Claude Code keeps several artifacts per session beside the transcript
(`<projects>/<project>/<session-id>.jsonl`):

- `session-dir`:  `<projects>/<project>/<session-id>/` (`subagents/`, `tool-results/`, ...)
- `file-history`: `~/.claude/file-history/<session-id>/`
- `session-env`:  `~/.claude/session-env/<session-id>/`
- `scratchpad`:   `<temp>/claude-<uid>/<project>/<session-id>/` (`<temp>\\claude\\...` on Windows,
                  where `<project>` is a hex ID rather than the project path)

Claude Code's own sweep removes `file-history`, `session-env` and `tool-results` by age,
but removes `subagents/` and the scratchpad only together with the transcript (Claude Code
docs, checked 2026-12-08: https://code.claude.com/docs/en/claude-directory.md, "Cleaned up
automatically" and "Session scratchpad directory"; https://code.claude.com/docs/en/sessions.md,
"Delete session data"). When
session-kit deletes a transcript itself, those two are never tied to anything again.
The removal after a session deletion (`delete_session_artifacts`) covers all four kinds. The
scan (`find_orphan_artifacts`) covers only `session-dir`: every config dir shares the scratch
root, but only ~/.claude's transcripts are read, so a scratchpad without a transcript may
belong to a live session of another config dir (issue #1061). A scratchpad is removed only
right after this script deleted its session's transcript from ~/.claude; one not removed then,
for whatever reason, is not offered again. It is kept while a config dir directly in the home
folder or in ~/.config still has a transcript with the same ID (a copied config dir). Claude
Code documents no list of config dirs, so one elsewhere, or one that cannot be read, is missed.

An artifact is required, and never removed, while its session ID has a transcript in
any project, while it belongs to the running session (CLAUDE_CODE_SESSION_ID), or while
anything in it changed within the grace window. The grace window applies to every
removal, including the one after a session deletion: a session open in another window
has no other liveness signal once its transcript is gone. It is at least
MIN_GRACE_HOURS.

Safety: a missing or unreadable projects base, a project entry that is a symlink or junction
or cannot be checked or listed, a project folder that is no longer the one checked when it
is listed, or a CLAUDE_CONFIG_DIR other than ~/.claude refuses everything (no complete set
of transcripts could be checked); each listing is bound to the checked folder through a
no-follow descriptor, except on Windows, where the folder is checked again after listing,
which a swap and a swap back between the two checks can still pass; each removal goes
through a descriptor pinned to its checked parent, except on Windows, where it goes by path;
only UUID-named entries are touched; symlinked or junctioned entries, parents and bases
are skipped, never followed; `delete_orphan_artifact` removes only the one path the user
approved (kind, ID and project); scratchpad parents under the shared temp directory must be
owned by the current user and not group- or world-writable (on Windows, which has no
such bits here, they must resolve to a folder inside the current user's profile); every
path is rebuilt from a fixed root plus a validated ID; containment, the transcript and
current-session checks and the grace window are checked again right before each removal; a
tree that cannot be read fully counts as recently changed.
"""

from __future__ import annotations

import datetime as _dt
import glob
import math
import os
import re
import shutil
import stat
import tempfile
import time
from pathlib import Path

CLAUDE_HOME = Path.home() / ".claude"
DEFAULT_FILE_HISTORY_BASE = str(CLAUDE_HOME / "file-history")
DEFAULT_SESSION_ENV_BASE = str(CLAUDE_HOME / "session-env")
DEFAULT_GRACE_HOURS = 24.0
MIN_GRACE_HOURS = 1.0

SCAN_KINDS = ("session-dir",)
ALL_KINDS = ("session-dir", "file-history", "session-env", "scratchpad")

UUID_RE = re.compile(r"\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\Z")
_SAFE_ID_RE = re.compile(r"\A[a-zA-Z0-9_-]+\Z")
_FRESH = float("inf")  # "newest mtime" of a tree that could not be read fully


def default_scratch_root() -> str:
    """Return `<temp>/claude-<uid>`, or `<temp>\\claude` where there is no numeric user ID.

    The Windows form is the one Claude Code itself used there (observed 2026-12-12 under
    %LOCALAPPDATA%\\Temp, issue #1056). CLAUDE_CODE_TMPDIR replaces the temp directory when
    it is set, as in Claude Code itself (https://code.claude.com/docs/en/env-vars.md, checked
    2026-12-09). A relative value is refused: the root, and so what a deletion reaches, would
    depend on the current directory.
    """
    temp = os.environ.get("CLAUDE_CODE_TMPDIR") or tempfile.gettempdir()
    if not os.path.isabs(temp):
        raise ValueError(f"The temp directory {temp} is not an absolute path")
    getuid = getattr(os, "getuid", None)
    if getuid is None:
        return os.path.join(temp, "claude")
    return os.path.join(temp, f"claude-{getuid()}")


def is_session_uuid(value: str) -> bool:
    return bool(UUID_RE.match(value))


def validate_grace_hours(grace_hours: float) -> float:
    """Reject NaN, infinity and anything below MIN_GRACE_HOURS."""
    try:
        finite = math.isfinite(grace_hours)
    except (OverflowError, TypeError):
        finite = False  # an int too large for a float, or not a number at all
    if not finite or grace_hours < MIN_GRACE_HOURS:
        raise ValueError(
            f"Invalid grace hours: {grace_hours} (must be a finite number >= {MIN_GRACE_HOURS:g})"
        )
    return grace_hours


def _is_within(path: str, root: str) -> bool:
    resolved = os.path.normcase(os.path.realpath(path))
    resolved_root = os.path.normcase(os.path.realpath(root))
    return resolved == resolved_root or resolved.startswith(resolved_root + os.sep)


def _is_plain_dir(path: str) -> bool:
    """True for a real directory that is not a symlink, junction or other reparse point."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
        return False
    # os.path.isjunction exists from Python 3.12; the attribute check also covers older
    # Windows Pythons. Both are no-ops on other platforms.
    is_junction = getattr(os.path, "isjunction", None)
    if is_junction is not None and is_junction(path):
        return False
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return not (getattr(st, "st_file_attributes", 0) & reparse_flag)


def _is_private_dir(path: str) -> bool:
    """A plain dir owned by the current user and not group- or world-writable (POSIX).

    Used for the scratchpad parents, which live in the shared temp directory: another
    local user must not be able to create, replace or swap anything inside them. Windows
    has no owner or mode bits to check here, so the dir must instead resolve to a place
    inside the current user's profile (where the default %LOCALAPPDATA%\\Temp lives);
    a CLAUDE_CODE_TMPDIR outside it is refused.
    """
    if not _is_plain_dir(path):
        return False
    getuid = getattr(os, "getuid", None)
    if getuid is None:
        return _is_in_user_profile(path)
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return st.st_uid == getuid() and not st.st_mode & 0o022


def _is_in_user_profile(path: str) -> bool:
    """True when `path`, resolved, lies inside the current user's profile folder.

    A profile with fewer than two folders below its drive (such as C:\\Users or D:\\) is
    refused: it would hold other users' profiles, or C:\\Users\\Public, as well.
    """
    profile = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    if not profile or not os.path.isabs(profile):
        return False
    if len(Path(os.path.realpath(profile)).parts) < 3:
        return False
    return _is_within(path, profile) and not _is_within(profile, path)


def _safe_listdir(path: str) -> list[str] | None:
    """Sorted entries, or None when the directory vanished or cannot be read."""
    try:
        return sorted(os.listdir(path))
    except OSError:
        return None


def _is_link(path: str) -> bool:
    """True for a symlink, junction or other reparse point (not followed)."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    is_junction = getattr(os.path, "isjunction", None)
    if is_junction is not None and is_junction(path):
        return True
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(getattr(st, "st_file_attributes", 0) & reparse_flag)


def _same_dir(checked: os.stat_result, now: os.stat_result) -> bool:
    """True when `now` is the same plain directory `checked` described (device and inode)."""
    return (
        stat.S_ISDIR(now.st_mode)
        and checked.st_ino != 0
        and (now.st_dev, now.st_ino) == (checked.st_dev, checked.st_ino)
    )


def _list_dir_nofollow(path: str, checked: os.stat_result) -> list[str]:
    """List the directory `checked` (its earlier lstat) describes, without following a link.

    Raises ValueError when the directory at `path` is no longer that one, so a folder
    swapped in after the check (an empty one, or a link) can never hide transcripts.
    Where the platform supports it, the directory is opened with O_NOFOLLOW and its
    descriptor is compared with `checked` before it is listed, which binds the listing to
    the checked folder. Windows has no such descriptor here: the folder is listed by path
    and checked again afterwards, which narrows the race but cannot close it (a swap and
    a swap back between the two checks is not seen).
    """
    if checked.st_ino == 0:
        raise ValueError(
            f"Cannot identify {path} (this filesystem reports no inode); refusing to list it"
        )
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    directory = getattr(os, "O_DIRECTORY", 0)
    if nofollow and directory and os.listdir in os.supports_fd:
        fd = os.open(path, os.O_RDONLY | nofollow | directory)
        try:
            if not _same_dir(checked, os.fstat(fd)):
                raise ValueError(f"{path} changed after it was checked; refusing to list it")
            return os.listdir(fd)
        finally:
            os.close(fd)
    names = os.listdir(path)
    if _is_link(path) or not _same_dir(checked, os.lstat(path)):
        raise ValueError(f"{path} changed after it was checked; refusing to use its listing")
    return names


def _refuse_other_config_dir() -> None:
    """Refuse when CLAUDE_CONFIG_DIR points away from ~/.claude.

    Transcripts are read only from ~/.claude/projects, so another config dir's sessions are
    not seen, while its scratchpads sit in the same scratch root as ~/.claude's.
    """
    value = os.environ.get("CLAUDE_CONFIG_DIR")
    if not value:
        return
    configured = os.path.realpath(os.path.expanduser(value))
    if os.path.normcase(configured) != os.path.normcase(os.path.realpath(CLAUDE_HOME)):
        raise ValueError(
            f"CLAUDE_CONFIG_DIR is set to {value}, not {CLAUDE_HOME}; only {CLAUDE_HOME}'s"
            " transcripts are read, and scratchpads are shared across config dirs"
        )


def _transcript_ids(projects_base: str) -> set[str]:
    """Every session ID that has a transcript in any project.

    Fails closed: a missing projects base, a project entry that is a symlink or junction,
    or a project dir that cannot be listed raises instead of being skipped, because its
    transcripts would be unknown and every artifact would look orphaned (for example when
    Claude Code's config dir was moved elsewhere). Nothing is followed.
    """
    ids: set[str] = set()
    _refuse_other_config_dir()
    try:
        base_st = os.lstat(projects_base)
    except OSError:
        base_st = None
    if base_st is None or not _is_plain_dir(projects_base):
        raise ValueError(
            f"Projects directory {projects_base} is missing or not a plain directory;"
            " cannot tell which sessions still have a transcript"
        )
    try:
        projects = _list_dir_nofollow(projects_base, base_st)
    except OSError as err:
        raise ValueError(
            f"Cannot list projects directory {projects_base} ({err.strerror});"
            " cannot tell which sessions still have a transcript"
        ) from err
    for proj in projects:
        proj_dir = os.path.join(projects_base, proj)
        # Any lstat failure refuses, including an entry that vanished after the listing:
        # treating it as "not a folder" would silently drop its transcripts.
        try:
            st = os.lstat(proj_dir)
        except OSError as err:
            raise ValueError(
                f"Cannot check project entry {proj_dir} ({err.strerror});"
                " cannot tell which sessions still have a transcript"
            ) from err
        # Decide from this lstat first; a second read could disagree if the entry changed.
        reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        if (
            stat.S_ISLNK(st.st_mode)
            or getattr(st, "st_file_attributes", 0) & reparse_flag
            or _is_link(proj_dir)
        ):
            raise ValueError(
                f"Project entry {proj_dir} is a symlink or junction; its transcripts"
                " cannot be checked without following it"
            )
        if not stat.S_ISDIR(st.st_mode):
            continue  # a plain file beside the project folders
        try:
            names = _list_dir_nofollow(proj_dir, st)
        except OSError as err:
            raise ValueError(
                f"Cannot list project directory {proj_dir} ({err.strerror});"
                " cannot tell which sessions still have a transcript"
            ) from err
        for name in names:
            if name.endswith(".jsonl"):
                ids.add(name[: -len(".jsonl")])
    return ids


def _tree_stats(path: str) -> tuple[int, int, float]:
    """Size in bytes, file count and newest mtime of a tree, without following symlinks.

    Fails closed: if any part of the tree cannot be read, the newest mtime is _FRESH, so
    the tree always counts as changed within the grace window.
    """
    size = 0
    files = 0
    unreadable = False

    def _onerror(_err: OSError) -> None:
        nonlocal unreadable
        unreadable = True

    try:
        newest = os.lstat(path).st_mtime
    except OSError:
        return 0, 0, _FRESH
    for dirpath, dirnames, filenames in os.walk(path, onerror=_onerror, followlinks=False):
        # followlinks=False skips symlinks but can still descend into a Windows junction;
        # prune every link so a target outside the tree is never counted (it is not removed).
        dirnames[:] = [d for d in dirnames if not _is_link(os.path.join(dirpath, d))]
        for name in dirnames + filenames:
            try:
                st = os.lstat(os.path.join(dirpath, name))
            except OSError:
                unreadable = True
                continue
            newest = max(newest, st.st_mtime)
            if not stat.S_ISDIR(st.st_mode):
                size += st.st_size
                files += 1
    return size, files, (_FRESH if unreadable else newest)


def _scratch_project_dirs(scratch_root: str | None) -> list[str]:
    """Project dirs under the scratch root that are safe to look into."""
    if not scratch_root or not _is_private_dir(scratch_root):
        return []
    dirs = []
    for name in _safe_listdir(scratch_root) or []:
        path = os.path.join(scratch_root, name)
        if _is_private_dir(path):
            dirs.append(path)
    return dirs


def _project_dirs(projects_base: str) -> list[str]:
    if not _is_plain_dir(projects_base):
        return []
    return [
        os.path.join(projects_base, name)
        for name in _safe_listdir(projects_base) or []
        if _is_plain_dir(os.path.join(projects_base, name))
    ]


def _artifact_paths(
    kind: str,
    session_id: str,
    *,
    projects_base: str,
    file_history_base: str,
    session_env_base: str,
    scratch_root: str | None,
) -> list[tuple[str, str]]:
    """(path, root) pairs where an artifact of this kind for this ID could live."""
    if kind == "session-dir":
        return [(os.path.join(p, session_id), p) for p in _project_dirs(projects_base)]
    if kind == "scratchpad":
        return [(os.path.join(p, session_id), p) for p in _scratch_project_dirs(scratch_root)]
    if kind in ("file-history", "session-env"):
        base = file_history_base if kind == "file-history" else session_env_base
        # Same rule as the projects base: a symlinked or junctioned base is not followed.
        if not _is_plain_dir(base):
            return []
        return [(os.path.join(base, session_id), base)]
    raise ValueError(f"Unknown artifact kind: {kind}")


def _transcript_in_other_config_dir(session_id: str) -> str | None:
    """A transcript with this ID in another config dir in the home folder or ~/.config.

    Only looks for the file; nothing in it is read. `session_id` must be a checked UUID, so
    it holds no glob characters. Folders that cannot be read are passed over.
    """
    home = CLAUDE_HOME.parent
    own = os.path.realpath(CLAUDE_HOME / "projects")  # all that is read as our own
    for base in (str(home), str(home / ".config")):
        for name in ("*", ".*"):  # "*" does not match hidden folders
            pattern = os.path.join(glob.escape(base), name, "projects", "*", f"{session_id}.jsonl")
            for path in glob.iglob(pattern):
                if not _is_within(path, own):
                    return path
    return None


def _other_config_dir_reason(session_id: str) -> str | None:
    """Why a scratchpad is kept for a session of another config dir, or None."""
    other = _transcript_in_other_config_dir(session_id)
    return f"session still has a transcript in another config dir: {other}" if other else None


def _current_session_id() -> str | None:
    value = os.environ.get("CLAUDE_CODE_SESSION_ID")
    return value if value and _SAFE_ID_RE.match(value) else None


def _iso(ts: float) -> str:
    return _dt.datetime.fromtimestamp(ts, tz=_dt.UTC).isoformat()


def _scratch_notes(scratch_root: str | None) -> list[str]:
    """One note for a scratch root, or for each project folder in it, that is not checked."""
    if scratch_root is None:
        return ["scratchpad not checked: no scratch root was given"]
    if not os.path.lexists(scratch_root):
        return [f"scratchpad not checked: {scratch_root} does not exist"]
    unsafe = (
        "is a symlink, not owned by this user, or writable by others"
        if hasattr(os, "getuid")
        else "is a symlink or junction, or outside this user's profile"
    )
    if not _is_private_dir(scratch_root):
        return [f"scratchpad not checked: {scratch_root} {unsafe}"]
    names = _safe_listdir(scratch_root)
    if names is None:
        return [f"scratchpad not checked: {scratch_root} could not be read"]
    paths = [os.path.join(scratch_root, name) for name in names]
    return [
        f"scratchpad folder not checked: {path} {unsafe}"
        for path in paths
        if (_is_link(path) or os.path.isdir(path)) and not _is_private_dir(path)
    ]


def _removal_error(err: OSError | ValueError) -> str:
    """Error text for a failed removal.

    A ValueError refuses before anything is removed. An OSError can stop the removal
    midway, so its text must not read as if the folder were still complete.
    """
    if isinstance(err, OSError):
        return f"{err} (part of the folder may already be removed)"
    return str(err)


def find_orphan_artifacts(
    projects_base: str,
    grace_hours: float = DEFAULT_GRACE_HOURS,
    now: float | None = None,
) -> dict:
    """List `session-dir` artifacts whose session has no transcript.

    Scratchpads are never listed: nothing shows which config dir owns one (issue #1061).
    Read-only. Returns candidates, their total size, the entries that were looked at but
    not offered (with the reason), and notes on roots that were not checked.
    """
    grace_hours = validate_grace_hours(grace_hours)
    now = time.time() if now is None else now
    required = _transcript_ids(projects_base)
    current = _current_session_id()
    candidates: list[dict] = []
    skipped: list[dict] = []
    notes: list[str] = []

    kind = "session-dir"
    for parent in _project_dirs(projects_base):
        names = _safe_listdir(parent)
        if names is None:
            notes.append(f"could not read {parent}; its entries were not considered")
            continue
        for name in names:
            path = os.path.join(parent, name)
            if not os.path.isdir(path):
                continue  # transcripts and other files beside the session dirs
            if not is_session_uuid(name):
                if name != "memory":
                    skipped.append({"kind": kind, "path": path, "reason": "not a session ID"})
                continue
            if not _is_plain_dir(path):
                skipped.append({"kind": kind, "path": path, "reason": "symlink or not a directory"})
                continue
            if name in required:
                continue
            if name == current:
                skipped.append({"kind": kind, "path": path, "reason": "current session"})
                continue
            size, files, newest = _tree_stats(path)
            if newest == _FRESH:
                skipped.append({"kind": kind, "path": path, "reason": "could not be read fully"})
                continue
            age_hours = max(0.0, (now - newest) / 3600)
            if age_hours < grace_hours:
                skipped.append(
                    {"kind": kind, "path": path, "reason": "changed within grace window"}
                )
                continue
            candidates.append(
                {
                    "kind": kind,
                    "session_id": name,
                    "project": os.path.basename(parent),
                    "path": path,
                    "size_bytes": size,
                    "file_count": files,
                    "last_modified": _iso(newest),
                    "age_hours": round(age_hours, 1),
                }
            )
    return {
        "candidates": candidates,
        "total_size_bytes": sum(c["size_bytes"] for c in candidates),
        "grace_hours": grace_hours,
        "skipped": skipped,
        "notes": notes,
    }


def _assert_not_required(session_id: str, projects_base: str) -> None:
    """Refuse a session that has a transcript or is the running session.

    Called again right before every removal, not only once up front: a session can
    write its transcript between the scan (or the first check) and the deletion.
    """
    if session_id in _transcript_ids(projects_base):
        raise ValueError(f"Session {session_id} still has a transcript; its artifacts are required")
    if session_id == _current_session_id():
        raise ValueError(f"Session {session_id} is the current session")


def assert_artifacts_removable(session_id: str, projects_base: str) -> None:
    """Refuse up front when the transcripts or the current session rule the removal out.

    Called before a session's transcript is deleted together with its leftovers: refused
    only afterwards, its scratchpad could never be removed (the scan does not list it).
    Applies to every ID, also a non-UUID one, which has no leftovers to remove. The grace
    window and the other config dirs are checked later, for each leftover.
    """
    # Raises when the transcripts cannot all be checked. The exact ID is required because a
    # case-insensitive filesystem also finds the file under another spelling, which would
    # get past the current-session check.
    if session_id not in _transcript_ids(projects_base):
        raise ValueError(f"No transcript is named exactly {session_id}.jsonl")
    if session_id == _current_session_id():
        raise ValueError(f"Session {session_id} is the current session")


def _remove_if_stale(
    path: str,
    root: str,
    session_id: str,
    projects_base: str,
    grace_hours: float,
    now: float,
    *,
    scratchpad: bool = False,
) -> tuple[str, int | str]:
    """Re-check one artifact and remove it.

    Returns ("deleted", freed_bytes) or ("skipped", reason). Raises ValueError when the
    session is required (transcript or current session) or the path escapes its root,
    and OSError when the removal itself fails.

    The grace window is checked before and again after the transcript check, which lists
    every project and can take a while, so a write during that listing keeps the tree. For
    a scratchpad, a transcript in another config dir is looked for after that listing too.
    A write between the last check and the removal can still be lost: the remover cannot
    lock out a writer. Right before the removal the target and its parent are checked to be
    the same folders, reached the same way, as at the start, and the removal itself goes
    through a descriptor pinned to the parent (`_remove_tree`; by path on Windows).
    """
    if not _is_plain_dir(path):
        return "skipped", "symlink or not a directory"
    if not _is_within(path, root) or os.path.realpath(path) == os.path.realpath(root):
        raise ValueError("Path traversal detected")
    root_real = os.path.realpath(root)
    try:
        root_st, path_st = os.lstat(root), os.lstat(path)
    except OSError:
        return "skipped", "symlink or not a directory"
    size, reason = _stale_size(path, grace_hours, now)
    if reason:
        return "skipped", reason
    _assert_not_required(session_id, projects_base)
    if scratchpad and (reason := _other_config_dir_reason(session_id)):
        return "skipped", reason
    size, reason = _stale_size(path, grace_hours, now)
    if reason:
        return "skipped", reason
    if not _unchanged(path, root, root_real, root_st, path_st):
        raise ValueError("Path traversal detected: the folder or its parent changed")
    _remove_tree(path, root, root_st)
    return "deleted", size


def _remove_tree(path: str, root: str, root_st: os.stat_result) -> None:
    """Remove `path`, a direct child of `root`, through a descriptor pinned to `root`.

    Where the platform supports it, `root` is opened without following a link, compared
    with its first lstat, and the child is removed relative to that descriptor, so a swap of
    `root` or of any folder above it after the checks cannot redirect the removal; rmtree's
    descriptor walk also refuses a link at the child and never follows one inside it.
    Windows has no such descriptor: the removal goes by path right after `_unchanged`, and a
    swap in between is not detected (the same limit as the transcript listing, #1060).
    """
    name = os.path.basename(path)
    if os.path.join(root, name) != path:
        raise ValueError("Path traversal detected: not a direct child of its root")
    nofollow = getattr(os, "O_NOFOLLOW", 0)
    directory = getattr(os, "O_DIRECTORY", 0)
    if not (nofollow and directory and getattr(shutil.rmtree, "avoids_symlink_attacks", False)):
        shutil.rmtree(path)  # unlinks symlinks inside the tree, never follows them
        return
    fd = os.open(root, os.O_RDONLY | nofollow | directory)
    try:
        if not _same_dir(root_st, os.fstat(fd)):
            raise ValueError("Path traversal detected: the parent changed before removal")
        shutil.rmtree(name, dir_fd=fd)
    finally:
        os.close(fd)


def _unchanged(
    path: str, root: str, root_real: str, root_st: os.stat_result, path_st: os.stat_result
) -> bool:
    """True when root and path are still the plain dirs checked first, reached the same way."""
    if os.path.realpath(root) != root_real or not _is_plain_dir(root) or not _is_plain_dir(path):
        return False
    try:
        return _same_dir(root_st, os.lstat(root)) and _same_dir(path_st, os.lstat(path))
    except OSError:
        return False


def _stale_size(path: str, grace_hours: float, now: float) -> tuple[int, str | None]:
    """Size of the tree and a skip reason, or None when it is past the grace window."""
    size, _files, newest = _tree_stats(path)
    if newest == _FRESH:
        return size, "could not be read fully"
    if (now - newest) / 3600 < grace_hours:
        return size, "changed within grace window"
    return size, None


def delete_orphan_artifact(
    kind: str,
    session_id: str,
    project: str,
    projects_base: str,
    grace_hours: float = DEFAULT_GRACE_HOURS,
    now: float | None = None,
) -> dict:
    """Delete the one scanned artifact the user approved: this kind, ID and project.

    `project` is the candidate's `project` field from the scan. It is only compared with
    the names of the real project folders under the root, never joined into a path, so
    the same ID in another project is never touched (the user saw and approved one path).
    The target is re-checked right before its removal; left alone it is reported under
    `skipped`, a failed removal under `errors`. Raises only when the request itself is
    refused (kind, ID, grace window, required session) or the target does not exist.
    """
    if kind not in SCAN_KINDS:
        raise ValueError(f"Invalid artifact kind: {kind} (expected one of {', '.join(SCAN_KINDS)})")
    if not is_session_uuid(session_id):
        raise ValueError(f"Invalid session ID: {session_id}")
    grace_hours = validate_grace_hours(grace_hours)
    now = time.time() if now is None else now
    _assert_not_required(session_id, projects_base)

    paths = _artifact_paths(
        kind,
        session_id,
        projects_base=projects_base,
        file_history_base="",
        session_env_base="",
        scratch_root=None,
    )
    targets = [(p, r) for p, r in paths if os.path.basename(r) == project and os.path.lexists(p)]
    if not targets:
        raise ValueError(f"No {kind} artifact found for session {session_id} in project {project}")

    deleted: list[str] = []
    skipped: list[dict] = []
    errors: list[dict] = []
    freed = 0
    for path, root in targets:
        try:
            outcome, detail = _remove_if_stale(
                path, root, session_id, projects_base, grace_hours, now
            )
        except (OSError, ValueError) as err:
            errors.append({"path": path, "error": _removal_error(err)})
            continue
        if outcome == "deleted":
            freed += int(detail)
            deleted.append(path)
        else:
            skipped.append({"path": path, "reason": detail})
    return {
        "deleted": bool(deleted),
        "kind": kind,
        "session_id": session_id,
        "paths": deleted,
        "freed_bytes": freed,
        "skipped": skipped,
        "errors": errors,
    }


def delete_session_artifacts(
    session_id: str,
    projects_base: str,
    file_history_base: str,
    session_env_base: str,
    scratch_root: str | None,
    grace_hours: float = DEFAULT_GRACE_HOURS,
    now: float | None = None,
) -> dict:
    """Remove every artifact kind of a session whose transcript was just deleted.

    Same checks as the scan, including the grace window: a session open in another window
    has no other liveness signal once its transcript is gone, so anything changed within
    the window is kept and reported under `skipped`. Each kind is attempted even if
    another fails; failures go under `errors`.
    """
    grace_hours = validate_grace_hours(grace_hours)
    now = time.time() if now is None else now
    notes = _scratch_notes(scratch_root)
    if not is_session_uuid(session_id):
        # Artifact dirs are UUID-named; a non-UUID ID could match unrelated dirs such
        # as a project's memory/ folder, so nothing is touched.
        notes.append(f"leftovers not checked: {session_id} is not a session UUID")
        return {"deleted": [], "skipped": [], "errors": [], "notes": notes}
    _assert_not_required(session_id, projects_base)
    for label, base in (("file-history", file_history_base), ("session-env", session_env_base)):
        if os.path.lexists(base) and not _is_plain_dir(base):
            notes.append(f"{label} not checked: {base} is a symlink or not a directory")

    deleted: list[dict] = []
    skipped: list[dict] = []
    errors: list[dict] = []
    for kind in ALL_KINDS:
        for path, root in _artifact_paths(
            kind,
            session_id,
            projects_base=projects_base,
            file_history_base=file_history_base,
            session_env_base=session_env_base,
            scratch_root=scratch_root,
        ):
            if not os.path.lexists(path):
                continue
            is_scratchpad = kind == "scratchpad"
            if is_scratchpad and (reason := _other_config_dir_reason(session_id)):
                skipped.append({"kind": kind, "path": path, "reason": reason})
                continue
            try:
                outcome, detail = _remove_if_stale(
                    path,
                    root,
                    session_id,
                    projects_base,
                    grace_hours,
                    now,
                    scratchpad=is_scratchpad,
                )
            except (OSError, ValueError) as err:
                errors.append({"kind": kind, "path": path, "error": _removal_error(err)})
                continue
            if outcome == "deleted":
                deleted.append({"kind": kind, "path": path, "freed_bytes": detail})
            else:
                skipped.append({"kind": kind, "path": path, "reason": detail})
    return {"deleted": deleted, "skipped": skipped, "errors": errors, "notes": notes}
