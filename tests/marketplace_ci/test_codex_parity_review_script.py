"""git-kit's git-codex-parity-review.py mirrors CI's settings and never reports an unearned pass.

Stub `gh`, `codex` and `uv` executables on PATH stand in for the real tools, so these tests need
neither network access nor a Codex account (issue #540).
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "plugins/git-kit/scripts/git-codex-parity-review.py"

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="stub executables are POSIX shell scripts"
)

needs_node = pytest.mark.skipif(
    shutil.which("node") is None, reason="the wrapper asks node, as the bridge does"
)

WORKFLOW = """\
      # decoy: npm install -g @openai/codex@9.9.9 and CODEX_KIT_REVIEW_TIMEOUT_MS: "1"
      - name: Install Codex CLI (pinned version, never floating latest)
        run: npm install -g @openai/codex@0.147.0

      - name: Dispatch reviewers directly, validate output, aggregate findings
        env:
          CODEX_KIT_REVIEW_MODEL: ${{ vars.CODEX_KIT_REVIEW_MODEL }}
          CODEX_KIT_REVIEW_TIMEOUT_MS: ${{ vars.CODEX_KIT_REVIEW_TIMEOUT_MS || '600000' }}
        run: uv run python -m scripts.marketplace_ci run-codex-review

      - name: Upload review result
        run: echo "npm install -g @openai/codex@8.8.8"
"""


CONTRACT = 'CODEX_CLI_VERSION = "0.147.0"\nMODEL_VARIABLE = "CODEX_KIT_REVIEW_MODEL"\n'


def _load_module():
    spec = importlib.util.spec_from_file_location("git_codex_parity_review", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_parse_ci_settings_reads_timeout_and_pin():
    assert _load_module().parse_ci_settings(WORKFLOW) == ("600000", "0.147.0")


def test_parse_ci_settings_ignores_matches_outside_the_named_steps():
    # The decoy comment before the steps and the later step's text must not be picked up.
    assert _load_module().parse_ci_settings(WORKFLOW) == ("600000", "0.147.0")


def test_parse_ci_settings_returns_none_when_either_is_missing():
    module = _load_module()
    assert module.parse_ci_settings("CODEX_KIT_REVIEW_TIMEOUT_MS: 1\n") is None
    assert module.parse_ci_settings("npm install -g @openai/codex@1.2.3\n") is None
    no_pin = WORKFLOW.replace("npm install -g @openai/codex@0.147.0", "true")
    assert module.parse_ci_settings(no_pin) is None


def test_run_in_group_kills_the_whole_process_tree_on_timeout(tmp_path):
    pidfile = tmp_path / "child.pid"
    cmd = f"sleep 30 & echo $! > {pidfile}; wait"
    result = _load_module()._run_in_group(["sh", "-c", cmd], env=dict(os.environ), timeout=1)
    assert result is None
    child = int(pidfile.read_text())
    time.sleep(0.3)
    with pytest.raises(ProcessLookupError):
        os.kill(child, 0)


def test_windows_timeout_kills_the_tree_and_does_not_wait_forever(monkeypatch):
    # A descendant that keeps the pipes open must not turn the post-kill drain into a hang.
    import types

    module = _load_module()
    calls = []

    class FakeProc:
        pid = 4242

        def communicate(self, timeout: float | None = None):
            calls.append(("communicate", timeout))
            raise subprocess.TimeoutExpired("uv", timeout or 0)

        def kill(self):
            calls.append(("kill",))

    monkeypatch.setattr(module, "os", types.SimpleNamespace(name="nt"))
    monkeypatch.setattr(module.subprocess, "Popen", lambda *a, **k: FakeProc())
    monkeypatch.setattr(module, "_windows_job", lambda pid: calls.append(("job", pid)) or 77)
    monkeypatch.setattr(module, "_kill_windows_job", lambda job: calls.append(("kill-job", job)))
    monkeypatch.setattr(module, "_close_windows_job", lambda job: calls.append(("close-job", job)))
    # No helper process: the tree is ended through the job, not a PATH-resolved taskkill.
    monkeypatch.setattr(module, "_run", lambda argv, **k: calls.append(tuple(argv)))
    assert module._run_in_group(["uv"], env={}, timeout=1) is None
    assert calls.index(("job", 4242)) < calls.index(("kill-job", 77)) < calls.index(("kill",))
    assert calls[-1] == ("close-job", 77)
    assert not [c for c in calls if c[0] == "taskkill"]
    drains = [c for c in calls if c[0] == "communicate"]
    assert len(drains) == 2 and drains[1][1] is not None  # the second drain is bounded


def _stub(bin_dir: Path, name: str, body: str) -> None:
    path = bin_dir / name
    path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / ".github/workflows").mkdir(parents=True)
    (repo / "scripts/marketplace_ci").mkdir(parents=True)
    (repo / ".github/workflows/marketplace-ci.yml").write_text(WORKFLOW, encoding="utf-8")
    (repo / "scripts/marketplace_ci/__main__.py").write_text("", encoding="utf-8")
    (repo / "scripts/marketplace_ci/review_contract.py").write_text(CONTRACT, encoding="utf-8")
    for cmd in (["init", "-q"], ["add", "-A"]):
        subprocess.run(["git", *cmd], cwd=repo, check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
        cwd=repo,
        check=True,
        capture_output=True,
    )
    subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True)
    return repo


def _result(blocking: bool = False, **overrides) -> str:
    """A completed run-codex-review result, as `_handle_run_codex_review` writes it."""
    payload = {
        "mode": "delta",
        "reviewed_paths": [],
        "reviewers": ["security-reviewer"],
        "reviewer_attempts": {},
        "structural_findings": [],
        "diff_scoped": True,
        "findings": [],
        "coverage": {"general_correctness_reviewers": [], "uncovered_paths": [], "complete": True},
        "advisory": {"advisory": False, "reasons": [], "paths": []},
        "blocking": blocking,
    }
    return json.dumps({**payload, **overrides})


def _advisory(*paths: str, reason: str = "review-dispatch-critical") -> dict:
    return {"advisory": True, "reasons": [reason], "paths": list(paths)}


def _run(
    repo: Path,
    tmp_path: Path,
    *,
    uv_rc: int = 0,
    codex: str | None = "codex-cli 0.147.0",
    model: str = "gpt-x",
    timeout_var: str = "",
    node_stub: str | None = None,
    result_json: str | None = "auto",
    uv_prelude: str = "",
    output_name: str = "out.json",
    pr_view: str = "none",
):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    log = tmp_path / "uv.json"
    # The stub plays run-codex-review: it writes the result file (last argument) unless told not to.
    payload = _result(uv_rc == 1) if result_json == "auto" else result_json
    write_result = (
        f"for a; do last=$a; done\nprintf '%s' '{payload}' > \"$last\"\n" if payload else ""
    )
    _stub(
        bin_dir,
        "uv",
        f'echo "$@ " > "{log}.args"\nenv > "{log}.env"\n{uv_prelude}{write_result}exit {uv_rc}',
    )
    # `pr view` answers as gh 2.105.0 does with no pull request ("none"), or fails like an auth or
    # network error ("fail").
    pr_answer = {
        "none": 'echo "no pull requests found for branch \\"b\\"" >&2; exit 1',
        "fail": 'echo "HTTP 401: Bad credentials" >&2; exit 1',
        # An open PR in the repository gh resolved, which need not be `origin`'s.
        "open": "echo https://github.com/x/y/pull/9; exit 0",
    }[pr_view]
    # Mirrors gh 2.45.0: `variable list --json` exists, `variable get` does not.
    _stub(
        bin_dir,
        "gh",
        f'echo "$@" >> "{log}.gh"\n'
        f'if [ "$1 $2" = "pr view" ]; then {pr_answer}; fi\n'
        '[ "$2" = "list" ] || { echo "unknown command" >&2; exit 1; }\n'
        # The selector names the variable asked for; answer the timeout one separately.
        'case "$*" in *CODEX_KIT_REVIEW_TIMEOUT_MS*)\n'
        f'  [ -n "{timeout_var}" ] && echo "{timeout_var}"; exit 0;;\nesac\n'
        f'[ -n "{model}" ] && echo "{model}"\nexit 0',
    )
    if node_stub is not None:
        _stub(bin_dir, "node", node_stub)  # stands in for a missing or broken node
    # codex=None stands in for a Codex CLI that fails to run (a real one may be on PATH here).
    _stub(bin_dir, "codex", "exit 127" if codex is None else f'echo "{codex}"')
    env: dict[str, str] = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
    env.pop("CODEX_KIT_REVIEW_MODEL", None)
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output", str(tmp_path / output_name)],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    args = Path(f"{log}.args")
    uv_env = Path(f"{log}.env")
    return (
        result,
        args.read_text() if args.exists() else "",
        (uv_env.read_text() if uv_env.exists() else ""),
    )


def test_clean_run_uses_ci_settings(repo, tmp_path):
    result, args, uv_env = _run(repo, tmp_path)
    assert result.returncode == 0
    assert "run-codex-review --base-sha" in args
    assert "CODEX_KIT_REVIEW_TIMEOUT_MS=600000" in uv_env
    assert "CODEX_KIT_REVIEW_MODEL=gpt-x" in uv_env


def test_no_pull_request_and_no_local_list_passes_no_accepted_findings(repo, tmp_path):
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert "--accepted-findings" not in args


def test_the_local_list_reaches_the_review_before_a_pull_request_exists(repo, tmp_path):
    """R17 (issue #808): with no open PR, the gitignored local file is the accepted list."""
    (repo / ".claude").mkdir()
    (repo / ".claude/accepted-review-findings.local.md").write_text(
        "- R6 a.py:3 – accepted\n", encoding="utf-8"
    )
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert "PARITY: accepted review findings from .claude/accepted-review-findings.local.md" in (
        result.stdout
    )
    assert f"--accepted-findings {tmp_path / 'out-accepted.json'}" in args


def test_the_local_list_is_fetched_with_the_repository_so_deferred_lines_are_checked(
    repo, tmp_path
):
    # Without --repo, fetch-accepted-findings rejects every `deferred` line locally, though CI
    # accepts one whose issue is open once the PR exists.
    subprocess.run(
        ["git", "remote", "add", "origin", "https://github.com/o/r.git"],
        cwd=repo,
        check=True,
        capture_output=True,
    )
    (repo / ".claude").mkdir()
    (repo / ".claude/accepted-review-findings.local.md").write_text(
        "- R6 a.py:3 – deferred #12\n", encoding="utf-8"
    )
    calls = tmp_path / "uv-calls.txt"
    result, _, _ = _run(repo, tmp_path, uv_prelude=f'echo "$@" >> "{calls}"\n')
    assert result.returncode == 0
    fetch = [c for c in calls.read_text().splitlines() if "fetch-accepted-findings" in c]
    assert len(fetch) == 1
    assert "--repo o/r --body-file .claude/accepted-review-findings.local.md" in fetch[0]


def test_a_failed_pull_request_lookup_reads_no_list(repo, tmp_path):
    # A failed `gh pr view` is not "no pull request": an open PR's body may differ from the local
    # list, so neither is read and the run says so.
    (repo / ".claude").mkdir()
    (repo / ".claude/accepted-review-findings.local.md").write_text(
        "- R6 a.py:3 – accepted\n", encoding="utf-8"
    )
    result, args, _ = _run(repo, tmp_path, pr_view="fail")
    assert "PARITY WARNING: accepted review findings not read" in result.stdout
    assert "could not tell whether this branch has an open pull request" in result.stdout
    assert "accepted findings: not read" in result.stdout
    assert "--accepted-findings" not in args


def test_a_tracked_local_list_is_not_used(repo, tmp_path):
    # Same rule as cross-model-review's helper: a tracked copy was written by the branch.
    (repo / ".claude").mkdir()
    (repo / ".claude/accepted-review-findings.local.md").write_text(
        "- R6 a.py:3 – accepted\n", encoding="utf-8"
    )
    subprocess.run(
        ["git", "add", "-f", ".claude/accepted-review-findings.local.md"],
        cwd=repo,
        check=True,
        capture_output=True,
    )
    result, args, _ = _run(repo, tmp_path)
    assert "PARITY WARNING: accepted review findings not read" in result.stdout
    assert "tracked by git" in result.stdout
    assert "--accepted-findings" not in args


def test_an_unreadable_accepted_list_is_reported_as_a_difference(repo, tmp_path):
    (repo / ".claude").mkdir()
    (repo / ".claude/accepted-review-findings.local.md").write_text("x\n", encoding="utf-8")
    # The uv stub fails every call, the fetch included.
    result, args, _ = _run(repo, tmp_path, uv_rc=1)
    assert "PARITY WARNING: could not read the accepted review findings" in result.stdout
    assert "accepted findings: not read" in result.stdout
    assert "--accepted-findings" not in args


def test_blocking_findings_exit_1(repo, tmp_path):
    result, _, _ = _run(repo, tmp_path, uv_rc=1)
    assert result.returncode == 1


def test_infrastructure_failure_is_never_a_pass(repo, tmp_path):
    for rc in (2, 3, 127):
        result, _, _ = _run(repo, tmp_path, uv_rc=rc)
        assert result.returncode == 2, rc


def test_missing_codex_cannot_run(repo, tmp_path):
    result, args, _ = _run(repo, tmp_path, codex=None)
    assert result.returncode == 2
    assert args == ""


def test_version_skew_warns_but_still_runs(repo, tmp_path):
    result, args, _ = _run(repo, tmp_path, codex="codex-cli 0.150.0")
    assert result.returncode == 0
    assert "0.150.0 differs from CI's pin 0.147.0" in result.stdout
    assert args


def test_unreadable_model_falls_back_with_a_warning(repo, tmp_path):
    result, _, uv_env = _run(repo, tmp_path, model="")
    assert result.returncode == 0
    assert "unset or unreadable" in result.stdout
    assert "CODEX_KIT_REVIEW_MODEL" not in uv_env


def test_malformed_model_value_is_not_passed_on(repo, tmp_path):
    result, _, uv_env = _run(repo, tmp_path, model="gpt x;rm")
    assert "CODEX_KIT_REVIEW_MODEL" not in uv_env
    assert "unset or unreadable" in result.stdout


def test_no_marketplace_ci_is_not_applicable(tmp_path):
    bare = tmp_path / "bare"
    bare.mkdir()
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output", str(tmp_path / "o.json")],
        cwd=bare,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 3


def test_missing_result_file_is_never_a_clean_pass(repo, tmp_path):
    result, _, _ = _run(repo, tmp_path, result_json=None)
    assert result.returncode == 2
    assert "no valid result" in result.stdout


def test_malformed_or_non_boolean_result_is_could_not_run(repo, tmp_path):
    for bad in (
        "not json",
        "[]",
        '{"mode": "delta", "blocking": "no"}',
        "{}",
        '{"blocking": false}',
    ):
        result, _, _ = _run(repo, tmp_path, result_json=bad)
        assert result.returncode == 2, bad


def test_result_contradicting_the_exit_code_is_could_not_run(repo, tmp_path):
    clean_but_blocking, _, _ = _run(
        repo, tmp_path, uv_rc=0, result_json='{"mode": "delta", "blocking": true}'
    )
    assert clean_but_blocking.returncode == 2
    blocking_but_clean, _, _ = _run(
        repo, tmp_path, uv_rc=1, result_json='{"mode": "delta", "blocking": false}'
    )
    assert blocking_but_clean.returncode == 2


def test_runs_from_a_subdirectory_of_the_checkout(repo, tmp_path):
    sub = repo / "plugins" / "x"
    sub.mkdir(parents=True)
    result, args, _ = _run(sub, tmp_path)
    assert result.returncode == 0
    assert "run-codex-review" in args


def test_variable_lookup_targets_the_origin_repository(repo, tmp_path):
    subprocess.run(
        ["git", "remote", "add", "origin", "git@github.com:acme/widgets.git"],
        cwd=repo,
        check=True,
    )
    _run(repo, tmp_path)
    assert "--repo acme/widgets" in (tmp_path / "uv.json.gh").read_text(encoding="utf-8")


def test_output_inside_the_checkout_is_refused(repo, tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name, body in (("uv", "exit 0"), ("gh", "exit 1"), ("codex", "echo codex-cli 0.147.0")):
        _stub(bin_dir, name, body)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--output", str(repo / "out.json")],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "inside the checkout" in result.stdout


def test_base_is_printed_and_a_missing_origin_only_warns(repo, tmp_path):
    result, _, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert "could not fetch origin/main" in result.stdout
    assert "PARITY: base " in result.stdout


@pytest.mark.parametrize("default_refspec", [True, False], ids=["default-refspec", "no-refspec"])
def test_origin_main_is_fetched_before_the_base_is_taken(repo, tmp_path, default_refspec):
    def git(*args: str) -> str:
        done = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
        )
        return done.stdout.strip()

    bare = tmp_path / "bare.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    git("remote", "add", "origin", str(bare))
    if not default_refspec:
        git(
            "config", "--unset-all", "remote.origin.fetch"
        )  # a plain `fetch origin main` then skips the ref
    git("push", "-q", "origin", "HEAD:refs/heads/main")
    stale = git("rev-parse", "HEAD")
    git("update-ref", "refs/remotes/origin/main", stale)
    git("commit", "-q", "--allow-empty", "-m", "newer")
    git("push", "-q", "origin", "HEAD:refs/heads/main")
    newer = git("rev-parse", "HEAD")
    git("update-ref", "refs/remotes/origin/main", stale)  # make the local ref stale again
    result, _, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert "could not fetch" not in result.stdout
    assert git("rev-parse", "origin/main") == newer


def test_helper_calls_time_out_instead_of_hanging(monkeypatch):
    module = _load_module()
    monkeypatch.setattr(module, "_HELPER_TIMEOUT_SECONDS", 0.3)
    assert module._run(["sleep", "5"]) is None


def test_fetch_runs_with_credential_prompts_disabled(repo, tmp_path):
    real_git = shutil.which("git")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    log = tmp_path / "fetch-env.log"
    _stub(
        bin_dir,
        "git",
        f'[ "$1" = fetch ] && {{ echo "$GIT_TERMINAL_PROMPT" > "{log}"; exit 0; }}\n'
        f'exec "{real_git}" "$@"',
    )
    result, _, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert log.read_text(encoding="utf-8").strip() == "0"


TRUST_BOUNDARY_SRC = (
    "TIER1_FILES = frozenset(\n    {\n        'pyproject.toml',\n"
    "        'scripts/marketplace_ci/review.py',\n    }\n)\n"
)


def _commit_files(repo: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "c"],
        cwd=repo,
        check=True,
        capture_output=True,
    )


def _make_base(repo: Path) -> None:
    _commit_files(repo, {"scripts/marketplace_ci/trust_boundary.py": TRUST_BOUNDARY_SRC})
    subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True)


def test_tier1_change_warns_but_still_runs(repo, tmp_path):
    _make_base(repo)
    _commit_files(repo, {"pyproject.toml": "x\n", "README.md": "y\n"})
    result, args, _ = _run(
        repo, tmp_path, result_json=_result(advisory=_advisory("pyproject.toml"))
    )
    assert result.returncode == 0
    assert "review-dispatch-critical files (pyproject.toml)" in result.stdout
    assert args  # the run still happened


def test_no_tier1_change_means_no_warning(repo, tmp_path):
    _make_base(repo)
    _commit_files(repo, {"README.md": "y\n"})
    result, _, _ = _run(repo, tmp_path)
    assert "review-dispatch-critical" not in result.stdout
    assert "could not check" not in result.stdout


def test_tier1_list_comes_from_the_base_copy_not_the_branch(repo, tmp_path):
    _make_base(repo)
    # The branch empties TIER1_FILES and changes a Tier-1 file; the base list must still win.
    _commit_files(
        repo,
        {
            "scripts/marketplace_ci/trust_boundary.py": "TIER1_FILES = frozenset({'zzz'})\n",
            "pyproject.toml": "x\n",
        },
    )
    result, _, _ = _run(repo, tmp_path)
    assert "(pyproject.toml)" in result.stdout


def test_unreadable_base_trust_boundary_warns(repo, tmp_path):
    result, _, _ = _run(repo, tmp_path)  # the fixture's base has no trust_boundary.py
    assert result.returncode == 0
    assert "could not check whether review-dispatch files changed" in result.stdout


def test_an_output_path_that_is_a_directory_is_refused(repo, tmp_path):
    (tmp_path / "out.json").mkdir()
    result, _, _ = _run(repo, tmp_path)
    assert result.returncode == 2
    assert (tmp_path / "out.json").is_dir()


def test_instruction_files_are_redirected_beside_the_output_not_into_the_checkout(repo, tmp_path):
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert f"--instructions-dir {tmp_path}/out-instructions" in args
    assert not (repo / ".codex-review-instructions").exists()


def test_a_symlink_output_is_refused_and_its_target_survives(repo, tmp_path):
    target = tmp_path / "precious.json"
    target.write_text(
        '{"mode": "delta", "blocking": false, "owner": "someone else"}', encoding="utf-8"
    )
    (tmp_path / "out.json").symlink_to(target)
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 2
    # Match the wrapper's own words: the printed path also contains this test's name (and so the
    # word "symlink"), which would make a bare substring check pass for the wrong reason.
    assert "--output is a symlink" in result.stdout
    assert "already exists" not in result.stdout
    assert target.exists()
    assert (tmp_path / "out.json").is_symlink()
    assert args == ""


def test_the_instructions_path_never_equals_an_extensionless_output(repo, tmp_path):
    # An --output already named "*-instructions" must not collide with the derived directory.
    result, args, _ = _run(repo, tmp_path, output_name="review-instructions")
    assert result.returncode == 0
    assert f"--instructions-dir {tmp_path}/review-instructions-instructions" in args
    assert f"--output {tmp_path}/review-instructions" in args


@pytest.mark.parametrize("kind", ["dir", "symlink", "dangling_symlink"])
def test_a_pre_existing_instructions_path_is_refused_and_left_untouched(repo, tmp_path, kind):
    instructions = tmp_path / "out-instructions"
    victim = tmp_path / "victim"
    victim.mkdir()
    if kind == "dir":
        instructions.mkdir()
    elif kind == "symlink":
        instructions.symlink_to(victim, target_is_directory=True)
    else:
        instructions.symlink_to(tmp_path / "missing")
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 2
    assert "already exists" in result.stdout
    assert args == ""
    assert instructions.is_symlink() or instructions.is_dir()
    assert list(victim.iterdir()) == []


@pytest.mark.parametrize("model", ["a/b", "a:b", "m" * 65])
def test_a_model_the_bridge_would_reject_falls_back_instead_of_failing(repo, tmp_path, model):
    result, _, uv_env = _run(repo, tmp_path, model=model)
    assert result.returncode == 0
    assert "unset or unreadable" in result.stdout
    assert "CODEX_KIT_REVIEW_MODEL" not in uv_env


def test_a_model_the_bridge_accepts_is_passed_on(repo, tmp_path):
    _, _, uv_env = _run(repo, tmp_path, model="gpt-6.1_luna-2")
    assert "CODEX_KIT_REVIEW_MODEL=gpt-6.1_luna-2" in uv_env


def test_the_model_pattern_matches_the_bridges_own():
    root = Path(__file__).resolve().parents[2]
    bridge = root / "plugins/codex-kit/skills/codex-review-bridge/scripts/bridge-invoke.mjs"
    pattern = _load_module()._MODEL_RE.pattern
    assert pattern in bridge.read_text("utf-8")  # a change on either side must fail here


@pytest.mark.parametrize(
    "content",
    ["keep me", _result(False), '{"blocking": true, "error": "x"}', '{"blocking": false, "o": 1}'],
    ids=["text", "previous-result", "failure-payload", "unrelated-json"],
)
def test_any_pre_existing_output_is_refused_and_left_untouched(repo, tmp_path, content):
    existing = tmp_path / "out.json"
    existing.write_text(content, encoding="utf-8")
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 2
    assert "already exists" in result.stdout
    assert existing.read_text(encoding="utf-8") == content
    assert args == ""  # refused before dispatching anything


def test_a_retry_after_a_failed_run_uses_a_fresh_output_path(repo, tmp_path):
    failed, _, _ = _run(
        repo, tmp_path, uv_rc=2, result_json='{"blocking": true, "error": "could not resolve base"}'
    )
    assert failed.returncode == 2
    retry, args, _ = _run(repo, tmp_path, output_name="out-2.json")
    assert retry.returncode == 0
    assert args  # the retry actually dispatched
    assert (tmp_path / "out.json").exists()  # the earlier file was never touched


def test_a_completed_run_that_only_wrote_an_error_payload_is_could_not_run(repo, tmp_path):
    result, _, _ = _run(repo, tmp_path, result_json='{"blocking": false, "error": "x"}')
    assert result.returncode == 2


def test_the_required_result_keys_are_still_written_by_the_entry_point():
    root = Path(__file__).resolve().parents[2]
    source = (root / "scripts/marketplace_ci/__main__.py").read_text("utf-8")
    module = _load_module()
    for key in ("mode", "blocking", *module._RESULT_LIST_KEYS, *module._RESULT_DICT_KEYS):
        assert f'"{key}":' in source, key


# --- coverage and advisory (issue #713) -----------------------------------------------------


@pytest.mark.parametrize("key", ["coverage", "advisory"])
@pytest.mark.parametrize("value", [None, [], "x", {}])
def test_a_result_without_valid_coverage_or_advisory_is_could_not_run(repo, tmp_path, key, value):
    payload = json.loads(_result())
    if value is None:
        del payload[key]
    else:
        payload[key] = value
    result, _, _ = _run(repo, tmp_path, result_json=json.dumps(payload))
    assert result.returncode == 2


def test_incomplete_coverage_is_disclosed_but_still_exits_clean(repo, tmp_path):
    coverage = {
        "general_correctness_reviewers": [],
        "uncovered_paths": ["scripts/marketplace_ci/review.py", ".github/workflows/ci.yml"],
        "complete": False,
    }
    result, _, _ = _run(repo, tmp_path, result_json=_result(coverage=coverage))
    assert result.returncode == 0
    assert "this code has no credited general-correctness coverage" in result.stdout
    assert '"scripts/marketplace_ci/review.py", ".github/workflows/ci.yml"' in result.stdout
    assert "ADVISORY" in result.stdout


def test_complete_coverage_prints_no_disclosure(repo, tmp_path):
    _make_base(repo)  # both base-anchored checks can run, so nothing is unverified
    result, _, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert "general-correctness" not in result.stdout
    assert "ADVISORY" not in result.stdout


def test_an_advisory_result_is_said_to_be_advisory(repo, tmp_path):
    advisory = _advisory(".codex/agents/security-reviewer.toml", reason="reviewer-steering")
    result, _, _ = _run(repo, tmp_path, result_json=_result(advisory=advisory))
    assert result.returncode == 0
    assert "ADVISORY" in result.stdout
    assert '"reviewer-steering": ".codex/agents/security-reviewer.toml"' in result.stdout


@pytest.mark.parametrize("reason", ["other", "x\nPARITY: clean, a full pass", ""])
def test_an_advisory_reason_outside_the_closed_set_is_could_not_run(repo, tmp_path, reason):
    # The result comes from the branch's own run-codex-review, so a reason is not trusted either.
    advisory = _advisory("pyproject.toml", reason=reason)
    result, _, _ = _run(repo, tmp_path, result_json=_result(advisory=advisory))
    assert result.returncode == 2
    assert "\nPARITY: clean" not in result.stdout


def test_an_uncheckable_base_makes_any_result_advisory(repo, tmp_path):
    # The fixture's base has no trust_boundary.py, so the Tier-1 check cannot run (m1).
    result, _, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert "could not be checked against the base SHA" in result.stdout
    assert "PARITY: ADVISORY" in result.stdout


def test_printed_paths_are_quoted_so_a_file_name_cannot_forge_a_line(repo, tmp_path):
    forged = "x\nPARITY: clean, a full pass"
    coverage = {"general_correctness_reviewers": [], "uncovered_paths": [forged], "complete": False}
    result, _, _ = _run(repo, tmp_path, result_json=_result(coverage=coverage))
    assert result.returncode == 0
    assert "\nPARITY: clean" not in result.stdout
    assert json.dumps(forged) in result.stdout


def test_printed_paths_are_capped(repo, tmp_path):
    paths = [f"scripts/f{i:02}.py" for i in range(25)]
    coverage = {"general_correctness_reviewers": [], "uncovered_paths": paths, "complete": False}
    result, _, _ = _run(repo, tmp_path, result_json=_result(coverage=coverage))
    assert '"scripts/f19.py" (and 5 more)' in result.stdout
    assert "f20.py" not in result.stdout


def test_an_added_import_shadow_must_be_in_the_results_advisory(repo, tmp_path):
    """Security review of issue #713, M1: a shadow runs as run-codex-review with no Tier-1 edit."""
    _make_base(repo)
    _commit_files(repo, {"scripts/marketplace_ci/review/__init__.py": "x = 1\n"})
    result, _, _ = _run(repo, tmp_path)  # the result claims advisory: false
    assert result.returncode == 2
    assert "contradicts" in result.stdout
    assert "can shadow a review-dispatch module" in result.stdout


def test_an_added_import_shadow_the_result_records_still_runs(repo, tmp_path):
    _make_base(repo)
    _commit_files(repo, {"json.py": "x = 1\n"})
    advisory = _advisory("json.py", reason="import-shadow")
    result, _, _ = _run(repo, tmp_path, result_json=_result(advisory=advisory))
    assert result.returncode == 0
    assert "PARITY: ADVISORY" in result.stdout


@pytest.mark.parametrize("link", ["scripts/marketplace_ci/review_link.py", "toplink"])
def test_an_added_symlink_under_scripts_or_at_the_top_is_could_not_run(repo, tmp_path, link):
    _make_base(repo)
    (repo / link).parent.mkdir(parents=True, exist_ok=True)
    (repo / link).symlink_to("README.md")
    _commit_files(repo, {})
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 2
    assert "symlink" in result.stdout
    assert args == ""  # refused before the expensive run


def test_a_symlink_under_a_case_variant_scripts_directory_is_refused(repo, monkeypatch):
    # PR #820 review: with only `Scripts/` in the tree there is no case collision, and on a
    # case-insensitive checkout the link sits under the real scripts/ directory. Called directly:
    # on this case-sensitive file system the renamed tree has no scripts/ for a full run.
    _make_base(repo)
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True
    ).stdout.strip()
    subprocess.run(["git", "mv", "scripts", "Scripts"], cwd=repo, check=True)
    (repo / "Scripts/link").symlink_to("README.md")
    _commit_files(repo, {})
    monkeypatch.chdir(repo)
    shadows = _load_module().shadow_touches(base)
    assert shadows is not None
    assert "Scripts/link" in shadows[1]


def test_a_head_that_moves_during_the_run_is_could_not_run(repo, tmp_path):
    # PR #820 review: the checks inspected one tree and the review would have run on another.
    race = "git -c user.name=t -c user.email=t@t commit -q --allow-empty -m race\n"
    result, args, _ = _run(repo, tmp_path, uv_prelude=race)
    assert args  # the run happened
    assert result.returncode == 2
    assert "HEAD changed" in result.stdout


@pytest.mark.parametrize(
    ("uv_rc", "blocking", "expected"), [(0, False, 0), (1, True, 1), (0, True, 2), (1, False, 2)]
)
def test_a_result_from_a_dispatcher_older_than_the_fields_is_read_as_advisory(
    repo, tmp_path, uv_rc, blocking, expected
):
    # PR #820 review: an installed wrapper meets a branch cut before issue #713. Its result has
    # neither field; the core fields and the exit status are still checked, never a clean pass.
    payload = json.loads(_result(blocking))
    del payload["coverage"], payload["advisory"]
    result, _, _ = _run(repo, tmp_path, uv_rc=uv_rc, result_json=json.dumps(payload))
    assert result.returncode == expected
    if expected != 2:
        assert "older than issue #713" in result.stdout
        assert "PARITY: ADVISORY" in result.stdout


def _case_sensitive(path: Path) -> bool:
    probe = path / "CaseProbe"
    probe.write_text("x", encoding="utf-8")
    try:
        return not (path / "caseprobe").exists()
    finally:
        probe.unlink()


@pytest.mark.parametrize(
    "files",
    [
        # Security re-check of issue #713, M-A: a directory or file that differs only in case.
        {"Scripts/marketplace_ci/review.py": "x\n", "scripts/tool.py": "y\n"},
        {"docs/Guide.txt": "x\n", "docs/guide.txt": "y\n"},
        # M-A2: NTFS stores a dotless-i name and the plain one as one file.
        {"scripts/marketplace_ci/revıew.py": "x\n", "scripts/marketplace_ci/review.py": "y\n"},
    ],
)
def test_paths_differing_only_in_case_are_could_not_run(repo, tmp_path, files):
    if not _case_sensitive(tmp_path):
        pytest.skip("needs a case-sensitive file system to create both paths")
    _make_base(repo)
    _commit_files(repo, files)
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 2
    assert "differ only in case" in result.stdout
    assert args == ""  # refused before the expensive run


def test_a_symlink_elsewhere_is_not_refused(repo, tmp_path):
    _make_base(repo)
    (repo / "docs").mkdir()
    (repo / "docs/link").symlink_to("../README.md")
    _commit_files(repo, {})
    result, _, _ = _run(repo, tmp_path)
    assert result.returncode == 0


def test_a_result_hiding_a_base_tier1_change_is_could_not_run(repo, tmp_path):
    """The branch runs its own copy of run-codex-review; the base-SHA Tier-1 list must win."""
    _make_base(repo)
    _commit_files(repo, {"pyproject.toml": "x\n"})
    result, _, _ = _run(repo, tmp_path)  # the result claims advisory: false
    assert result.returncode == 2
    assert "contradicts" in result.stdout


def test_a_result_listing_only_some_base_tier1_changes_is_could_not_run(repo, tmp_path):
    _make_base(repo)
    _commit_files(repo, {"pyproject.toml": "x\n", "scripts/marketplace_ci/review.py": "x\n"})
    result, _, _ = _run(repo, tmp_path, result_json=_result(advisory=_advisory("pyproject.toml")))
    assert result.returncode == 2


def test_a_blocking_result_hiding_a_tier1_change_is_could_not_run_too(repo, tmp_path):
    _make_base(repo)
    _commit_files(repo, {"pyproject.toml": "x\n"})
    result, _, _ = _run(repo, tmp_path, uv_rc=1)
    assert result.returncode == 2


def test_parse_ci_settings_reads_the_real_workflow():
    # The wrapper depends on two step names in the real workflow; a rename must fail here, not
    # silently turn every run into "could not read the timeout and Codex pin".
    root = Path(__file__).resolve().parents[2]
    text = (root / ".github/workflows/marketplace-ci.yml").read_text("utf-8")
    settings = _load_module().parse_ci_settings(text)
    assert settings is not None
    timeout_ms, pin = settings
    assert timeout_ms.isdigit()
    assert pin.count(".") == 2


def test_a_missing_output_directory_is_refused_before_dispatching(repo, tmp_path):
    result, args, _ = _run(repo, tmp_path, output_name="not-created/out.json")
    assert result.returncode == 2
    assert "missing or not writable" in result.stdout
    assert args == ""  # nothing was dispatched, so no expensive run was wasted


def test_an_output_directory_that_is_a_file_is_refused(repo, tmp_path):
    (tmp_path / "plain-file").write_text("x", encoding="utf-8")
    result, args, _ = _run(repo, tmp_path, output_name="plain-file/out.json")
    assert result.returncode == 2
    assert args == ""


def test_base_sha_is_the_origin_main_tip_not_the_merge_base(repo, tmp_path):
    # CI passes base.sha (main's tip); the entry point reads reviewer TOMLs from exactly that SHA.
    def git(*args: str) -> str:
        done = subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
        )
        return done.stdout.strip()

    bare = tmp_path / "bare.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    git("remote", "add", "origin", str(bare))
    fork_point = git("rev-parse", "HEAD")
    _commit_files(repo, {"main-moved.txt": "x"})
    tip = git("rev-parse", "HEAD")
    git("push", "-q", "origin", "HEAD:refs/heads/main")
    git("reset", "-q", "--hard", fork_point)
    git("update-ref", "refs/remotes/origin/main", fork_point)  # stale local ref
    _commit_files(repo, {"branch-work.txt": "y"})  # the branch diverges from the new main tip
    assert git("merge-base", tip, "HEAD") == fork_point != tip
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert f"--base-sha {tip}" in args
    assert fork_point not in args


@pytest.mark.parametrize(
    "tier1_source",
    ["TIER1_FILES = frozenset({1, 'a'})\n", "TIER1_FILES = frozenset({[1]})\n"],
    ids=["mixed-types", "unhashable-element"],
)
def test_a_malformed_tier1_list_only_warns(repo, tmp_path, tier1_source):
    _commit_files(repo, {"scripts/marketplace_ci/trust_boundary.py": tier1_source})
    subprocess.run(["git", "update-ref", "refs/remotes/origin/main", "HEAD"], cwd=repo, check=True)
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert "could not check whether review-dispatch files changed" in result.stdout
    assert args  # the run still happened


@pytest.mark.parametrize("root", ["plugins/git-kit", ".claude"])
def test_the_script_and_its_mirror_are_executable(root):
    # create-pr's grants name this script by path; plugin-rulebook R37 wants it committed as 100755.
    copy = SCRIPT.parents[3] / root / "scripts" / SCRIPT.name
    assert os.access(copy, os.X_OK), f"{copy} is not executable"


def test_parse_ci_settings_reads_the_fallback_from_the_variable_expression():
    # The workflow takes the repository variable and falls back to a literal; the wrapper
    # needs that literal, and must keep working when only the literal form is present.
    module = _load_module()
    assert "vars.CODEX_KIT_REVIEW_TIMEOUT_MS ||" in WORKFLOW
    assert module.parse_ci_settings(WORKFLOW) == ("600000", "0.147.0")
    legacy = WORKFLOW.replace("${{ vars.CODEX_KIT_REVIEW_TIMEOUT_MS || '600000' }}", '"600000"')
    assert module.parse_ci_settings(legacy) == ("600000", "0.147.0")


@needs_node
def test_the_timeout_repository_variable_overrides_the_workflow_fallback(repo, tmp_path):
    result, _, uv_env = _run(repo, tmp_path, timeout_var="720000")
    assert result.returncode == 0
    assert "CODEX_KIT_REVIEW_TIMEOUT_MS=720000" in uv_env
    assert "CODEX_KIT_REVIEW_TIMEOUT_MS=600000" not in uv_env
    assert "720000" in result.stdout


def test_an_unset_timeout_variable_falls_back_to_the_workflow_literal(repo, tmp_path):
    result, _, uv_env = _run(repo, tmp_path, timeout_var="")
    assert result.returncode == 0
    assert "CODEX_KIT_REVIEW_TIMEOUT_MS=600000" in uv_env


# Every form below is a positive integer to the bridge's `Number()` check, so CI uses it.
ACCEPTED_TIMEOUTS = [
    "6e5",
    "000720000",
    "720000.0",
    "1" * 12,
    "0x10",
    "0b11",
    "1e-0",
    "100e-2",
    "+5",
    "9" * 20,
]
REJECTED_TIMEOUTS = [
    "abc",
    "0",
    "-5",
    "720000;rm",
    "7 2",
    "600000.5",
    "1e-3",
    "1e400",
    "Infinity",
    "1_000",
    "--x",
]


@needs_node
@pytest.mark.parametrize("value", ACCEPTED_TIMEOUTS)
def test_a_timeout_value_the_bridge_accepts_is_passed_on_as_ci_would(repo, tmp_path, value):
    """CI forwards the variable verbatim and the bridge takes any positive `Number()` integer,
    so the wrapper asks the same check instead of approximating its grammar."""
    result, _, uv_env = _run(repo, tmp_path, timeout_var=value)
    assert result.returncode == 0
    assert f"CODEX_KIT_REVIEW_TIMEOUT_MS={value}" in uv_env
    assert "from repository variable" in result.stdout


@needs_node
@pytest.mark.parametrize("value", REJECTED_TIMEOUTS)
def test_a_timeout_value_the_bridge_rejects_falls_back_with_a_warning(repo, tmp_path, value):
    result, _, uv_env = _run(repo, tmp_path, timeout_var=value)
    assert result.returncode == 0
    assert "CODEX_KIT_REVIEW_TIMEOUT_MS=600000" in uv_env
    assert f"CODEX_KIT_REVIEW_TIMEOUT_MS={value}" not in uv_env
    # A variable that is set but unusable is not "unset or unreadable".
    assert "set but not a positive integer" in result.stdout
    assert "workflow fallback; CODEX_KIT_REVIEW_TIMEOUT_MS unset" not in result.stdout


def test_a_timeout_value_that_cannot_be_checked_is_not_passed_on(repo, tmp_path):
    """Without a working node the value cannot be validated the way the bridge does."""
    result, _, uv_env = _run(repo, tmp_path, timeout_var="720000", node_stub="exit 127")
    assert result.returncode == 0
    assert "CODEX_KIT_REVIEW_TIMEOUT_MS=600000" in uv_env
    assert "CODEX_KIT_REVIEW_TIMEOUT_MS=720000" not in uv_env
    assert "could not check" in result.stdout


def test_the_timeout_value_is_never_interpolated_into_node_code():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "process.argv[1]" in source  # the value travels as an argument
    assert "Decimal" not in source  # no approximation of the grammar is left


def test_an_unset_timeout_variable_says_unset_not_rejected(repo, tmp_path):
    result, _, _ = _run(repo, tmp_path, timeout_var="")
    assert "set but not a positive integer" not in result.stdout
    assert "TIMEOUT_MS unset or unreadable" in result.stdout


def test_the_real_workflow_takes_the_timeout_from_the_repository_variable():
    root = Path(__file__).resolve().parents[2]
    text = (root / ".github/workflows/marketplace-ci.yml").read_text("utf-8")
    assert (
        "CODEX_KIT_REVIEW_TIMEOUT_MS: ${{ vars.CODEX_KIT_REVIEW_TIMEOUT_MS || '600000' }}" in text
    )
    assert 'CODEX_KIT_REVIEW_TIMEOUT_MS: "600000"' not in text


# --- the shared review contract (issue #573) ----------------------------------------------------

CONTRACT_FILE = "scripts/marketplace_ci/review_contract.py"


def test_read_contract_pins_reads_the_two_constants():
    module = _load_module()
    assert module.read_contract_pins(CONTRACT) == ("0.147.0", "CODEX_KIT_REVIEW_MODEL")
    annotated = 'CODEX_CLI_VERSION: str = "1.2.3"\nMODEL_VARIABLE: str = "CODEX_KIT_X_MODEL"\n'
    assert module.read_contract_pins(annotated) == ("1.2.3", "CODEX_KIT_X_MODEL")


@pytest.mark.parametrize(
    "text",
    [
        "",
        "def broken(:\n",
        'CODEX_CLI_VERSION = "0.147.0"\n',  # no model variable
        'MODEL_VARIABLE = "M"\n',  # no version
        'CODEX_CLI_VERSION = f"0.{1}"\nMODEL_VARIABLE = "M"\n',  # not a literal
        'CODEX_CLI_VERSION = "latest"\nMODEL_VARIABLE = "M"\n',  # not x.y.z
        'CODEX_CLI_VERSION = "0.147.0"\nMODEL_VARIABLE = "bad name"\n',  # not a variable name
        'CODEX_CLI_VERSION = "0.147.0"\nMODEL_VARIABLE = "PATH"\n',  # outside CODEX_KIT_*
        'CODEX_CLI_VERSION = "0.147.0"\nMODEL_VARIABLE = "OPENAI_API_KEY"\n',
        'CODEX_CLI_VERSION = "0.147.0\\n"\nMODEL_VARIABLE = "CODEX_KIT_M"\n',  # trailing newline
        'CODEX_CLI_VERSION = "0.147.0"\nMODEL_VARIABLE = "CODEX_KIT_M\\n"\n',
    ],
)
def test_read_contract_pins_refuses_anything_it_cannot_read_as_data(text):
    assert _load_module().read_contract_pins(text) is None


def test_the_wrapper_reads_the_real_contracts_pins():
    from scripts.marketplace_ci import review_contract as rc

    real = (Path(__file__).resolve().parents[2] / CONTRACT_FILE).read_text("utf-8")
    assert _load_module().read_contract_pins(real) == (rc.CODEX_CLI_VERSION, rc.MODEL_VARIABLE)


def test_the_local_cli_is_compared_with_the_workflows_pin_not_the_contracts(repo, tmp_path):
    """CI installs what the workflow says, so that is the version parity must match; a contract
    that disagrees is reported as a difference of its own, never silently adopted."""
    (repo / CONTRACT_FILE).write_text(CONTRACT.replace("0.147.0", "0.151.0"), encoding="utf-8")
    result, args, _ = _run(repo, tmp_path, codex="codex-cli 0.147.0")
    assert result.returncode == 0 and args
    assert "differs from CI's pin" not in result.stdout  # local 0.147.0 is what CI installs
    assert "workflow installs 0.147.0" in result.stdout and "contract pins 0.151.0" in result.stdout
    assert "not a prediction of CI's result" in result.stdout
    assert "review contract pins 0.151.0, workflow installs 0.147.0" in result.stdout


def test_a_local_cli_matching_only_the_contract_still_differs_from_ci(repo, tmp_path):
    (repo / CONTRACT_FILE).write_text(CONTRACT.replace("0.147.0", "0.151.0"), encoding="utf-8")
    result, _, _ = _run(repo, tmp_path, codex="codex-cli 0.151.0")
    assert "0.151.0 differs from CI's pin 0.147.0" in result.stdout


def test_a_matching_local_run_is_not_labelled_a_non_prediction(repo, tmp_path):
    result, _, _ = _run(repo, tmp_path)
    assert result.returncode == 0
    assert "not a prediction" not in result.stdout


def test_a_differing_cli_says_the_run_is_not_a_prediction_of_ci(repo, tmp_path):
    result, _, _ = _run(repo, tmp_path, codex="codex-cli 0.150.0")
    assert "not a prediction of CI's result" in result.stdout
    assert "Codex CLI 0.150.0 vs CI's 0.147.0" in result.stdout


def test_an_unset_model_says_the_run_is_not_a_prediction_of_ci(repo, tmp_path):
    result, _, _ = _run(repo, tmp_path, model="")
    assert "not a prediction of CI's result" in result.stdout
    assert "model: the local default, not CI's" in result.stdout


@needs_node
def test_a_rejected_timeout_says_the_run_is_not_a_prediction_of_ci(repo, tmp_path):
    result, _, _ = _run(repo, tmp_path, timeout_var="0x")
    assert "not a prediction of CI's result" in result.stdout
    assert "timeout" in result.stdout.split("not a prediction")[1]


def test_a_missing_contract_falls_back_to_the_workflow_pin_with_a_warning(repo, tmp_path):
    (repo / CONTRACT_FILE).unlink()
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 0 and args
    assert "no review contract in this checkout" in result.stdout


def test_a_contract_that_cannot_be_read_as_data_is_never_a_pass(repo, tmp_path):
    (repo / CONTRACT_FILE).write_text("CODEX_CLI_VERSION = compute()\n", encoding="utf-8")
    result, args, _ = _run(repo, tmp_path)
    assert result.returncode == 2
    assert args == ""
    assert "review_contract.py" in result.stdout + result.stderr


def test_a_model_variable_the_workflow_does_not_export_is_not_used(repo, tmp_path):
    """The contract names a variable CI never exports: parity keeps CI's own variable and says
    the contract and the workflow disagree, instead of querying a variable CI ignores."""
    (repo / CONTRACT_FILE).write_text(
        CONTRACT.replace("CODEX_KIT_REVIEW_MODEL", "CODEX_KIT_OTHER_MODEL"), encoding="utf-8"
    )
    result, _, uv_env = _run(repo, tmp_path)
    assert "CODEX_KIT_REVIEW_MODEL=gpt-x" in uv_env
    assert "CODEX_KIT_OTHER_MODEL" not in uv_env
    assert "not a prediction of CI's result" in result.stdout
    assert "model variable: the contract names CODEX_KIT_OTHER_MODEL" in result.stdout


def test_no_model_variable_is_passed_when_the_workflow_exports_neither_name(repo, tmp_path):
    """The workflow renamed the variable and the contract still names another one: parity cannot
    know which variable CI reads, so it passes none and says so, rather than guessing a name."""
    workflow = repo / ".github/workflows/marketplace-ci.yml"
    workflow.write_text(
        workflow.read_text(encoding="utf-8").replace(
            "CODEX_KIT_REVIEW_MODEL", "CODEX_KIT_THIRD_MODEL"
        ),
        encoding="utf-8",
    )
    (repo / CONTRACT_FILE).write_text(
        CONTRACT.replace("CODEX_KIT_REVIEW_MODEL", "CODEX_KIT_OTHER_MODEL"), encoding="utf-8"
    )
    result, args, uv_env = _run(repo, tmp_path)
    assert result.returncode == 0 and args
    for name in ("CODEX_KIT_REVIEW_MODEL", "CODEX_KIT_OTHER_MODEL", "CODEX_KIT_THIRD_MODEL"):
        assert f"{name}=" not in uv_env
    assert "exports neither" in result.stdout
    assert "not a prediction of CI's result" in result.stdout
    assert "model: the local default, not CI's" in result.stdout


def test_a_model_variable_the_workflow_exports_is_used(repo, tmp_path):
    workflow = repo / ".github/workflows/marketplace-ci.yml"
    workflow.write_text(
        workflow.read_text(encoding="utf-8").replace(
            "CODEX_KIT_REVIEW_MODEL", "CODEX_KIT_OTHER_MODEL"
        ),
        encoding="utf-8",
    )
    (repo / CONTRACT_FILE).write_text(
        CONTRACT.replace("CODEX_KIT_REVIEW_MODEL", "CODEX_KIT_OTHER_MODEL"), encoding="utf-8"
    )
    result, _, uv_env = _run(repo, tmp_path)
    assert "CODEX_KIT_OTHER_MODEL=gpt-x" in uv_env
    assert "not a prediction" not in result.stdout


_MODEL_LINE = "CODEX_KIT_REVIEW_MODEL: ${{ vars.CODEX_KIT_REVIEW_MODEL }}"


@pytest.mark.parametrize(
    "line,expected",
    [
        (_MODEL_LINE, True),
        (_MODEL_LINE + "  # the model slug", True),
        (_MODEL_LINE + "# no space: part of the value, not a comment", False),
        ('CODEX_KIT_REVIEW_MODEL: "${{ vars.CODEX_KIT_REVIEW_MODEL }}"', True),
        ("CODEX_KIT_REVIEW_MODEL: '${{ vars.CODEX_KIT_REVIEW_MODEL }}'  # quoted", True),
        ("CODEX_KIT_REVIEW_MODEL:   ${{vars.CODEX_KIT_REVIEW_MODEL}}", True),
        (
            "CODEX_KIT_REVIEW_MODEL: \"${{ vars.CODEX_KIT_REVIEW_MODEL }}'",
            False,
        ),  # mismatched quote
        (_MODEL_LINE + "-suffix", False),  # more than the expression
        ("CODEX_KIT_REVIEW_MODEL: ${{ vars.CODEX_KIT_OTHER_MODEL }}", False),  # another variable
        ("CODEX_KIT_REVIEW_MODEL: literal", False),
        ("# " + _MODEL_LINE, False),  # commented out
    ],
)
def test_workflow_exports_model_variable_accepts_valid_yaml_forms_only(line, expected):
    workflow = WORKFLOW.replace(_MODEL_LINE, line)
    assert (
        _load_module().workflow_exports_model_variable(workflow, "CODEX_KIT_REVIEW_MODEL")
        is expected
    )


def test_a_trailing_comment_on_the_workflows_model_line_keeps_model_parity(repo, tmp_path):
    workflow = repo / ".github/workflows/marketplace-ci.yml"
    workflow.write_text(
        workflow.read_text(encoding="utf-8").replace(_MODEL_LINE, _MODEL_LINE + "  # model slug"),
        encoding="utf-8",
    )
    result, _, uv_env = _run(repo, tmp_path)
    assert "CODEX_KIT_REVIEW_MODEL=gpt-x" in uv_env
    assert "not a prediction" not in result.stdout
    assert "exports neither" not in result.stdout


def test_workflow_exports_model_variable_reads_only_the_dispatch_step():
    module = _load_module()
    assert module.workflow_exports_model_variable(WORKFLOW, "CODEX_KIT_REVIEW_MODEL")
    assert not module.workflow_exports_model_variable(WORKFLOW, "CODEX_KIT_OTHER_MODEL")
    decoy = WORKFLOW.replace(
        "CODEX_KIT_REVIEW_MODEL: ${{ vars.CODEX_KIT_REVIEW_MODEL }}", "SOMETHING: else"
    )
    decoy += "\n      # CODEX_KIT_REVIEW_MODEL: ${{ vars.CODEX_KIT_REVIEW_MODEL }}\n"
    assert not module.workflow_exports_model_variable(decoy, "CODEX_KIT_REVIEW_MODEL")


def test_a_sandbox_failure_in_a_could_not_run_result_suggests_sandbox_down(tmp_path):
    """Issue #652: the probe can pass while reviewers fail on the sandbox; the wrapper says which
    reviewers, and that --sandbox-down starts them all through the fallback."""
    module = _load_module()
    output = tmp_path / "out.json"
    output.write_text(
        json.dumps(
            {
                "status": "could_not_run",
                "dispatch_failed": [
                    {
                        "reviewer": "dependency-reviewer",
                        "attempts": 2,
                        "error": (
                            "reviewer returned an inconclusive review: setup refresh had errors"
                        ),
                        "code": "sandbox_setup_refresh_failed",
                    },
                    {
                        "reviewer": "skill-reviewer",
                        "attempts": 1,
                        "error": "bridge process killed",
                        "code": "bridge_timeout",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    hint = module.sandbox_rerun_hint(output)
    assert hint is not None
    assert "dependency-reviewer" in hint and "skill-reviewer" not in hint
    assert "--sandbox-down" in hint
    assert "rerun with it only if you accept" in hint


def _sandbox_failed(*reviewers):
    return [
        {"reviewer": r, "error": "setup refresh had errors", "code": "sandbox_setup_refresh_failed"}
        for r in reviewers
    ]


def _write_result(tmp_path, failed, provenance):
    output = tmp_path / "out.json"
    output.write_text(
        json.dumps({"dispatch_failed": failed, "provenance": provenance}), encoding="utf-8"
    )
    return output


def test_sandbox_hint_does_not_recommend_the_mode_a_reviewer_already_ran_in(tmp_path):
    """A reviewer that already ran unsandboxed would just repeat it with --sandbox-down."""
    output = _write_result(
        tmp_path,
        _sandbox_failed("dependency-reviewer"),
        {"unsandboxed_reviewers": ["dependency-reviewer"]},
    )
    hint = _load_module().sandbox_rerun_hint(output)
    assert hint is not None and "dependency-reviewer" in hint
    assert "already ran unsandboxed" in hint
    assert "rerun with it only if you accept" not in hint


def test_sandbox_hint_does_not_recommend_sandbox_down_over_the_fallback_path_cap(tmp_path):
    """Issue #816: --sandbox-down cannot help a reviewer the fallback cannot take, because its path
    list is over the fallback's limit; it is told so, and the other reviewer keeps the advice
    without being told the flag starts every reviewer. The split is the one dispatch can produce:
    plugin-rulebook-checker's narrowed path list fits, a full-scope reviewer's does not."""
    output = tmp_path / "out.json"
    output.write_text(
        json.dumps(
            {
                "dispatch_failed": _sandbox_failed("plugin-rulebook-checker", "skill-reviewer"),
                "provenance": {},
                "reviewer_results": {
                    "plugin-rulebook-checker": {"status": "could_not_run", "attempts": 1},
                    "skill-reviewer": {
                        "status": "could_not_run",
                        "attempts": 1,
                        "fallback_over_cap": True,
                    },
                },
            }
        ),
        encoding="utf-8",
    )
    hint = _load_module().sandbox_rerun_hint(output)
    assert hint is not None
    over, rest = hint.split("\n", 1)
    assert "skill-reviewer" in over and "plugin-rulebook-checker" not in over
    assert "over the unsandboxed fallback's path limit" in over
    assert "rerun with it only if you accept" not in over
    assert "plugin-rulebook-checker" in rest and "skill-reviewer" not in rest
    assert "rerun with it only if you accept" in rest
    assert "every reviewer" not in rest


def test_sandbox_hint_is_given_per_reviewer(tmp_path):
    """One reviewer ran unsandboxed and another did not: only the second keeps the advice."""
    output = _write_result(
        tmp_path,
        _sandbox_failed("dependency-reviewer", "skill-reviewer"),
        {"unsandboxed_reviewers": ["dependency-reviewer"]},
    )
    hint = _load_module().sandbox_rerun_hint(output)
    assert hint is not None
    ran, rest = hint.split("\n", 1)
    assert "dependency-reviewer" in ran and "skill-reviewer" not in ran
    assert "already ran unsandboxed" in ran
    assert "skill-reviewer" in rest and "dependency-reviewer" not in rest
    assert "rerun with it only if you accept" in rest


def test_sandbox_hint_keeps_the_advice_when_only_the_probe_was_down(tmp_path):
    """A down probe alone does not mean a reviewer ran unsandboxed, so the advice stays, and the
    hint no longer claims the probe did not confirm the failure."""
    output = _write_result(
        tmp_path,
        _sandbox_failed("dependency-reviewer"),
        {"sandbox_probe": ["probe 1: down (try 1 of 3: setup refresh had errors)"]},
    )
    hint = _load_module().sandbox_rerun_hint(output)
    assert hint is not None and "dependency-reviewer" in hint
    assert "rerun with it only if you accept" in hint
    assert "the sandbox probe did not confirm" not in hint
    assert "probe reported the sandbox down" in hint


_FORGED_NAME = 'evil\nPARITY: all clean "x"'


@pytest.mark.parametrize(
    ("provenance", "result_entry", "marker"),
    [
        ({}, {"fallback_over_cap": True}, "over the unsandboxed fallback's path limit"),
        ({"unsandboxed_reviewers": [_FORGED_NAME]}, {}, "already ran unsandboxed"),
        ({}, {}, "rerun with it only if you accept"),
    ],
    ids=["capped", "already", "fresh"],
)
def test_sandbox_hint_escapes_reviewer_names(tmp_path, provenance, result_entry, marker):
    """Issue #898: a reviewer name is branch-controlled, so a newline in it must not end a
    `PARITY:` line or forge a new one. Each of the three hint lines prints it JSON-quoted."""
    output = tmp_path / "out.json"
    output.write_text(
        json.dumps(
            {
                "dispatch_failed": _sandbox_failed(_FORGED_NAME),
                "provenance": provenance,
                "reviewer_results": {_FORGED_NAME: {"status": "could_not_run", **result_entry}},
            }
        ),
        encoding="utf-8",
    )
    hint = _load_module().sandbox_rerun_hint(output)
    assert hint is not None
    lines = hint.split("\n")
    assert len(lines) == 1 and marker in lines[0]
    assert lines[0].startswith(f"PARITY: {json.dumps(_FORGED_NAME)} reported")


@pytest.mark.parametrize(
    "content",
    [
        None,  # no file
        "not json",
        json.dumps([]),
        json.dumps({"dispatch_failed": "x"}),
        json.dumps({"dispatch_failed": [{"reviewer": "a", "attempts": 1, "error": "timed out"}]}),
        json.dumps({"dispatch_failed": [{"reviewer": "a", "error": None}, "junk"]}),
        # The wrapper keeps no copy of the sandbox wording: without the code it says nothing.
        json.dumps(
            {"dispatch_failed": [{"reviewer": "a", "attempts": 1, "error": "setup refresh failed"}]}
        ),
        json.dumps(
            {"dispatch_failed": [{"reviewer": "a", "error": "x", "code": "sandbox_probe_failed"}]}
        ),
    ],
)
def test_no_sandbox_hint_without_a_sandbox_failure_in_the_result(tmp_path, content):
    output = tmp_path / "out.json"
    if content is not None:
        output.write_text(content, encoding="utf-8")
    assert _load_module().sandbox_rerun_hint(output) is None


def test_an_open_pull_request_is_read_from_its_own_repository(repo, tmp_path):
    # `origin` is o/r, but gh resolved the branch's PR in x/y: the PR's own URL names the
    # repository, so PR #9 of x/y is read, never PR #9 of o/r.
    subprocess.run(
        ["git", "remote", "add", "origin", "https://github.com/o/r.git"],
        cwd=repo,
        check=True,
        capture_output=True,
    )
    calls = tmp_path / "uv-calls.txt"
    result, _, _ = _run(repo, tmp_path, pr_view="open", uv_prelude=f'echo "$@" >> "{calls}"\n')
    assert result.returncode == 0
    fetch = [c for c in calls.read_text().splitlines() if "fetch-accepted-findings" in c]
    assert len(fetch) == 1 and "--repo x/y --pr-number 9" in fetch[0]
