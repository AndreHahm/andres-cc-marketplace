"""git-kit's git-remap-handoff-shas.py pairs old and new SHAs from the PR's merge commit (#981).

These tests run the script against a throwaway repository. A rebase merge's replayed commits are
paired with the PR's commits by position, a squash merge maps every old SHA to the squash commit,
and anything that doesn't line up is reported and left untouched. `git fetch` and `gh pr view` are
stubbed; every other git call is real.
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
    (repo / name).write_text(text, encoding="utf-8")
    _git(repo, "add", "--", name)
    _git(repo, "commit", "-q", "-m", subject, date=date)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    """main with a base commit, plus an unmerged `feature` branch with commits X and Y."""
    path = tmp_path / "repo"
    path.mkdir()
    _git(path, "init", "-q", "-b", "main")
    _commit(path, "base.txt", "base\n", "chore: base", OLD)
    _git(path, "checkout", "-q", "-b", "feature")
    old = [
        (_commit(path, "a.txt", "a\n", "feat: x", OLD), "feat: x"),
        (_commit(path, "b.txt", "b\n", "feat: y", OLD), "feat: y"),
    ]
    _git(path, "checkout", "-q", "main")
    # An unrelated commit lands on main first, so the PR's commits get new SHAs when replayed.
    _commit(path, "other.txt", "other\n", "chore: other", OLD)
    return path, old


def _publish(path):
    _git(path, "update-ref", "refs/remotes/origin/main", "main")


def _report(path, tokens):
    report = path / ".claude/output/run/report.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    lines = "".join(f"- `{token}` commit\n" for token in tokens)
    report.write_text(f"# Report\n\n## Commits\n\n{lines}", encoding="utf-8")
    return report


def _run_main(remap, monkeypatch, path, old, merge_oid, commits=None):
    real_run = remap.run
    pr = {
        "commits": commits or [{"oid": oid, "messageHeadline": subject} for oid, subject in old],
        "mergeCommit": {"oid": merge_oid} if merge_oid else None,
    }

    def fake_run(*args, cwd):
        if args[:2] == ("git", "fetch"):
            return 0, "", ""
        if args[0] == "gh":
            return 0, json.dumps(pr), ""
        return real_run(*args, cwd=cwd)

    monkeypatch.setattr(remap, "run", fake_run)
    monkeypatch.setattr("sys.argv", ["x", "--pr", "7", "--repo-root", str(path), "--base", "main"])
    assert remap.main() == 0


def test_rebase_merge_pairs_commits_by_position(remap, monkeypatch, repo):
    path, old = repo
    for oid, _ in old:
        _git(path, "cherry-pick", oid, date=AT_MERGE)
    new = _git(path, "rev-list", "--reverse", "-n", "2", "main").split()
    _publish(path)
    report = _report(path, [oid[:7] for oid, _ in old])

    _run_main(remap, monkeypatch, path, old, new[-1])

    lines = report.read_text(encoding="utf-8").splitlines()
    # Each report line keeps its position, so the k-th old SHA must become the k-th new one.
    assert f"- `{new[0][:7]}` commit" in lines
    assert f"- `{new[1][:7]}` commit" in lines
    assert lines.index(f"- `{new[0][:7]}` commit") < lines.index(f"- `{new[1][:7]}` commit")


def test_rebase_merge_pairs_a_subject_github_truncated(remap, monkeypatch, repo):
    # GitHub cuts a long messageHeadline and moves the rest of the subject to the start of
    # messageBody, each side marked with "…" (#1033, seen on PR #1029).
    path, old = repo
    long_subject = "fix(git-kit): quote git-cleanup's comparison paths and list Gate 2 commands"
    _git(path, "checkout", "-q", "feature")
    old.append((_commit(path, "c.txt", "c\n", f"{long_subject}\n\nWhy.", OLD), long_subject))
    _git(path, "checkout", "-q", "main")
    for oid, _ in old:
        _git(path, "cherry-pick", oid, date=AT_MERGE)
    new = _git(path, "rev-list", "--reverse", "-n", "3", "main").split()
    _publish(path)
    report = _report(path, [oid[:7] for oid, _ in old])
    commits = [{"oid": oid, "messageHeadline": subject, "messageBody": ""} for oid, subject in old]
    commits[-1]["messageHeadline"] = long_subject[:69] + "…"
    commits[-1]["messageBody"] = "…" + long_subject[69:] + "\n\nWhy."

    _run_main(remap, monkeypatch, path, old, new[-1], commits)

    lines = report.read_text(encoding="utf-8").splitlines()
    assert [f"- `{oid[:7]}` commit" for oid in new] == lines[-3:]


def test_rebase_merge_pairs_an_author_subject_that_looks_truncated(remap, monkeypatch, repo):
    # A 70-character subject the author ended with "…", and a body that starts with one: the
    # rebuilt subject differs from git's, so the raw headline must still match (PR #1043 review).
    path, old = repo
    subject = "feat: " + "x" * 63 + "…"
    assert len(subject) == remap.TRUNCATED_HEADLINE_LEN
    _git(path, "checkout", "-q", "feature")
    old.append((_commit(path, "c.txt", "c\n", f"{subject}\n\n…and more.", OLD), subject))
    _git(path, "checkout", "-q", "main")
    for oid, _ in old:
        _git(path, "cherry-pick", oid, date=AT_MERGE)
    new = _git(path, "rev-list", "--reverse", "-n", "3", "main").split()
    _publish(path)
    report = _report(path, [oid[:7] for oid, _ in old])
    commits = [{"oid": oid, "messageHeadline": s, "messageBody": ""} for oid, s in old]
    commits[-1]["messageBody"] = "…and more."

    _run_main(remap, monkeypatch, path, old, new[-1], commits)

    lines = report.read_text(encoding="utf-8").splitlines()
    assert [f"- `{oid[:7]}` commit" for oid in new] == lines[-3:]


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_full_subject_rejoins_a_truncated_headline(remap, newline):
    subject = "fix(git-kit): quote git-cleanup's comparison paths and list Gate 2 commands"
    commit = {
        "messageHeadline": subject[:69] + "…",
        "messageBody": "…" + subject[69:] + newline + newline + "Why.",
    }
    assert remap.full_subject(commit) == subject


def test_full_subject_keeps_a_short_headline_that_ends_in_an_ellipsis(remap):
    # The author's own subject, not one GitHub cut: never joined with the body.
    commit = {"messageHeadline": "feat: wait for it…", "messageBody": "…and more"}
    assert remap.full_subject(commit) == "feat: wait for it…"


def test_commits_that_do_not_line_up_are_left_untouched(remap, monkeypatch, repo):
    path, old = repo
    # Only X is replayed, followed by an unrelated commit: the subjects don't line up.
    _git(path, "cherry-pick", old[0][0], date=AT_MERGE)
    merge_oid = _commit(path, "c.txt", "c\n", "chore: unrelated", AT_MERGE)
    _publish(path)
    report = _report(path, [oid[:7] for oid, _ in old])

    _run_main(remap, monkeypatch, path, old, merge_oid)

    text = report.read_text(encoding="utf-8")
    assert old[0][0][:7] in text
    assert old[1][0][:7] in text


def test_squash_merge_maps_every_commit_to_the_squash_commit(remap, monkeypatch, repo):
    path, old = repo
    _git(path, "merge", "--squash", "-q", "feature")
    squash = _commit(path, "s.txt", "s\n", "feat: x and y (#7)", AT_MERGE)
    _publish(path)
    report = _report(path, [oid[:7] for oid, _ in old])

    _run_main(remap, monkeypatch, path, old, squash)

    text = report.read_text(encoding="utf-8")
    assert text.count(f"`{squash[:7]}`") == 2


def test_merge_commit_not_on_base_is_reported(remap, monkeypatch, repo):
    path, old = repo
    _publish(path)
    report = _report(path, [oid[:7] for oid, _ in old])

    # The feature branch head is not on main, so it can't be the PR's merge commit there.
    _run_main(remap, monkeypatch, path, old, old[-1][0])

    text = report.read_text(encoding="utf-8")
    assert old[0][0][:7] in text
    assert old[1][0][:7] in text


@pytest.mark.parametrize(
    ("pr", "base"),
    [("7", "--upload-pack=touch x"), ("7", "main/../x"), ("-7", "main"), ("7 --repo y", "main")],
)
def test_option_shaped_arguments_are_rejected_before_any_command(
    remap, monkeypatch, repo, pr, base
):
    path, _ = repo
    _report(path, ["abcdef0"])
    calls = []
    monkeypatch.setattr(remap, "run", lambda *args, cwd: calls.append(args) or (0, "", ""))
    monkeypatch.setattr("sys.argv", ["x", "--pr", pr, "--repo-root", str(path), "--base", base])

    assert remap.main() == 2
    assert calls == []


def test_non_hex_commit_id_from_github_stops_before_any_git_lookup(remap, monkeypatch, repo):
    path, old = repo
    report = _report(path, [oid[:7] for oid, _ in old])
    pr = {"commits": [{"oid": "--output=x", "messageHeadline": "feat: x"}], "mergeCommit": None}
    calls = []

    def fake_run(*args, cwd):
        calls.append(args)
        if args[:2] == ("git", "fetch"):
            return 0, "", ""
        return 0, json.dumps(pr), ""

    monkeypatch.setattr(remap, "run", fake_run)
    monkeypatch.setattr("sys.argv", ["x", "--pr", "7", "--repo-root", str(path), "--base", "main"])

    assert remap.main() == 1
    assert [args[:2] for args in calls] == [("git", "fetch"), ("gh", "pr")]
    assert old[0][0][:7] in report.read_text(encoding="utf-8")


def _symlink_or_skip(link, target, *, directory=False):
    try:
        link.symlink_to(target, target_is_directory=directory)
    except OSError as exc:  # Windows without symlink rights
        pytest.skip(f"cannot create a symlink here: {exc}")


def test_symlinked_report_is_never_written_through(remap, monkeypatch, repo, tmp_path):
    path, old = repo
    for oid, _ in old:
        _git(path, "cherry-pick", oid, date=AT_MERGE)
    _publish(path)
    outside = tmp_path / "outside.md"
    outside.write_text(f"## Commits\n\n- `{old[0][0][:7]}` commit\n", encoding="utf-8")
    _report(path, [oid[:7] for oid, _ in old])
    _symlink_or_skip(path / ".claude/output/run/linked.md", outside)

    _run_main(remap, monkeypatch, path, old, _git(path, "rev-parse", "main"))

    assert old[0][0][:7] in outside.read_text(encoding="utf-8")


def test_symlinked_output_directory_is_refused(remap, monkeypatch, repo, tmp_path):
    path, old = repo
    outside = tmp_path / "outside"
    (outside / "run").mkdir(parents=True)
    report = outside / "run/report.md"
    report.write_text(f"## Commits\n\n- `{old[0][0][:7]}` commit\n", encoding="utf-8")
    (path / ".claude").mkdir()
    _symlink_or_skip(path / ".claude/output", outside, directory=True)
    monkeypatch.setattr(remap, "run", lambda *args, cwd: (_ for _ in ()).throw(AssertionError))
    monkeypatch.setattr("sys.argv", ["x", "--pr", "7", "--repo-root", str(path), "--base", "main"])

    assert remap.main() == 1
    assert old[0][0][:7] in report.read_text(encoding="utf-8")


def test_regular_merge_needs_no_remap(remap, monkeypatch, repo, capsys):
    path, old = repo
    _git(path, "merge", "-q", "--no-ff", "-m", "Merge feature", "feature", date=AT_MERGE)
    _publish(path)
    report = _report(path, [oid[:7] for oid, _ in old])

    _run_main(remap, monkeypatch, path, old, _git(path, "rev-parse", "main"))

    assert "no remap needed" in capsys.readouterr().out
    assert old[0][0][:7] in report.read_text(encoding="utf-8")
