"""git-kit's git-remap-handoff-shas.py builds its patch-id index in one pipeline (#981).

These tests run the script's functions against a throwaway repository. They check that the
streamed `git log -p | git patch-id` index agrees with the per-commit `patch_id()`, that a
rebase-merged commit is remapped through the post-merge window, that the full-history fallback
still resolves a commit the window misses, that the newest of several same-diff commits is taken
when it alone carries the PR commit's subject, and that an unrelated in-window commit carrying the
same patch as an older commit, or sharing its subject with another in-window commit, is never
taken for the replacement, nor is a diff found more than once settled by subject. `git fetch`
and `gh pr view`
are stubbed; every other git call is real.
"""

import importlib.util
import json
import os
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "plugins/git-kit/scripts/git-remap-handoff-shas.py"

OLD = "2020-01-02T12:00:00+00:00"
MERGED = "2026-06-01T12:00:00Z"
AT_MERGE = "2026-06-01T12:00:00+00:00"


def _load():
    spec = importlib.util.spec_from_file_location("git_remap_handoff_shas", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def remap():
    return _load()


@pytest.fixture(autouse=True)
def _git_env(monkeypatch, tmp_path):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("HOME", str(tmp_path))
    for key in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{key}_NAME", "t")
        monkeypatch.setenv(f"GIT_{key}_EMAIL", "t@example.invalid")


def _git(repo, *args, date=None):
    env = dict(os.environ)
    if date:
        env["GIT_AUTHOR_DATE"] = date
        env["GIT_COMMITTER_DATE"] = date
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True, env=env
    ).stdout.strip()


def _commit(repo, name, text, subject, date):
    path = repo / name
    if text is None:
        path.unlink()
        _git(repo, "rm", "-q", "--", name)
    else:
        path.write_text(text, encoding="utf-8")
        _git(repo, "add", "--", name)
    _git(repo, "commit", "-q", "-m", subject, date=date)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    """main with a base commit, plus an unmerged `feature` commit X that adds a.txt."""
    path = tmp_path / "repo"
    path.mkdir()
    _git(path, "init", "-q", "-b", "main")
    _commit(path, "base.txt", "base\n", "chore: base", OLD)
    _git(path, "checkout", "-q", "-b", "feature")
    stale = _commit(path, "a.txt", "hello\n", "feat: x", OLD)
    _git(path, "checkout", "-q", "main")
    return path, stale


def _publish(path):
    _git(path, "update-ref", "refs/remotes/origin/main", "main")


def _report(path, token):
    report = path / ".claude/output/run/report.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(f"# Report\n\n## Commits\n\n- `{token}` feat: x\n", encoding="utf-8")
    return report


def _run_main(remap, monkeypatch, path, stale, merged_at=MERGED):
    real_run = remap.run
    pr = {"commits": [{"oid": stale, "messageHeadline": "feat: x"}], "mergedAt": merged_at}

    def fake_run(*args, cwd, input_text=None):
        if args[:2] == ("git", "fetch"):
            return 0, "", ""
        if args[0] == "gh":
            return 0, json.dumps(pr), ""
        return real_run(*args, cwd=cwd, input_text=input_text)

    monkeypatch.setattr(remap, "run", fake_run)
    monkeypatch.setattr("sys.argv", ["x", "--pr", "1", "--repo-root", str(path), "--base", "main"])
    assert remap.main() == 0


def test_streamed_index_matches_per_commit_patch_id(remap, repo):
    path, stale = repo
    _commit(path, "b.txt", "one\n", "feat: b", OLD)
    _commit(path, "b.txt", "two\n", "fix: b", OLD)
    _git(path, "cherry-pick", stale, date=AT_MERGE)
    _publish(path)

    index = remap.build_patchid_index("origin/main", str(path))
    by_sha = {sha: pid for pid, shas in index.items() for sha in shas}
    for sha in _git(path, "rev-list", "origin/main").split():
        assert by_sha.get(sha) == remap.patch_id(sha, str(path))

    window = remap.build_patchid_index("origin/main", str(path), "2026-06-01T11:00:00+00:00")
    assert [sha for shas in window.values() for sha in shas] == [_git(path, "rev-parse", "main")]


def test_rebase_merged_commit_is_remapped_through_window(remap, monkeypatch, repo):
    path, stale = repo
    _git(path, "cherry-pick", stale, date=AT_MERGE)
    replacement = _git(path, "rev-parse", "main")
    _publish(path)
    report = _report(path, stale[:7])

    _run_main(remap, monkeypatch, path, stale)

    assert f"`{replacement[:7]}`" in report.read_text(encoding="utf-8")


def test_full_history_fallback_resolves_commit_outside_window(remap, monkeypatch, repo):
    path, stale = repo
    # The replacement's committer date is a year before mergedAt, so the window index is empty.
    _git(path, "cherry-pick", stale, date="2025-06-01T12:00:00+00:00")
    replacement = _git(path, "rev-parse", "main")
    _publish(path)
    report = _report(path, stale[:7])

    _run_main(remap, monkeypatch, path, stale)

    assert f"`{replacement[:7]}`" in report.read_text(encoding="utf-8")


def test_unrelated_window_commit_with_older_duplicate_is_not_taken(remap, monkeypatch, repo):
    path, stale = repo
    # An old commit and a later in-window commit both carry X's patch, under other subjects.
    _commit(path, "a.txt", "hello\n", "chore: old add", OLD)
    _commit(path, "a.txt", None, "chore: old remove", OLD)
    _commit(path, "a.txt", "hello\n", "chore: unrelated", AT_MERGE)
    _publish(path)
    report = _report(path, stale[:7])

    _run_main(remap, monkeypatch, path, stale)

    assert f"`{stale[:7]}`" in report.read_text(encoding="utf-8")


def test_newest_of_several_same_diff_commits_is_taken(remap, monkeypatch, repo):
    path, stale = repo
    # X's patch appears three times on main: once long ago and twice after the merge. Only the
    # newest carries X's subject, so it is the replacement.
    _commit(path, "a.txt", "hello\n", "chore: old add", OLD)
    _commit(path, "a.txt", None, "chore: old remove", OLD)
    _commit(path, "a.txt", "hello\n", "chore: early add", AT_MERGE)
    _commit(path, "a.txt", None, "chore: early remove", AT_MERGE)
    _git(path, "cherry-pick", stale, date=AT_MERGE)
    replacement = _git(path, "rev-parse", "main")
    _publish(path)
    report = _report(path, stale[:7])

    _run_main(remap, monkeypatch, path, stale)

    assert f"`{replacement[:7]}`" in report.read_text(encoding="utf-8")


def test_ambiguous_diff_is_not_resolved_by_subject(remap, monkeypatch, repo):
    path, stale = repo
    # X's patch is in an old commit and an unrelated in-window commit; a third in-window commit
    # carries X's subject but another diff. The diff is ambiguous, so nothing is picked.
    _commit(path, "a.txt", "hello\n", "chore: old add", OLD)
    _commit(path, "a.txt", None, "chore: old remove", OLD)
    _commit(path, "a.txt", "hello\n", "chore: unrelated", AT_MERGE)
    _commit(path, "c.txt", "other\n", "feat: x", AT_MERGE)
    _publish(path)
    report = _report(path, stale[:7])

    _run_main(remap, monkeypatch, path, stale)

    assert f"`{stale[:7]}`" in report.read_text(encoding="utf-8")


def test_window_match_with_shared_subject_is_not_taken(remap, monkeypatch, repo):
    path, stale = repo
    # X's patch is in an old commit and in-window commit A; A and another in-window commit B
    # both carry X's subject, so neither the patch nor the subject singles out the replacement.
    _commit(path, "a.txt", "hello\n", "chore: old add", OLD)
    _commit(path, "a.txt", None, "chore: old remove", OLD)
    _commit(path, "a.txt", "hello\n", "feat: x", AT_MERGE)
    _commit(path, "c.txt", "other\n", "feat: x", AT_MERGE)
    _publish(path)
    report = _report(path, stale[:7])

    _run_main(remap, monkeypatch, path, stale)

    assert f"`{stale[:7]}`" in report.read_text(encoding="utf-8")
