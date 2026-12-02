"""git-kit's git-find-local-claude-md.sh lists the CLAUDE.local.md files starting-work copies.

It replaced a bare `**/CLAUDE.local.md` glob whose excluded directories were only filtered out
after the walk (issue #982). These tests check that the same files are found and the same ones are
left out, that symlinks count only when they stay inside the repository, and that the script runs
only from the main worktree.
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


def test_linked_worktree_refuses_to_guess_the_main_root(repo):
    _git(repo, "worktree", "add", "-q", "-b", "feature/x", ".claude/worktrees/new")
    result = _run(repo / ".claude/worktrees/new")
    assert result.returncode == 2
    assert result.stdout == ""
    assert "main worktree" in result.stderr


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


@pytest.fixture
def separate_gitdir_repo(tmp_path):
    work = tmp_path / "work"
    _git(
        tmp_path, "init", "-q", "-b", "main", "--separate-git-dir", str(tmp_path / "gitdir"), "work"
    )
    (work / "README.md").write_text("x\n", encoding="utf-8")
    _git(work, "add", "README.md")
    _git(work, "commit", "-q", "-m", "init")
    (work / "CLAUDE.local.md").write_text("local\n", encoding="utf-8")
    return work


def test_separate_git_dir_main_worktree_uses_the_checkout_root(separate_gitdir_repo):
    result = _run(separate_gitdir_repo)
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["CLAUDE.local.md"]


def test_separate_git_dir_linked_worktree_refuses_to_guess(separate_gitdir_repo, tmp_path):
    _git(separate_gitdir_repo, "worktree", "add", "-q", "--detach", str(tmp_path / "linked"))
    result = _run(tmp_path / "linked")
    assert result.returncode == 2
    assert result.stdout == ""
    assert "main worktree" in result.stderr


def test_separate_git_dir_named_dot_git_from_a_linked_worktree_refuses(tmp_path):
    # PR #984 review: a git directory kept outside the checkout but named .git looks exactly like
    # <root>/.git, so its parent was searched. From a linked worktree the script now never guesses.
    holder = tmp_path / "holder"
    holder.mkdir()
    (holder / "CLAUDE.local.md").write_text("wrong tree\n", encoding="utf-8")
    _git(tmp_path, "init", "-q", "-b", "main", "--separate-git-dir", str(holder / ".git"), "work")
    work = tmp_path / "work"
    (work / "README.md").write_text("x\n", encoding="utf-8")
    _git(work, "add", "README.md")
    _git(work, "commit", "-q", "-m", "init")
    _git(work, "worktree", "add", "-q", "--detach", str(tmp_path / "linked"))
    result = _run(tmp_path / "linked")
    assert result.returncode == 2
    assert result.stdout == ""


def _symlink_or_skip(link, target):
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"cannot create a symlink here: {exc}")
    if not link.is_symlink():
        pytest.skip("the platform created a copy, not a symlink")


def test_symlink_to_a_file_inside_the_repo_is_listed(repo):
    (repo / "shared").mkdir()
    (repo / "shared" / "notes.md").write_text("local\n", encoding="utf-8")
    (repo / "linkdir").mkdir()
    _symlink_or_skip(repo / "linkdir" / "CLAUDE.local.md", repo / "shared" / "notes.md")
    result = _run(repo)
    assert result.returncode == 0, result.stderr
    assert "linkdir/CLAUDE.local.md" in result.stdout.splitlines()


def test_symlink_outside_the_repo_or_into_a_pruned_dir_is_skipped(repo, tmp_path):
    outside = tmp_path / "outside.md"
    outside.write_text("elsewhere\n", encoding="utf-8")
    (repo / "out").mkdir()
    _symlink_or_skip(repo / "out" / "CLAUDE.local.md", outside)
    (repo / "pruned").mkdir()
    _symlink_or_skip(
        repo / "pruned" / "CLAUDE.local.md", repo / ".claude/worktrees/other/CLAUDE.local.md"
    )
    result = _run(repo)
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert "out/CLAUDE.local.md" not in lines
    assert "pruned/CLAUDE.local.md" not in lines
    assert sorted(lines) == sorted(INCLUDED)
    assert result.stderr.count("a symlink that does not resolve") == 2


def test_a_failed_walk_keeps_the_matches_and_warns(repo, tmp_path):
    # A stub `find` stands in for one that could not read part of the tree: it prints a match and
    # exits 1, as find does after an unreadable directory. Permissions cannot do this on Windows.
    stub_dir = tmp_path / "stub-bin"
    stub_dir.mkdir()
    stub = stub_dir / "find"
    stub.write_text(
        "#!/usr/bin/env bash\nprintf './CLAUDE.local.md\\0'\nexit 1\n", encoding="utf-8"
    )
    stub.chmod(0o755)
    env_path = f"{stub_dir}{os.pathsep}{os.environ.get('PATH', '/usr/bin:/bin')}"
    result = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=repo,
        capture_output=True,
        text=True,
        env={**_env(repo), "PATH": env_path},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == ["CLAUDE.local.md"]
    assert "may be incomplete" in result.stderr


def test_rejects_arguments(repo):
    result = _run(repo, "extra")
    assert result.returncode == 2
    assert "takes no arguments" in result.stderr


def test_outside_a_repository_exits_two(tmp_path):
    result = _run(tmp_path)
    assert result.returncode == 2
    assert "not inside a git repository" in result.stderr
