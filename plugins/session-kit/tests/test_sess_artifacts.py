import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest
import sess_artifacts
from sess_artifacts import (
    delete_orphan_artifact,
    delete_session_artifacts,
    find_orphan_artifacts,
    is_session_uuid,
    validate_grace_hours,
)
from session_store import delete_session

ORPHAN = "11111111-1111-4111-8111-111111111111"
LIVE_TRANSCRIPT = "22222222-2222-4222-8222-222222222222"
CURRENT = "33333333-3333-4333-8333-333333333333"
FRESH = "44444444-4444-4444-8444-444444444444"
PROJ = "-home-me-proj"
DAY = 24 * 3600
SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "session_store.py"
POSIX = hasattr(os, "getuid")
# Read once behind a platform check that type checkers understand (os.getuid is POSIX-only).
if sys.platform == "win32":
    UID = EUID = -1
else:
    UID, EUID = os.getuid(), os.geteuid()


def _symlink(target: Path, link: Path) -> None:
    """Create a directory symlink, or skip the test where that is not permitted (Windows)."""
    try:
        os.symlink(target, link, target_is_directory=True)
    except (OSError, NotImplementedError) as err:
        pytest.skip(f"symlinks unavailable: {err}")


def _age(path: Path, seconds_ago: float) -> None:
    """Set the mtime of a whole tree (symlinks left as they are) to `seconds_ago`."""
    ts = time.time() - seconds_ago
    for dirpath, dirnames, filenames in os.walk(path):
        for name in dirnames + filenames:
            entry = os.path.join(dirpath, name)
            if not os.path.islink(entry):
                os.utime(entry, (ts, ts))
            elif os.utime in os.supports_follow_symlinks:
                os.utime(entry, (ts, ts), follow_symlinks=False)
            else:
                pytest.skip("cannot set a symlink's own mtime on this platform")
    os.utime(path, (ts, ts))


def _artifact(parent: Path, session_id: str, seconds_ago: float = 3 * DAY) -> Path:
    d = parent / session_id
    (d / "subagents").mkdir(parents=True)
    (d / "subagents" / "agent-1.jsonl").write_text("x" * 10, encoding="utf-8")
    _age(d, seconds_ago)
    return d


@pytest.fixture(autouse=True)
def _no_current_session(monkeypatch):
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)


@pytest.fixture
def tree(tmp_path):
    projects = tmp_path / "projects"
    proj = projects / PROJ
    proj.mkdir(parents=True)
    (proj / f"{LIVE_TRANSCRIPT}.jsonl").write_text('{"type":"system"}\n', encoding="utf-8")
    (proj / "memory").mkdir()
    scratch = tmp_path / "tmp" / "claude-1000"
    (scratch / PROJ).mkdir(parents=True)
    os.chmod(scratch, 0o700)
    os.chmod(scratch / PROJ, 0o700)
    fh = tmp_path / "file-history"
    env = tmp_path / "session-env"
    fh.mkdir()
    env.mkdir()
    return {"projects": projects, "proj": proj, "scratch": scratch, "fh": fh, "env": env}


def _scan(tree, **kw):
    return find_orphan_artifacts(str(tree["projects"]), **kw)


def _delete(tree, kind, sid, project=PROJ, **kw):
    return delete_orphan_artifact(kind, sid, project, str(tree["projects"]), **kw)


def _cascade(tree, sid, **kw):
    return delete_session_artifacts(
        sid, str(tree["projects"]), str(tree["fh"]), str(tree["env"]), str(tree["scratch"]), **kw
    )


class TestIsSessionUuid:
    def test_accepts_lowercase_uuid(self):
        assert is_session_uuid(ORPHAN)

    @pytest.mark.parametrize(
        "value", ["memory", "..", "ABCDEF00-1111-4111-8111-111111111111", ORPHAN + "x", "a/b"]
    )
    def test_rejects_other_names(self, value):
        assert not is_session_uuid(value)


class TestIsWithin:
    def test_ignores_case_where_the_platform_does(self, tmp_path, monkeypatch):
        # PR #1064 scripts review: Windows paths can differ in case only.
        root, path = str(tmp_path / "Root"), str(tmp_path / "root" / "x")
        monkeypatch.setattr(os.path, "normcase", str.lower)
        assert sess_artifacts._is_within(path, root)
        assert not sess_artifacts._is_within(path + "/.." * 2, root)


class TestWindowsScratchRoot:
    """Issue #1056: Windows has no os.getuid; simulated here so it runs on every platform."""

    @pytest.fixture
    def windows(self, monkeypatch):
        monkeypatch.delattr(sess_artifacts.os, "getuid", raising=False)

    @pytest.mark.parametrize("value", ["set", "", None])
    def test_scratch_root_is_temp_claude(self, windows, tmp_path, monkeypatch, value):
        monkeypatch.setattr(sess_artifacts.tempfile, "gettempdir", lambda: str(tmp_path / "t"))
        expected = str(tmp_path / "t")
        if value is None:
            monkeypatch.delenv("CLAUDE_CODE_TMPDIR", raising=False)
        elif value == "":
            monkeypatch.setenv("CLAUDE_CODE_TMPDIR", "")
        else:
            monkeypatch.setenv("CLAUDE_CODE_TMPDIR", str(tmp_path / "own"))
            expected = str(tmp_path / "own")
        assert sess_artifacts.default_scratch_root() == os.path.join(expected, "claude")

    def test_relative_claude_code_tmpdir_is_refused(self, windows, monkeypatch):
        monkeypatch.setenv("CLAUDE_CODE_TMPDIR", "tmp")
        with pytest.raises(ValueError, match="not an absolute path"):
            sess_artifacts.default_scratch_root()

    def test_private_only_inside_the_user_profile(self, windows, tmp_path, monkeypatch):
        profile, outside = tmp_path / "profile", tmp_path / "shared"
        inside = profile / "AppData" / "Local" / "Temp" / "claude"
        inside.mkdir(parents=True)
        outside.mkdir()
        monkeypatch.setenv("USERPROFILE", str(profile))
        assert sess_artifacts._is_private_dir(str(inside))
        assert not sess_artifacts._is_private_dir(str(outside))
        assert not sess_artifacts._is_private_dir(str(profile))  # the profile itself
        assert not sess_artifacts._is_private_dir(str(tmp_path))  # a parent of it
        monkeypatch.setenv("USERPROFILE", "relative")
        assert not sess_artifacts._is_private_dir(str(inside))

    def test_shallow_profile_is_refused(self, windows, tmp_path, monkeypatch):
        # Security review (issue #1056): a profile like C:\Users or a drive root also holds
        # other users' folders, so nothing under it counts as private.
        inside = tmp_path / "claude"
        inside.mkdir()
        shallow = os.path.join(tmp_path.anchor, tmp_path.parts[1])
        for profile in (tmp_path.anchor, shallow):
            monkeypatch.setenv("USERPROFILE", profile)
            assert not sess_artifacts._is_private_dir(str(inside))
        monkeypatch.setenv("USERPROFILE", str(tmp_path))
        assert sess_artifacts._is_private_dir(str(inside))

    def test_linked_root_into_the_profile_is_refused(self, windows, tmp_path, monkeypatch):
        profile = tmp_path / "profile"
        real = profile / "claude"
        real.mkdir(parents=True)
        link = tmp_path / "claude-link"
        _symlink(real, link)
        monkeypatch.setenv("USERPROFILE", str(profile))
        assert not sess_artifacts._is_private_dir(str(link))

    def test_root_outside_the_profile_keeps_the_scratchpad(
        self, windows, tree, tmp_path, monkeypatch
    ):
        d = _artifact(tree["scratch"] / PROJ, ORPHAN)
        monkeypatch.setenv("USERPROFILE", str(tmp_path / "profile"))
        result = _cascade(tree, ORPHAN)
        assert d.exists()
        assert not any(e["kind"] == "scratchpad" for e in result["deleted"])
        assert "outside this user's profile" in result["notes"][0]

    def test_root_inside_the_profile_removes_the_scratchpad(
        self, windows, tree, tmp_path, monkeypatch
    ):
        d = _artifact(tree["scratch"] / PROJ, ORPHAN)
        monkeypatch.setenv("USERPROFILE", str(tmp_path))
        result = _cascade(tree, ORPHAN)
        assert [e["kind"] for e in result["deleted"]] == ["scratchpad"]
        assert result["notes"] == [] and not d.exists()


class TestValidateGraceHours:
    @pytest.mark.parametrize("value", [1, 1.5, 24, 1000])
    def test_accepts_at_least_one_hour(self, value):
        assert validate_grace_hours(value) == value

    @pytest.mark.parametrize(
        "value", [0, 0.5, -1, float("nan"), float("inf"), float("-inf"), 10**400, "24"]
    )
    def test_rejects_below_minimum_and_non_finite(self, value):
        with pytest.raises(ValueError):
            validate_grace_hours(value)


class TestFindOrphanArtifacts:
    def test_lists_orphan_session_dir(self, tree):
        _artifact(tree["proj"], ORPHAN)
        result = _scan(tree)
        assert [(c["kind"], c["session_id"]) for c in result["candidates"]] == [
            ("session-dir", ORPHAN)
        ]
        assert result["total_size_bytes"] == 10
        assert result["candidates"][0]["file_count"] == 1

    def test_never_lists_artifacts_of_a_session_with_a_transcript(self, tree):
        _artifact(tree["proj"], LIVE_TRANSCRIPT)
        assert _scan(tree)["candidates"] == []

    def test_transcript_in_another_project_still_counts(self, tree):
        other = tree["projects"] / "-other"
        other.mkdir()
        (other / f"{ORPHAN}.jsonl").write_text("{}\n", encoding="utf-8")
        _artifact(tree["proj"], ORPHAN)
        assert _scan(tree)["candidates"] == []

    def test_skips_current_session(self, tree, monkeypatch):
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", CURRENT)
        _artifact(tree["proj"], CURRENT)
        result = _scan(tree)
        assert result["candidates"] == []
        assert result["skipped"][0]["reason"] == "current session"

    def test_skips_entries_changed_within_grace(self, tree):
        _artifact(tree["proj"], FRESH, seconds_ago=3600)
        result = _scan(tree)
        assert result["candidates"] == []
        assert result["skipped"][0]["reason"] == "changed within grace window"

    def test_a_recent_file_deep_inside_keeps_the_tree(self, tree):
        d = _artifact(tree["proj"], FRESH)
        os.utime(d / "subagents" / "agent-1.jsonl")  # touched now
        assert _scan(tree)["candidates"] == []

    def test_shorter_window_lists_older_entries(self, tree):
        _artifact(tree["proj"], FRESH, seconds_ago=2 * 3600)
        assert [c["session_id"] for c in _scan(tree, grace_hours=1)["candidates"]] == [FRESH]

    @pytest.mark.parametrize("value", [0, -1])
    def test_rejects_window_below_minimum(self, tree, value):
        with pytest.raises(ValueError):
            _scan(tree, grace_hours=value)

    def test_non_uuid_names_are_never_candidates(self, tree):
        (tree["proj"] / "not-a-session").mkdir()
        result = _scan(tree)
        assert result["candidates"] == []
        reasons = {s["path"]: s["reason"] for s in result["skipped"]}
        assert reasons == {str(tree["proj"] / "not-a-session"): "not a session ID"}

    def test_symlinked_entry_is_skipped(self, tree, tmp_path):
        outside = tmp_path / "outside"
        outside.mkdir()
        _symlink(outside, tree["proj"] / ORPHAN)
        result = _scan(tree)
        assert result["candidates"] == []
        assert result["skipped"][0]["reason"] == "symlink or not a directory"

    @pytest.mark.skipif(not POSIX or EUID == 0, reason="needs a non-root POSIX user")
    def test_unreadable_subdir_counts_as_fresh(self, tree):
        d = _artifact(tree["proj"], ORPHAN)
        locked = d / "locked"
        locked.mkdir()
        _age(d, 3 * DAY)
        os.chmod(locked, 0)
        try:
            result = _scan(tree)
        finally:
            os.chmod(locked, 0o700)
        assert result["candidates"] == []
        assert result["skipped"][0]["reason"] == "could not be read fully"

    @pytest.mark.skipif(not POSIX, reason="no numeric user ID")
    @pytest.mark.parametrize("value", ["set", "", None])
    def test_scratch_root_follows_claude_code_tmpdir(self, tmp_path, monkeypatch, value):
        monkeypatch.setattr(sess_artifacts.tempfile, "gettempdir", lambda: "/system-temp")
        expected = "/system-temp"
        if value is None:
            monkeypatch.delenv("CLAUDE_CODE_TMPDIR", raising=False)
        elif value == "":
            monkeypatch.setenv("CLAUDE_CODE_TMPDIR", "")
        else:
            monkeypatch.setenv("CLAUDE_CODE_TMPDIR", str(tmp_path))
            expected = str(tmp_path)
        root = sess_artifacts.default_scratch_root()
        assert root == os.path.join(expected, f"claude-{UID}")

    @pytest.mark.skipif(not POSIX, reason="no numeric user ID")
    def test_relative_claude_code_tmpdir_is_refused(self, monkeypatch):
        monkeypatch.setenv("CLAUDE_CODE_TMPDIR", "tmp")
        with pytest.raises(ValueError, match="not an absolute path"):
            sess_artifacts.default_scratch_root()

    def test_missing_projects_base_refuses_the_scan(self, tree, tmp_path):
        # Cross-model review F3: no projects folder (a moved config dir, say) means no
        # transcripts were checked. Fail closed instead.
        with pytest.raises(ValueError, match="Projects directory"):
            find_orphan_artifacts(str(tmp_path / "nope"))

    def test_symlinked_projects_base_refuses_the_scan(self, tree, tmp_path):
        link = tmp_path / "projects-link"
        _symlink(tree["projects"], link)
        with pytest.raises(ValueError, match="Projects directory"):
            find_orphan_artifacts(str(link))

    def test_symlinked_project_folder_refuses_the_scan(self, tree, tmp_path):
        # PR #1058 security review: a symlinked project folder is never followed. Its
        # transcripts would be unknown, so the scan refuses instead of skipping it.
        elsewhere = tmp_path / "elsewhere-proj"
        elsewhere.mkdir()
        (elsewhere / f"{ORPHAN}.jsonl").write_text("{}\n", encoding="utf-8")
        _symlink(elsewhere, tree["projects"] / "-linked-proj")
        _artifact(tree["proj"], ORPHAN)
        with pytest.raises(ValueError, match="symlink or junction"):
            _scan(tree)
        with pytest.raises(ValueError, match="symlink or junction"):
            _delete(tree, "session-dir", ORPHAN)

    @pytest.mark.skipif(not POSIX or EUID == 0, reason="needs a non-root POSIX user")
    def test_projects_folder_without_search_permission_refuses(self, tree):
        # PR #1058 security review M1: read without search permission lists the names,
        # but every lstat fails. That must refuse, not skip every project.
        _artifact(tree["proj"], ORPHAN)
        os.chmod(tree["projects"], 0o400)
        try:
            with pytest.raises(ValueError, match="Cannot check project entry"):
                _scan(tree)
            with pytest.raises(ValueError, match="Cannot check project entry"):
                _delete(tree, "session-dir", ORPHAN)
        finally:
            os.chmod(tree["projects"], 0o700)

    @staticmethod
    def _swap_for_empty(proj: Path) -> None:
        """Replace a project folder with an empty one of the same name (new inode)."""
        proj.rename(proj.with_name(proj.name + "-moved"))
        proj.mkdir()

    @pytest.mark.skipif(
        not (getattr(os, "O_NOFOLLOW", 0) and os.listdir in os.supports_fd),
        reason="needs descriptor-based listing",
    )
    @pytest.mark.parametrize("which", ["projects", "proj"])
    def test_folder_swapped_before_listing_refuses(self, tree, monkeypatch, which):
        # PR #1058 Codex round 3: a projects or project folder swapped for an empty one
        # between the check and the listing must refuse, not hide its transcripts.
        (tree["proj"] / f"{ORPHAN}.jsonl").write_text("{}\n", encoding="utf-8")
        _artifact(tree["proj"], ORPHAN)
        real_open = os.open
        target = str(tree[which])

        def swapping_open(path, *args, **kwargs):
            if path == target:
                self._swap_for_empty(tree[which])
            return real_open(path, *args, **kwargs)

        monkeypatch.setattr(sess_artifacts.os, "open", swapping_open)
        with pytest.raises(ValueError, match="changed after it was checked"):
            _scan(tree)

    @pytest.mark.parametrize("which", ["projects", "proj"])
    def test_folder_swapped_during_path_listing_refuses(self, tree, monkeypatch, which):
        # The Windows-style fallback (no descriptor listing) checks the folder again after
        # listing it by path.
        (tree["proj"] / f"{ORPHAN}.jsonl").write_text("{}\n", encoding="utf-8")
        _artifact(tree["proj"], ORPHAN)
        monkeypatch.setattr(sess_artifacts.os, "supports_fd", set())
        real_listdir = os.listdir
        target = str(tree[which])

        def swapping_listdir(path="."):
            names = real_listdir(path)
            if path == target:
                self._swap_for_empty(tree[which])
            return names

        monkeypatch.setattr(sess_artifacts.os, "listdir", swapping_listdir)
        with pytest.raises(ValueError, match="changed after it was checked"):
            _scan(tree)

    def test_other_config_dir_refuses(self, tree, tmp_path, monkeypatch):
        # PR #1058 security review M2: every config dir shares the scratch root.
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "other-profile"))
        _artifact(tree["proj"], ORPHAN)
        with pytest.raises(ValueError, match="CLAUDE_CONFIG_DIR"):
            _scan(tree)
        with pytest.raises(ValueError, match="CLAUDE_CONFIG_DIR"):
            _cascade(tree, ORPHAN)

    def test_default_config_dir_is_accepted(self, tree, monkeypatch):
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(sess_artifacts.CLAUDE_HOME))
        _artifact(tree["proj"], ORPHAN)
        assert [c["session_id"] for c in _scan(tree)["candidates"]] == [ORPHAN]

    def test_symlink_refusal_uses_the_first_lstat(self, tree, tmp_path, monkeypatch):
        # Security re-review m1: the entry's first lstat decides, so a second check that
        # disagrees (the entry changed in between) cannot turn a link into a skip.
        elsewhere = tmp_path / "elsewhere-proj"
        elsewhere.mkdir()
        _symlink(elsewhere, tree["projects"] / "-linked-proj")
        monkeypatch.setattr(sess_artifacts, "_is_link", lambda _path: False)
        with pytest.raises(ValueError, match="symlink or junction"):
            _scan(tree)

    def test_plain_file_in_projects_folder_is_ignored(self, tree):
        (tree["projects"] / "notes.txt").write_text("x", encoding="utf-8")
        _artifact(tree["proj"], ORPHAN)
        assert [c["session_id"] for c in _scan(tree)["candidates"]] == [ORPHAN]

    @pytest.mark.skipif(not POSIX or EUID == 0, reason="needs a non-root POSIX user")
    @pytest.mark.parametrize("which", ["projects", "proj"])
    def test_unreadable_projects_dir_refuses_with_a_clean_error(self, tree, which):
        # PR #1058 CI review: an unlistable projects base or project dir raised a bare
        # OSError, which the CLI does not catch; it must be the same ValueError refusal.
        _artifact(tree["proj"], ORPHAN)
        os.chmod(tree[which], 0o300)
        try:
            with pytest.raises(ValueError, match="Cannot list project"):
                _scan(tree)
        finally:
            os.chmod(tree[which], 0o700)

    def test_candidates_name_their_project(self, tree):
        _artifact(tree["proj"], ORPHAN)
        assert _scan(tree)["candidates"][0]["project"] == PROJ

    def test_does_not_scan_session_env_or_file_history(self, tree):
        # D2: these are left to Claude Code's own age-based sweep.
        _artifact(tree["fh"], ORPHAN)
        _artifact(tree["env"], ORPHAN)
        assert _scan(tree)["candidates"] == []

    def test_scratchpad_of_another_config_dir_is_never_offered(self, tree, tmp_path):
        # Issue #1061: every config dir shares the scratch root, so a session known only
        # to another one looks orphaned here. Nothing shows whose it is, so it stays.
        other = tmp_path / "other-config" / "projects" / PROJ
        other.mkdir(parents=True)
        (other / f"{ORPHAN}.jsonl").write_text("{}\n", encoding="utf-8")
        d = _artifact(tree["scratch"] / PROJ, ORPHAN)
        result = _scan(tree)
        assert result["candidates"] == [] and result["skipped"] == []
        with pytest.raises(ValueError, match="Invalid artifact kind: scratchpad"):
            _delete(tree, "scratchpad", ORPHAN)
        assert d.exists()


class TestDeleteOrphanArtifact:
    def test_deletes_orphan_session_dir(self, tree):
        d = _artifact(tree["proj"], ORPHAN)
        result = _delete(tree, "session-dir", ORPHAN)
        assert result["paths"] == [str(d)] and result["freed_bytes"] == 10
        assert result["skipped"] == [] and result["errors"] == []
        assert not d.exists()

    def test_refuses_session_with_transcript(self, tree):
        d = _artifact(tree["proj"], LIVE_TRANSCRIPT)
        with pytest.raises(ValueError, match="transcript"):
            _delete(tree, "session-dir", LIVE_TRANSCRIPT)
        assert d.exists()

    def test_refuses_current_session(self, tree, monkeypatch):
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", CURRENT)
        d = _artifact(tree["proj"], CURRENT)
        with pytest.raises(ValueError, match="current session"):
            _delete(tree, "session-dir", CURRENT)
        assert d.exists()

    def test_keeps_target_inside_grace(self, tree):
        d = _artifact(tree["proj"], FRESH, seconds_ago=60)
        result = _delete(tree, "session-dir", FRESH)
        assert result["deleted"] is False
        assert result["skipped"] == [{"path": str(d), "reason": "changed within grace window"}]
        assert d.exists()

    def test_rejects_window_below_minimum(self, tree):
        d = _artifact(tree["proj"], ORPHAN)
        with pytest.raises(ValueError):
            _delete(tree, "session-dir", ORPHAN, grace_hours=0)
        assert d.exists()

    @pytest.mark.parametrize("kind", ["scratchpad", "file-history", "session-env", "../x", ""])
    def test_rejects_unscanned_kinds(self, tree, kind):
        with pytest.raises(ValueError, match="kind"):
            _delete(tree, kind, ORPHAN)

    @pytest.mark.parametrize("sid", ["..", "../../etc", "memory", ORPHAN + "/.."])
    def test_rejects_non_uuid_ids(self, tree, sid):
        with pytest.raises(ValueError, match="Invalid session ID"):
            _delete(tree, "session-dir", sid)

    def test_symlinked_artifact_is_skipped_and_target_kept(self, tree, tmp_path):
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "keep").write_text("k", encoding="utf-8")
        _symlink(outside, tree["proj"] / ORPHAN)
        result = _delete(tree, "session-dir", ORPHAN)
        assert result["skipped"][0]["reason"] == "symlink or not a directory"
        assert (outside / "keep").exists()

    def test_removes_only_the_approved_project(self, tree):
        # Cross-model review F2: the same ID in another project was never shown or
        # approved, so it stays, even once it is stale.
        approved = _artifact(tree["proj"], ORPHAN)
        other = _artifact(tree["projects"] / "-other", ORPHAN)
        result = _delete(tree, "session-dir", ORPHAN, project=PROJ)
        assert result["paths"] == [str(approved)]
        assert not approved.exists() and other.exists()

    @pytest.mark.parametrize("project", ["-nope", "..", "../" + PROJ, ""])
    def test_unknown_project_matches_nothing(self, tree, project):
        d = _artifact(tree["proj"], ORPHAN)
        with pytest.raises(ValueError, match="No session-dir artifact"):
            _delete(tree, "session-dir", ORPHAN, project=project)
        assert d.exists()

    def test_symlink_inside_tree_is_removed_not_followed(self, tree, tmp_path):
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "keep").write_text("k", encoding="utf-8")
        d = _artifact(tree["proj"], ORPHAN)
        _symlink(outside, d / "link")
        _age(d, 3 * DAY)
        _delete(tree, "session-dir", ORPHAN)
        assert not d.exists() and (outside / "keep").exists()

    def test_transcript_appearing_before_removal_stops_it(self, tree, monkeypatch):
        d = _artifact(tree["proj"], ORPHAN)
        real = sess_artifacts._transcript_ids
        calls = {"n": 0}

        def _late_transcript(base):
            calls["n"] += 1
            return real(base) | ({ORPHAN} if calls["n"] > 1 else set())

        monkeypatch.setattr(sess_artifacts, "_transcript_ids", _late_transcript)
        result = _delete(tree, "session-dir", ORPHAN)
        assert "transcript" in result["errors"][0]["error"]
        assert d.exists()

    def test_failed_removal_is_reported_not_raised(self, tree, monkeypatch):
        _artifact(tree["proj"], ORPHAN)

        def _boom(*_a, **_k):
            raise OSError("read-only file")

        monkeypatch.setattr(sess_artifacts.shutil, "rmtree", _boom)
        result = _delete(tree, "session-dir", ORPHAN)
        assert result["deleted"] is False
        assert "read-only file" in result["errors"][0]["error"]

    def test_missing_artifact_is_an_error(self, tree):
        with pytest.raises(ValueError, match="No session-dir artifact"):
            _delete(tree, "session-dir", ORPHAN)

    def test_write_during_transcript_check_keeps_the_tree(self, tree, monkeypatch):
        # CodeRabbit (PR #1058): the grace window is checked again after the transcript check.
        d = _artifact(tree["proj"], ORPHAN)
        real = sess_artifacts._assert_not_required
        calls = {"n": 0}

        def _write_during_check(sid, base):
            calls["n"] += 1
            real(sid, base)
            if calls["n"] > 1:  # the check inside the removal, not the one up front
                (d / "subagents" / "new.jsonl").write_text("y", encoding="utf-8")

        monkeypatch.setattr(sess_artifacts, "_assert_not_required", _write_during_check)
        result = _delete(tree, "session-dir", ORPHAN)
        assert calls["n"] == 2
        assert d.exists()
        assert result["skipped"][0]["reason"] == "changed within grace window"

    def test_parent_swapped_during_transcript_check_is_refused(self, tree, tmp_path, monkeypatch):
        # Codex delta review (PR #1058): a project folder replaced by a link after the first
        # containment check must not lead the removal to a same-named folder elsewhere.
        _artifact(tree["proj"], ORPHAN)
        elsewhere = tmp_path / "elsewhere"
        target = _artifact(elsewhere, ORPHAN)
        real = sess_artifacts._assert_not_required
        calls = {"n": 0}

        def _swap_parent(sid, base):
            calls["n"] += 1
            real(sid, base)
            if calls["n"] == 2:  # the check inside the removal
                tree["proj"].rename(tmp_path / "moved-proj")
                _symlink(elsewhere, tree["proj"])

        monkeypatch.setattr(sess_artifacts, "_assert_not_required", _swap_parent)
        # The project entry is now a link, so the transcript check inside the removal would
        # refuse on its own; patch it out to reach the identity check this test is about.
        monkeypatch.setattr(sess_artifacts, "_transcript_ids", lambda _base: set())
        result = _delete(tree, "session-dir", ORPHAN)
        assert calls["n"] == 2
        assert "changed" in result["errors"][0]["error"]
        assert target.exists() and (target / "subagents" / "agent-1.jsonl").exists()

    @pytest.mark.skipif(
        not getattr(os, "O_NOFOLLOW", 0), reason="no descriptor-pinned removal (Windows)"
    )
    def test_ancestor_swapped_after_last_check_is_refused(self, tree, tmp_path, monkeypatch):
        # Codex delta review (PR #1058): a folder above the parent swapped after the last
        # path check must not redirect the removal; it goes through the pinned parent.
        _artifact(tree["proj"], ORPHAN)
        elsewhere = tmp_path / "elsewhere-projects"
        target = _artifact(elsewhere / PROJ, ORPHAN)
        real = sess_artifacts._unchanged

        def _swap_after_check(*args):
            ok = real(*args)
            tree["projects"].rename(tmp_path / "moved-projects")
            _symlink(elsewhere, tree["projects"])
            return ok

        monkeypatch.setattr(sess_artifacts, "_unchanged", _swap_after_check)
        result = _delete(tree, "session-dir", ORPHAN)
        assert "parent changed" in result["errors"][0]["error"]
        assert target.exists() and (target / "subagents" / "agent-1.jsonl").exists()
        assert (tmp_path / "moved-projects" / PROJ / ORPHAN / "subagents").exists()


class TestTreeStats:
    def test_linked_dirs_are_pruned(self, tmp_path, monkeypatch):
        # CodeRabbit (PR #1058): os.walk(followlinks=False) can descend into a Windows
        # junction; a linked dir's contents must not count toward size or freshness.
        root = tmp_path / "artifact"
        (root / "junction").mkdir(parents=True)
        (root / "junction" / "outside.txt").write_text("x" * 100, encoding="utf-8")
        (root / "own.txt").write_text("y" * 10, encoding="utf-8")
        junction = str(root / "junction")
        real = sess_artifacts._is_link
        monkeypatch.setattr(sess_artifacts, "_is_link", lambda p: p == junction or real(p))
        size, files, _newest = sess_artifacts._tree_stats(str(root))
        assert (size, files) == (10, 1)


class TestDeleteSessionArtifacts:
    def test_removes_all_four_kinds(self, tree):
        paths = [
            _artifact(tree["proj"], ORPHAN),
            _artifact(tree["fh"], ORPHAN),
            _artifact(tree["env"], ORPHAN),
            _artifact(tree["scratch"] / PROJ, ORPHAN),
        ]
        result = _cascade(tree, ORPHAN)
        assert sorted(d["kind"] for d in result["deleted"]) == [
            "file-history",
            "scratchpad",
            "session-dir",
            "session-env",
        ]
        assert result["errors"] == [] and result["skipped"] == []
        assert not any(p.exists() for p in paths)

    def test_keeps_recent_leftovers_of_a_possibly_open_session(self, tree):
        # Security review M1: once the transcript is gone, the grace window is the only
        # sign that the session may still be open in another window.
        old = _artifact(tree["env"], ORPHAN)
        recent = _artifact(tree["fh"], ORPHAN, seconds_ago=300)
        result = _cascade(tree, ORPHAN)
        assert [d["kind"] for d in result["deleted"]] == ["session-env"]
        assert result["skipped"] == [
            {"kind": "file-history", "path": str(recent), "reason": "changed within grace window"}
        ]
        assert recent.exists() and not old.exists()

    def test_refuses_while_transcript_exists(self, tree):
        d = _artifact(tree["fh"], LIVE_TRANSCRIPT)
        with pytest.raises(ValueError, match="transcript"):
            _cascade(tree, LIVE_TRANSCRIPT)
        assert d.exists()

    def test_refuses_current_session(self, tree, monkeypatch):
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", CURRENT)
        d = _artifact(tree["env"], CURRENT)
        with pytest.raises(ValueError, match="current session"):
            _cascade(tree, CURRENT)
        assert d.exists()

    def test_transcript_appearing_before_removal_stops_it(self, tree, monkeypatch):
        d = _artifact(tree["env"], ORPHAN)
        real = sess_artifacts._transcript_ids
        calls = {"n": 0}

        def _late_transcript(base):
            calls["n"] += 1
            return real(base) | ({ORPHAN} if calls["n"] > 1 else set())

        monkeypatch.setattr(sess_artifacts, "_transcript_ids", _late_transcript)
        result = _cascade(tree, ORPHAN)
        assert result["deleted"] == []
        assert "transcript" in result["errors"][0]["error"]
        assert d.exists()

    def test_symlinked_artifact_is_skipped_not_followed(self, tree, tmp_path):
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "keep").write_text("k", encoding="utf-8")
        _symlink(outside, tree["env"] / ORPHAN)
        result = _cascade(tree, ORPHAN)
        assert result["skipped"][0]["kind"] == "session-env"
        assert (outside / "keep").exists()

    def test_path_outside_its_root_is_refused(self, tree, tmp_path):
        # _remove_if_stale compares the artifact with the root it came from; a path that
        # does not resolve inside that root is refused before anything is removed.
        elsewhere = _artifact(tmp_path / "elsewhere", ORPHAN)
        root = tmp_path / "root"
        root.mkdir()
        # The exact message: the later "not a direct child" refusal must not satisfy this.
        with pytest.raises(ValueError, match=r"traversal detected$"):
            sess_artifacts._remove_if_stale(
                str(elsewhere), str(root), ORPHAN, str(tree["projects"]), 24, time.time()
            )
        assert elsewhere.exists()

    @pytest.mark.parametrize("which", ["fh", "env"])
    def test_symlinked_base_is_not_followed(self, tree, tmp_path, which):
        # Cross-model review F1/C1: a file-history or session-env base that is a symlink
        # is skipped with a note, like a symlinked projects base, never followed.
        real = tmp_path / "real-base"
        target = _artifact(real, ORPHAN)
        link = tmp_path / "linked-base"
        _symlink(real, link)
        bases = {"fh": str(tree["fh"]), "env": str(tree["env"])}
        bases[which] = str(link)
        result = delete_session_artifacts(
            ORPHAN, str(tree["projects"]), bases["fh"], bases["env"], str(tree["scratch"])
        )
        assert result["deleted"] == [] and target.exists()
        assert result["errors"] == []  # never entered, not refused by a later check
        label = "file-history" if which == "fh" else "session-env"
        assert any(n.startswith(f"{label} not checked") for n in result["notes"])

    def test_non_uuid_id_touches_nothing(self, tree):
        memory = tree["proj"] / "memory"
        (tree["fh"] / "memory").mkdir()
        result = _cascade(tree, "memory")
        assert result["deleted"] == [] and "not a session UUID" in result["notes"][-1]
        assert memory.exists() and (tree["fh"] / "memory").exists()

    def test_symlinked_scratch_project_dir_is_not_entered(self, tree, tmp_path):
        target = tmp_path / "elsewhere"
        d = _artifact(target, ORPHAN)
        _symlink(target, tree["scratch"] / "-linked-proj")
        result = _cascade(tree, ORPHAN)
        assert result["deleted"] == [] and d.exists()
        assert "-linked-proj is a symlink" in result["notes"][0]

    def test_symlinked_scratch_root_is_refused(self, tree, tmp_path):
        real = tmp_path / "real-scratch"
        d = _artifact(real / PROJ, ORPHAN)
        link = tmp_path / "claude-link"
        _symlink(real, link)
        result = _cascade({**tree, "scratch": link}, ORPHAN)
        assert result["deleted"] == [] and d.exists()
        assert "scratchpad not checked" in result["notes"][0]

    @pytest.mark.skipif(not POSIX, reason="POSIX permission bits")
    def test_scratch_dirs_writable_by_others_are_refused(self, tree):
        d = _artifact(tree["scratch"] / PROJ, ORPHAN)
        os.chmod(tree["scratch"] / PROJ, 0o777)
        (tree["scratch"] / "a-file").write_text("x", encoding="utf-8")  # never noted
        result = _cascade(tree, ORPHAN)
        assert result["deleted"] == [] and d.exists()
        assert len(result["notes"]) == 1
        assert f"folder not checked: {tree['scratch'] / PROJ} " in result["notes"][0]
        os.chmod(tree["scratch"] / PROJ, 0o700)
        os.chmod(tree["scratch"], 0o775)
        result = _cascade(tree, ORPHAN)
        assert result["deleted"] == [] and d.exists()
        assert "writable by others" in result["notes"][0]

    def test_missing_scratch_root_is_fine(self, tree, tmp_path):
        result = _cascade({**tree, "scratch": tmp_path / "nope"}, ORPHAN)
        assert result["deleted"] == [] and result["errors"] == []
        assert "does not exist" in result["notes"][0]

    def test_no_scratch_root_is_noted(self, tree):
        result = delete_session_artifacts(
            ORPHAN, str(tree["projects"]), str(tree["fh"]), str(tree["env"]), None
        )
        assert "no scratch root was given" in result["notes"][0]

    def test_rejects_traversal_id(self, tree):
        result = _cascade(tree, "..")
        assert result["deleted"] == [] and "not a session UUID" in result["notes"][-1]

    @pytest.mark.skipif(not POSIX or EUID == 0, reason="needs a non-root POSIX user")
    @pytest.mark.parametrize("command", ["cascade", "single"])
    def test_interrupted_removal_says_it_may_be_partial(self, tree, command):
        # Correctness review (PR #1058): a read-only subfolder stops the removal midway.
        d = _artifact(tree["proj"], ORPHAN)
        locked = d / "locked"
        locked.mkdir()
        (locked / "f").write_text("x", encoding="utf-8")
        _age(d, 3 * DAY)
        os.chmod(locked, 0o500)
        try:
            if command == "cascade":
                result = _cascade(tree, ORPHAN)
            else:
                result = _delete(tree, "session-dir", ORPHAN)
        finally:
            os.chmod(locked, 0o700)
        assert not result["deleted"] and (locked / "f").exists()
        assert "may already be removed" in result["errors"][0]["error"]


class TestDeleteSessionCascade:
    def _session(self, tree, seconds_ago=3 * DAY):
        (tree["proj"] / f"{ORPHAN}.jsonl").write_text('{"type":"system"}\n', encoding="utf-8")
        return [
            _artifact(tree["proj"], ORPHAN, seconds_ago),
            _artifact(tree["fh"], ORPHAN, seconds_ago),
            _artifact(tree["env"], ORPHAN, seconds_ago),
            _artifact(tree["scratch"] / PROJ, ORPHAN, seconds_ago),
        ]

    def _delete(self, tree, tmp_path, **kw):
        return delete_session(
            ORPHAN,
            projects_base=str(tree["projects"]),
            tasks_base=str(tmp_path / "tasks"),
            file_history_base=str(tree["fh"]),
            session_env_base=str(tree["env"]),
            scratch_root=str(tree["scratch"]),
            **kw,
        )

    def test_without_flag_keeps_artifacts_and_output_shape(self, tree, tmp_path):
        paths = self._session(tree)
        result = self._delete(tree, tmp_path)
        assert "artifactsDeleted" not in result
        assert all(p.exists() for p in paths)

    def test_with_flag_removes_every_artifact(self, tree, tmp_path):
        paths = self._session(tree)
        result = self._delete(tree, tmp_path, delete_artifacts=True)
        assert len(result["artifactsDeleted"]) == 4
        assert result["artifactErrors"] == [] and result["artifactsSkipped"] == []
        assert not any(p.exists() for p in paths)
        assert not (tree["proj"] / f"{ORPHAN}.jsonl").exists()

    def test_with_flag_keeps_recent_leftovers(self, tree, tmp_path):
        paths = self._session(tree, seconds_ago=60)
        result = self._delete(tree, tmp_path, delete_artifacts=True)
        assert result["artifactsDeleted"] == [] and len(result["artifactsSkipped"]) == 4
        assert all(p.exists() for p in paths)

    def test_invalid_window_is_refused_before_anything_is_deleted(self, tree, tmp_path):
        self._session(tree)
        with pytest.raises(ValueError):
            self._delete(tree, tmp_path, delete_artifacts=True, grace_hours=0)
        assert (tree["proj"] / f"{ORPHAN}.jsonl").exists()

    @pytest.mark.parametrize("cause", ["config-dir", "linked-project", "current"])
    def test_known_refusal_comes_before_anything_is_deleted(
        self, tree, tmp_path, monkeypatch, cause
    ):
        # Issue #1061 security review: refused only after the unlink, the scratchpad could
        # never be removed, since the scan no longer lists it.
        paths = self._session(tree)
        if cause == "config-dir":
            monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "other-profile"))
        elif cause == "current":
            monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", ORPHAN)
        else:
            elsewhere = tmp_path / "elsewhere-proj"
            elsewhere.mkdir()
            _symlink(elsewhere, tree["projects"] / "-linked-proj")
        with pytest.raises(ValueError):
            self._delete(tree, tmp_path, delete_artifacts=True)
        assert (tree["proj"] / f"{ORPHAN}.jsonl").exists()
        assert all(p.exists() for p in paths)

    @pytest.mark.parametrize("where", [".claude-work", "claude-work", ".config/claude"])
    def test_scratchpad_kept_while_a_copied_config_dir_has_the_session(
        self, tree, tmp_path, monkeypatch, where
    ):
        home = tmp_path / "home"
        monkeypatch.setattr(sess_artifacts, "CLAUDE_HOME", home / ".claude")
        copy = home / where / "projects" / "-other-proj" / f"{ORPHAN}.jsonl"
        copy.parent.mkdir(parents=True)
        copy.write_text("{}\n", encoding="utf-8")
        *others, scratchpad = self._session(tree)
        result = self._delete(tree, tmp_path, delete_artifacts=True)
        assert scratchpad.exists() and not any(p.exists() for p in others)
        assert [s["kind"] for s in result["artifactsSkipped"]] == ["scratchpad"]
        assert str(copy) in result["artifactsSkipped"][0]["reason"]

    def test_copied_transcript_appearing_during_the_listing_keeps_the_scratchpad(
        self, tree, tmp_path, monkeypatch
    ):
        # PR #1064 review: the transcript listing can take a while, so a copy that appears
        # during it must still be seen before the removal.
        home = tmp_path / "home"
        monkeypatch.setattr(sess_artifacts, "CLAUDE_HOME", home / ".claude")
        scratchpad = _artifact(tree["scratch"] / PROJ, ORPHAN)
        copy = home / ".claude-work" / "projects" / "-other-proj" / f"{ORPHAN}.jsonl"
        real = sess_artifacts._assert_not_required
        calls = []

        def _copy_appears(*args):
            real(*args)
            calls.append(args)
            if len(calls) == 2:  # 1: up front, 2: right before the scratchpad's removal
                copy.parent.mkdir(parents=True)
                copy.write_text("{}\n", encoding="utf-8")

        monkeypatch.setattr(sess_artifacts, "_assert_not_required", _copy_appears)
        result = _cascade(tree, ORPHAN)
        assert copy.exists() and scratchpad.exists()
        assert result["deleted"] == [] and result["errors"] == []
        assert [s["kind"] for s in result["skipped"]] == ["scratchpad"]
        assert str(copy) in result["skipped"][0]["reason"]

    @pytest.mark.parametrize("cause", ["config-dir", "current"])
    def test_known_refusal_also_covers_a_non_uuid_id(self, tree, tmp_path, monkeypatch, cause):
        # PR #1064 review: such an ID has no leftovers to remove, but the documented refusal
        # ("deletes nothing") has to hold for it too.
        transcript = tree["proj"] / "my-session.jsonl"
        transcript.write_text("{}\n", encoding="utf-8")
        if cause == "config-dir":
            monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "other-profile"))
        else:
            monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "my-session")
        with pytest.raises(ValueError):
            delete_session(
                "my-session",
                projects_base=str(tree["projects"]),
                tasks_base=str(tmp_path / "tasks"),
                delete_artifacts=True,
            )
        assert transcript.exists()

    def test_own_config_dir_does_not_keep_the_scratchpad(self, tree, tmp_path, monkeypatch):
        # ~/.claude itself, also through a symlink beside it, is not "another" config dir.
        home = tmp_path / "home"
        own = home / ".claude" / "projects" / "-other-proj"
        own.mkdir(parents=True)
        (own / f"{ORPHAN}.jsonl").write_text("{}\n", encoding="utf-8")
        _symlink(home / ".claude", home / ".claude-link")
        monkeypatch.setattr(sess_artifacts, "CLAUDE_HOME", home / ".claude")
        assert sess_artifacts._transcript_in_other_config_dir(ORPHAN) is None

    def test_config_dir_linked_into_the_own_one_keeps_the_scratchpad(
        self, tree, tmp_path, monkeypatch
    ):
        # PR #1064 security review: only ~/.claude/projects is read as our own, so a config
        # dir stored elsewhere below ~/.claude is another one.
        home = tmp_path / "home"
        copy = home / ".claude" / "profiles" / "work" / "projects" / "-other-proj"
        copy.mkdir(parents=True)
        (copy / f"{ORPHAN}.jsonl").write_text("{}\n", encoding="utf-8")
        _symlink(home / ".claude" / "profiles" / "work", home / ".claude-work")
        monkeypatch.setattr(sess_artifacts, "CLAUDE_HOME", home / ".claude")
        *_others, scratchpad = self._session(tree)
        result = self._delete(tree, tmp_path, delete_artifacts=True)
        assert scratchpad.exists()
        assert [s["kind"] for s in result["artifactsSkipped"]] == ["scratchpad"]
        assert ".claude-work" in result["artifactsSkipped"][0]["reason"]

    def test_id_that_differs_only_in_case_is_refused(self, tree):
        # PR #1064 security review: a case-insensitive filesystem finds the file under another
        # spelling, which would get past the current-session check.
        with pytest.raises(ValueError, match="exactly"):
            sess_artifacts.assert_artifacts_removable("MY-SESSION", str(tree["projects"]))
        (tree["proj"] / "my-session.jsonl").write_text("{}\n", encoding="utf-8")
        sess_artifacts.assert_artifacts_removable("my-session", str(tree["projects"]))
        with pytest.raises(ValueError, match="exactly"):
            sess_artifacts.assert_artifacts_removable("MY-SESSION", str(tree["projects"]))

    def test_another_sessions_scratchpad_is_left_alone(self, tree, tmp_path):
        self._session(tree)
        other = _artifact(tree["scratch"] / PROJ, FRESH)
        self._delete(tree, tmp_path, delete_artifacts=True)
        assert other.exists()

    def test_artifact_failure_is_reported_not_raised(self, tree, tmp_path, monkeypatch):
        self._session(tree)

        def _boom(*_a, **_k):
            raise OSError("permission denied")

        monkeypatch.setattr("session_store.delete_session_artifacts", _boom)
        result = self._delete(tree, tmp_path, delete_artifacts=True)
        assert result["deleted"] is True
        assert "permission denied" in result["artifactErrors"][0]["error"]


class TestCli:
    def _run(self, *args, home):
        # Hermetic: a fake home (HOME on POSIX, USERPROFILE on Windows) and a fake temp dir,
        # so the CLI never reads or touches the real ~/.claude or temp scratchpads.
        temp = home / "tmp"
        temp.mkdir(exist_ok=True)
        env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
        env.update({"TMPDIR": str(temp), "TEMP": str(temp), "TMP": str(temp)})
        env.pop("CLAUDE_CODE_SESSION_ID", None)
        env.pop("CLAUDE_CODE_TMPDIR", None)
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def test_orphan_artifacts_prints_json(self, tmp_path):
        proj = tmp_path / ".claude" / "projects" / PROJ
        _artifact(proj, ORPHAN)
        out = self._run("orphan-artifacts", home=tmp_path)
        assert out.returncode == 0, out.stderr
        data = json.loads(out.stdout)
        assert [c["session_id"] for c in data["candidates"]] == [ORPHAN]
        assert data["grace_hours"] == 24

    @pytest.mark.parametrize("value", ["abc", "-1", "0", "0.5", "nan", "inf", "1e999"])
    def test_invalid_grace_hours_is_an_error(self, tmp_path, value):
        out = self._run("orphan-artifacts", "--grace-hours", value, home=tmp_path)
        assert out.returncode == 2
        assert "grace-hours" in out.stderr

    def test_delete_session_rejects_invalid_window_first(self, tmp_path):
        proj = tmp_path / ".claude" / "projects" / PROJ
        proj.mkdir(parents=True)
        transcript = proj / f"{ORPHAN}.jsonl"
        transcript.write_text("{}\n", encoding="utf-8")
        out = self._run(
            "delete-session", ORPHAN, "--delete-artifacts", "--grace-hours", "0", home=tmp_path
        )
        assert out.returncode == 2 and transcript.exists()

    def test_delete_session_ignores_grace_hours_without_the_flag(self, tmp_path):
        # Cross-model review C2: --grace-hours only matters with --delete-artifacts.
        proj = tmp_path / ".claude" / "projects" / PROJ
        proj.mkdir(parents=True)
        transcript = proj / f"{ORPHAN}.jsonl"
        transcript.write_text("{}\n", encoding="utf-8")
        out = self._run("delete-session", ORPHAN, "--grace-hours", "0", home=tmp_path)
        assert out.returncode == 0, out.stderr
        assert not transcript.exists()

    def test_orphan_artifacts_without_projects_folder_is_refused(self, tmp_path):
        out = self._run("orphan-artifacts", home=tmp_path)
        assert out.returncode == 2
        assert "Projects directory" in out.stderr

    def test_delete_artifact_ignores_projects_base_override(self, tmp_path):
        # A caller-chosen --projects-base must never become the deletion root. The fake
        # home also holds the same artifact, so the call has a real target to compare.
        chosen = tmp_path / "chosen"
        chosen_dir = _artifact(chosen / PROJ, ORPHAN)
        home_dir = _artifact(tmp_path / ".claude" / "projects" / PROJ, ORPHAN)
        out = self._run(
            "delete-artifact",
            "session-dir",
            ORPHAN,
            "--project",
            PROJ,
            "--projects-base",
            str(chosen),
            home=tmp_path,
        )
        assert out.returncode == 0, out.stderr
        assert json.loads(out.stdout)["paths"] == [str(home_dir)]
        assert chosen_dir.exists() and not home_dir.exists()

    @pytest.mark.parametrize(
        "args",
        [
            ("orphan-artifacts", "--grace-hours"),
            ("delete-session", ORPHAN, "--delete-artifacts", "--grace-hours"),
            ("delete-artifact", "session-dir", ORPHAN, "--project", PROJ, "--grace-hours"),
        ],
    )
    def test_bare_grace_hours_is_an_error(self, tmp_path, args):
        # CodeRabbit (PR #1058): a missing value must not fall back to the default window.
        proj = tmp_path / ".claude" / "projects" / PROJ
        d = _artifact(proj, ORPHAN)
        transcript = proj / f"{ORPHAN}.jsonl"
        if args[0] == "delete-session":
            transcript.write_text("{}\n", encoding="utf-8")
        out = self._run(*args, home=tmp_path)
        assert out.returncode == 2
        assert "--grace-hours" in out.stderr
        assert d.exists()
        assert transcript.exists() == (args[0] == "delete-session")

    @pytest.mark.parametrize("window", [("--grace-hours=48",), ("--grace-hour", "48")])
    @pytest.mark.parametrize(
        "args",
        [
            ("orphan-artifacts",),
            ("delete-session", ORPHAN, "--delete-tasks", "--delete-artifacts"),
            ("delete-artifact", "session-dir", ORPHAN, "--project", PROJ),
        ],
    )
    def test_unknown_option_is_an_error(self, tmp_path, args, window):
        # Correctness review (PR #1058): a dropped window deleted after the default 24 h.
        proj = tmp_path / ".claude" / "projects" / PROJ
        d = _artifact(proj, ORPHAN)
        transcript = proj / f"{ORPHAN}.jsonl"
        if args[0] == "delete-session":
            transcript.write_text("{}", encoding="utf-8")
        out = self._run(*args, *window, home=tmp_path)
        assert out.returncode == 2 and out.stdout == ""
        assert f"Unknown argument: {window[0]}" in out.stderr
        assert d.exists()
        assert transcript.exists() == (args[0] == "delete-session")

    @pytest.mark.parametrize(
        ("extra", "message"),
        [
            (("--grace-hours", "2", "--grace-hours", "48"), "--grace-hours is given twice"),
            (("--format", "--grace-hours=48"), "--format needs a value"),
            (("--tasks-base", "--grace-hours=48"), "--tasks-base needs a value"),
        ],
    )
    @pytest.mark.parametrize(
        "args",
        [
            ("orphan-artifacts",),
            ("delete-session", ORPHAN, "--delete-artifacts"),
            ("delete-artifact", "session-dir", ORPHAN, "--project", PROJ),
        ],
    )
    def test_repeated_or_swallowed_option_is_an_error(self, tmp_path, args, extra, message):
        # Security review (PR #1058): either one could apply a shorter window than asked.
        proj = tmp_path / ".claude" / "projects" / PROJ
        d = _artifact(proj, ORPHAN)
        transcript = proj / f"{ORPHAN}.jsonl"
        if args[0] == "delete-session":
            transcript.write_text("{}", encoding="utf-8")
        out = self._run(*args, *extra, home=tmp_path)
        assert out.returncode == 2 and out.stdout == ""
        assert message in out.stderr
        assert d.exists()
        assert transcript.exists() == (args[0] == "delete-session")

    def test_repeated_project_is_an_error(self, tmp_path):
        d = _artifact(tmp_path / ".claude" / "projects" / PROJ, ORPHAN)
        args = ("--project", "-other", "--project", PROJ)
        out = self._run("delete-artifact", "session-dir", ORPHAN, *args, home=tmp_path)
        assert out.returncode == 2 and "--project is given twice" in out.stderr
        assert d.exists()

    @pytest.mark.parametrize(
        ("args", "kept"),
        [
            (("delete-session", ORPHAN, "--delete-artifacts"), "artifacts_skipped"),
            (("delete-artifact", "session-dir", ORPHAN, "--project", PROJ), "skipped"),
        ],
    )
    def test_custom_window_reaches_the_removal(self, tmp_path, args, kept):
        proj = tmp_path / ".claude" / "projects" / PROJ
        d = _artifact(proj, ORPHAN, seconds_ago=30 * 3600)
        if args[0] == "delete-session":
            (proj / f"{ORPHAN}.jsonl").write_text("{}", encoding="utf-8")
        out = self._run(*args, "--grace-hours", "48", "--json", home=tmp_path)
        assert out.returncode == 0, out.stderr
        assert json.loads(out.stdout)[kept][0]["reason"] == "changed within grace window"
        assert d.exists()

    def test_orphan_artifacts_refuses_projects_base(self, tmp_path):
        # CodeRabbit (PR #1058): rows from another base would feed delete-artifact,
        # which always deletes from the real one.
        chosen = tmp_path / "chosen"
        _artifact(chosen / PROJ, ORPHAN)
        out = self._run("orphan-artifacts", "--projects-base", str(chosen), home=tmp_path)
        assert out.returncode == 2
        assert "--projects-base" in out.stderr and out.stdout == ""

    def test_delete_artifact_project_named_like_an_option(self, tmp_path):
        # CodeRabbit (PR #1058): "--grace-hours" is a valid project name (it encodes
        # "/-grace/hours"); it must be read as the --project value, not as the option.
        project = "--grace-hours"
        d = _artifact(tmp_path / ".claude" / "projects" / project, ORPHAN)
        out = self._run(
            "delete-artifact",
            "session-dir",
            ORPHAN,
            "--project",
            project,
            "--grace-hours",
            "2",
            home=tmp_path,
        )
        assert out.returncode == 0, out.stderr
        assert not d.exists()

    def test_delete_session_without_artifacts_needs_no_temp_dir(self, tmp_path, monkeypatch):
        # CodeRabbit (PR #1058): the scratch root (and gettempdir) is looked up only
        # with --delete-artifacts, so a plain transcript deletion works without a temp dir.
        import session_store

        projects = tmp_path / "projects"
        (projects / PROJ).mkdir(parents=True)
        transcript = projects / PROJ / f"{ORPHAN}.jsonl"
        transcript.write_text("{}\n", encoding="utf-8")

        def _no_temp_dir():
            raise FileNotFoundError("No usable temporary directory found")

        monkeypatch.setattr(session_store, "default_scratch_root", _no_temp_dir)
        monkeypatch.setattr(session_store, "DEFAULT_PROJECTS_BASE", str(projects))
        monkeypatch.setattr(session_store, "DEFAULT_TASKS_BASE", str(tmp_path / "tasks"))
        monkeypatch.setattr(sys, "argv", ["session_store.py", "delete-session", ORPHAN])
        session_store.main()
        assert not transcript.exists()

    @pytest.mark.skipif(not POSIX, reason="no scratchpad root on Windows")
    def test_scratchpad_is_neither_listed_nor_deletable(self, tmp_path):
        # Issue #1061, through the CLI with its real scratch root (under the fake temp dir).
        (tmp_path / ".claude" / "projects").mkdir(parents=True)
        root = tmp_path / "tmp" / f"claude-{UID}"
        d = _artifact(root / PROJ, ORPHAN)
        os.chmod(root, 0o700)
        os.chmod(root / PROJ, 0o700)
        out = self._run("orphan-artifacts", home=tmp_path)
        assert out.returncode == 0, out.stderr
        assert json.loads(out.stdout)["candidates"] == []
        out = self._run("delete-artifact", "scratchpad", ORPHAN, "--project", PROJ, home=tmp_path)
        assert out.returncode == 2 and "Invalid artifact kind" in out.stderr
        assert d.exists()

    def test_delete_artifact_missing_args(self, tmp_path):
        (tmp_path / ".claude" / "projects").mkdir(parents=True)
        assert self._run("delete-artifact", home=tmp_path).returncode == 2
        assert self._run("delete-artifact", "session-dir", home=tmp_path).returncode == 2
        out = self._run("delete-artifact", "session-dir", ORPHAN, home=tmp_path)
        assert out.returncode == 2 and "--project" in out.stderr
