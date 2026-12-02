"""git-kit's git-find-local-claude-md.sh lists the CLAUDE.local.md files starting-work copies.

It replaced a bare `**/CLAUDE.local.md` glob whose excluded directories were only filtered out
after the walk (issue #982). These tests check that the same files are found and the same ones are
left out, and that a linked worktree resolves to the main worktree's root.
"""

import os
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "plugins/git-kit/scripts/git-find-local-claude-md.sh"

INCLUDED = ["CLAUDE.local.md", "sub/CLAUDE.local.md", "sub/deep/CLAUDE.local.md"]
EXCLUDED = [
    ".temp/CLAUDE.local.md",
    ".claude/worktrees/other/CLAUDE.local.md",
    ".codex/worktrees/other/CLAUDE.local.md",
    "node_modules/pkg/CLAUDE.local.md",
    "sub/node_modules/CLAUDE.local.md",
    ".venv/CLAUDE.local.md",
    "sub/.venv/lib/CLAUDE.local.md",
]


def _env(home):
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(home),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.invalid",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.invalid",
    }


def _git(repo, *args):
    subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True, env=_env(repo)
    )


def _run(cwd, *args):
    return subprocess.run(
        ["bash", str(SCRIPT), *args], cwd=cwd, capture_output=True, text=True, env=_env(cwd)
    )


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    (root / "README.md").write_text("x\n", encoding="utf-8")
    _git(root, "add", "README.md")
    _git(root, "commit", "-q", "-m", "init")
    for rel in INCLUDED + EXCLUDED:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("local\n", encoding="utf-8")
    return root


def test_lists_only_files_outside_excluded_directories(repo):
    result = _run(repo)
    assert result.returncode == 0, result.stderr
    assert sorted(result.stdout.splitlines()) == sorted(INCLUDED)


def test_subdirectory_resolves_to_the_root(repo):
    result = _run(repo / "sub")
    assert result.returncode == 0, result.stderr
    assert sorted(result.stdout.splitlines()) == sorted(INCLUDED)


def test_linked_worktree_lists_the_main_worktree_files(repo):
    _git(repo, "worktree", "add", "-q", "-b", "feature/x", ".claude/worktrees/new")
    result = _run(repo / ".claude/worktrees/new")
    assert result.returncode == 0, result.stderr
    assert sorted(result.stdout.splitlines()) == sorted(INCLUDED)


def test_a_directory_named_like_a_match_is_not_listed(repo):
    (repo / "dir" / "CLAUDE.local.md").mkdir(parents=True)
    result = _run(repo)
    assert result.returncode == 0, result.stderr
    assert "dir/CLAUDE.local.md" not in result.stdout.splitlines()


def test_no_match_exits_zero_with_no_output(tmp_path):
    root = tmp_path / "empty"
    root.mkdir()
    _git(root, "init", "-q")
    result = _run(root)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""


def test_rejects_arguments(repo):
    result = _run(repo, "extra")
    assert result.returncode == 2
    assert "takes no arguments" in result.stderr


def test_outside_a_repository_exits_two(tmp_path):
    result = _run(tmp_path)
    assert result.returncode == 2
    assert "not inside a git repository" in result.stderr
