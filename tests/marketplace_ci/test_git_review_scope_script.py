"""git-kit's git-review-scope.py narrows a review diff and always says what it left out (#541).

Pure `plan_scope` cases use in-memory fakes; the end-to-end cases run the script against a real
temporary git repository.
"""

import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

# The markers below say which mechanism a skipped test needs, so a Windows skip is a stated gap and
# not a blanket one (#655).
needs_mode_bits = pytest.mark.skipif(
    os.name == "nt", reason="asserts POSIX mode bits (0600/0700/0770); NTFS reports 0666"
)
needs_posix_names = pytest.mark.skipif(
    os.name == "nt", reason="needs case-distinct or ':' file names, which Windows does not allow"
)
needs_unmangled_args = pytest.mark.skipif(
    os.name == "nt",
    reason="Git Bash rewrites a POSIX-looking argument such as --output=/x into a Windows path",
)
# Git Bash invents mode bits and git-review-run-dir.sh replaces the 0700 check there (#637), so a
# chmod "loose" directory is not refused on Windows. Windows also cuts an argument at its first
# newline, so the helpers' newline checks cannot be reached through argv.
WINDOWS = os.name == "nt"


def _argv_safe(cases):
    """Drop the cases whose argument holds a newline where Windows would cut it."""
    if not WINDOWS:
        return cases
    return [case for case in cases if not any("\n" in arg for arg in case)]


needs_symlinks = pytest.mark.needs_symlinks  # the skip rule lives in conftest.py
# Resolved through PATH, as test_git_review_run_dir.py does: a bare "bash" reaches Windows process
# creation, which searches System32 first and finds WSL's bash instead of Git Bash.
BASH = shutil.which("bash") or "bash"
SCRIPT = Path(__file__).resolve().parents[2] / "plugins/git-kit/scripts/git-review-scope.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("git_review_scope", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["git_review_scope"] = module
    spec.loader.exec_module(module)
    return module


M = _load_module()

SYNC = {
    "plugin_mirrors": ["git-kit"],
    "scripts_mirrors": ["git-kit"],
    "exceptions": set(),
}


def _config(**overrides):
    config = M.load_config(None, None, False)
    config.update(overrides)
    return config


def _plan(files, *, tree=None, config=None, sizes=None, **kwargs):
    tree = {f: b"x" for f in files} if tree is None else tree
    sizes = sizes or {}
    return M.plan_scope(
        files,
        config or _config(),
        kwargs.pop("sync", SYNC),
        read=lambda p: tree.get(p),
        diff_size=lambda p: sizes.get(p, 100),
        base="mb",
        **kwargs,
    )


def _reasons(manifest):
    return {e["path"]: e["reason"] for e in manifest["excluded"]}


# --- mirror collapsing -------------------------------------------------------------------------


def test_identical_claude_mirror_collapses_to_canonical():
    tree = {
        "plugins/git-kit/skills/a/SKILL.md": b"same",
        ".claude/skills/a/SKILL.md": b"same",
    }
    manifest = _plan(list(tree), tree=tree)
    assert _reasons(manifest) == {".claude/skills/a/SKILL.md": "mirror-identical"}
    assert [f["path"] for f in manifest["files"]] == ["plugins/git-kit/skills/a/SKILL.md"]


def _mirror_plan(mirror_mode, canonical_mode):
    tree = {".claude/scripts/run.sh": b"same", "plugins/git-kit/scripts/run.sh": b"same"}
    modes = {
        ".claude/scripts/run.sh": mirror_mode,
        "plugins/git-kit/scripts/run.sh": canonical_mode,
    }
    return _plan(
        [".claude/scripts/run.sh"],
        tree=tree,
        base_read=lambda p: tree.get(p),
        fingerprint=lambda p: f"file:{modes[p]}:h",
    )


def test_a_mirror_whose_only_change_is_its_executable_bit_is_still_reviewed():
    manifest = _mirror_plan("x", "-")
    assert manifest["excluded"] == []
    assert [f["path"] for f in manifest["files"]] == [".claude/scripts/run.sh"]


def test_a_mirror_with_the_same_mode_as_its_canonical_still_collapses():
    for mode in ("x", "-"):
        manifest = _mirror_plan(mode, mode)
        assert _reasons(manifest) == {".claude/scripts/run.sh": "mirror-identical"}


def test_differing_mirror_is_kept_because_drift_is_a_finding():
    tree = {
        "plugins/git-kit/skills/a/SKILL.md": b"canonical",
        ".claude/skills/a/SKILL.md": b"drifted",
    }
    manifest = _plan(list(tree), tree=tree)
    assert manifest["excluded"] == []
    assert len(manifest["files"]) == 2


def test_mirror_without_canonical_is_kept():
    tree = {".claude/skills/orphan/SKILL.md": b"x"}
    assert _plan(list(tree), tree=tree)["excluded"] == []


def test_divergence_exception_is_never_collapsed():
    tree = {"plugins/git-kit/skills/a/SKILL.md": b"s", ".claude/skills/a/SKILL.md": b"s"}
    sync = dict(SYNC, exceptions={".claude/skills/a/SKILL.md"})
    assert _plan(list(tree), tree=tree, sync=sync)["excluded"] == []


def test_scripts_mirror_uses_scripts_mirrors_list():
    tree = {"plugins/git-kit/scripts/x.py": b"s", ".claude/scripts/x.py": b"s"}
    assert _reasons(_plan(list(tree), tree=tree)) == {".claude/scripts/x.py": "mirror-identical"}
    other = dict(SYNC, scripts_mirrors=[])
    assert _plan(list(tree), tree=tree, sync=other)["excluded"] == []


def test_agents_skill_export_collapses_through_the_claude_copy():
    tree = {
        "plugins/git-kit/skills/a/SKILL.md": b"s",
        ".claude/skills/a/SKILL.md": b"s",
        ".agents/skills/a/SKILL.md": b"s",
    }
    reasons = _reasons(_plan(list(tree), tree=tree))
    assert reasons[".agents/skills/a/SKILL.md"] == "mirror-identical"


def test_codex_agent_export_is_never_collapsed_even_with_its_source_in_the_diff():
    tree = {".claude/agents/r.md": b"a", ".codex/agents/r.toml": b"forged"}
    manifest = _plan(list(tree), tree=tree)
    assert manifest["excluded"] == []
    assert ".codex/agents/r.toml" in [f["path"] for f in manifest["files"]]


def test_manifest_reports_the_slice_size_the_skill_batches_by():
    manifest = _plan(["a.py"], tree={"a.py": b"1"})
    assert manifest["max_slice_bytes"] == M.DEFAULT_MAX_SLICE_BYTES


def test_symlink_or_deleted_mirror_is_never_collapsed():
    tree = {"plugins/git-kit/skills/a/SKILL.md": b"s"}  # mirror absent from tree: reader gives None
    assert _plan([".claude/skills/a/SKILL.md"], tree=tree)["excluded"] == []


# --- configured exclusions ---------------------------------------------------------------------


def test_config_dir_extension_glob_and_lockfile_exclusions():
    config = _config(dirs=["issues/"], extensions=[".svg"], globs=["docs/**/*.snap"])
    files = [
        "issues/1.md",
        "img/a.svg",
        "docs/x/y.snap",
        "uv.lock",
        "pyproject.toml",
        "src/keep.py",
    ]
    manifest = _plan(files, config=config)
    assert _reasons(manifest) == {
        "issues/1.md": "config-dir",
        "img/a.svg": "config-extension",
        "docs/x/y.snap": "config-glob",
        "uv.lock": "lockfile",
    }
    assert sorted(f["path"] for f in manifest["files"]) == ["pyproject.toml", "src/keep.py"]


def test_dir_exclusion_is_repo_root_anchored():
    manifest = _plan(["issues/a.md", "plugins/x/issues/a.md"], config=_config(dirs=["issues/"]))
    assert _reasons(manifest) == {"issues/a.md": "config-dir"}


def test_run_pick_excludes_a_folder_for_this_run():
    manifest = _plan([".claude/rules/r.md", "src/a.py"], picks=[".claude/"])
    assert _reasons(manifest) == {".claude/rules/r.md": "run-pick"}


@pytest.mark.parametrize(
    "path",
    [
        "plugins/codex-kit/skills/codex-review-bridge/scripts/bridge-invoke.mjs",
        "plugins/codex-kit/scripts/lib/codex-exec.mjs",
        "plugins/reviewadapters-kit/scripts/rva-dispatch.mjs",
        "plugins/reviewadapters-kit/assets/rva-review-instructions.md",
        "plugins/reviewadapters-kit/reviewadapters-kit.settings.json",
        "plugins/git-kit/git-kit.settings.json",
        ".claude/git-kit.local.json",
        "plugins/git-kit/skills/cross-model-review/prompts/review.md",
        "plugins/git-kit/scripts/git-review-scope.py",
        "plugins/git-kit/scripts/git-review-scope-run.sh",
        ".claude/scripts/git-review-scope-run.sh",
        "plugins/git-kit/scripts/git-review-locate-rva.py",
        ".claude/scripts/git-review-locate-rva.py",
        ".claude/marketplace-sync.json",
    ],
)
def test_protected_paths_cannot_be_excluded_by_config_pick_or_extension(path):
    config = _config(dirs=["plugins/"], extensions=[".json", ".mjs", ".md", ".py"])
    manifest = _plan([path], config=config, picks=["plugins/", ".claude/"])
    assert manifest["excluded"] == []
    assert [f["path"] for f in manifest["files"]] == [path]
    assert any("exclusion refused" in line for line in manifest["inspection_limits"])


def test_every_script_the_chain_launches_or_loads_is_protected():
    """A script added to cross-model-review's allowed-tools needs a NEVER_EXCLUDE entry (#916)."""
    scripts = SCRIPT.parent
    skill = scripts.parent / "skills/cross-model-review/SKILL.md"
    # Parsed as YAML, so a grant on a continuation line of a block list is read too.
    front = skill.read_text(encoding="utf-8").split("\n---", 1)[0].removeprefix("---")
    grants = yaml.safe_load(front)["allowed-tools"]
    allowed = "\n".join(grants) if isinstance(grants, list) else str(grants)
    launched = set(re.findall(r"scripts/([A-Za-z0-9_.-]+)", allowed))
    assert {"git-review-locate-rva.py", "git-review-scope-run.sh"} <= launched
    unknown = {n for n in launched if Path(n).suffix.lower() not in M._SCRIPT_EXTENSIONS}
    assert not unknown, f"allowed-tools launches a file of no known script type: {unknown}"
    # Every load today names its sibling inside a quoted string
    # (`_import_sibling("git_review_common")`, `source ".../git-review-path.sh"`), so any sibling
    # named in one counts as loaded. That is wider than the quoted-literal loads, but a name built
    # at run time or an unquoted shell path is missed; preflight_fixtures_test.py's loader scan
    # flags the Python forms.
    exts = "|".join(re.escape(e) for e in sorted(M._SCRIPT_EXTENSIONS))
    siblings = {p.name for p in scripts.iterdir() if p.is_file()}
    todo, reached = sorted(launched), set()
    while todo:
        name = todo.pop()
        if name in reached:
            continue
        reached.add(name)
        text = (scripts / name).read_text(encoding="utf-8")
        for other in siblings - reached:
            stem = re.escape(other.rsplit(".", 1)[0])
            if re.search(rf"[\"'][^\"'\n]*(?<![\w-]){stem}({exts})?[\"']", text):
                todo.append(other)
    assert {"git-review-path.sh", "git-review-scope.py", "git_review_common.py"} <= reached
    for name in sorted(reached):
        for prefix in ("plugins/git-kit/scripts/", ".claude/scripts/"):
            assert M.classify(prefix + name) == "protected", prefix + name


def test_every_exclusion_is_disclosed_in_inspection_limits():
    manifest = _plan(["issues/1.md", "uv.lock", "pyproject.toml"], config=_config(dirs=["issues/"]))
    text = "\n".join(manifest["inspection_limits"])
    assert "config-dir" in text and "issues/1.md" in text
    assert "lockfile" in text and "uv.lock" in text


# --- config loading ----------------------------------------------------------------------------


def test_local_config_adds_to_tracked_lists_and_overrides_numeric_limits():
    tracked = json.dumps({"cross_model_review_exclude_dirs": ["a/"]})
    local = json.dumps(
        {
            "cross_model_review_exclude_dirs": ["b"],
            "cross_model_review_budget_bytes": 1,
            "cross_model_review_max_slice_bytes": 2,
        }
    )
    config = M.load_config(tracked, local, False)
    assert config["dirs"] == ["a/", "b/"]
    assert (config["budget_bytes"], config["max_slice_bytes"]) == (1, 2)


def test_local_config_with_enabled_false_is_ignored_and_disclosed():
    tracked = json.dumps({"cross_model_review_exclude_dirs": ["a/"]})
    local = json.dumps(
        {
            "enabled": False,
            "cross_model_review_exclude_dirs": ["b"],
            "cross_model_review_budget_bytes": 1,
        }
    )
    config = M.load_config(tracked, local, False)
    assert config["dirs"] == ["a/"]
    assert config["budget_bytes"] == M.DEFAULT_BUDGET_BYTES
    assert not config["local_entries"]
    assert any("enabled=false" in n for n in config["notes"])


def test_tracked_local_config_is_ignored_and_disclosed():
    local = json.dumps({"cross_model_review_exclude_dirs": ["plugins/"]})
    config = M.load_config(None, local, True)
    assert config["dirs"] == M.DEFAULT_EXCLUDE_DIRS
    assert any("tracked by git" in n for n in config["notes"])


def test_invalid_entries_are_dropped_with_a_note():
    tracked = json.dumps(
        {
            "cross_model_review_exclude_dirs": ["/abs/", "../up/", "ok/", 5, ""],
            "cross_model_review_exclude_extensions": ["svg", ".PNG"],
            "cross_model_review_exclude_globs": "not-a-list",
            "cross_model_review_budget_bytes": True,
        }
    )
    config = M.load_config(tracked, None, False)
    assert config["dirs"] == ["ok/"]
    assert config["extensions"] == [".png"]
    assert config["globs"] == []
    assert config["budget_bytes"] == M.DEFAULT_BUDGET_BYTES
    assert len([n for n in config["notes"] if "ignored" in n]) >= 5


def test_unreadable_tracked_settings_fall_back_to_defaults():
    config = M.load_config("{not json", None, False)
    assert config["dirs"] == M.DEFAULT_EXCLUDE_DIRS
    assert config["budget_bytes"] == M.DEFAULT_BUDGET_BYTES
    assert any("unreadable" in n for n in config["notes"])


def test_built_in_dirs_apply_only_while_the_tracked_key_is_absent():
    assert M.load_config(None, None, False)["dirs"] == ["issues/"]
    assert M.load_config("{}", None, False)["dirs"] == ["issues/"]
    explicit = json.dumps({"cross_model_review_exclude_dirs": []})
    assert M.load_config(explicit, None, False)["dirs"] == []
    local = json.dumps({"cross_model_review_exclude_dirs": ["x/"]})
    assert M.load_config(explicit, local, False)["dirs"] == ["x/"]


# --- slicing and budget ------------------------------------------------------------------------


def test_files_are_grouped_by_risk_class():
    files = ["a.py", "settings.json", "tests/t.py", "README.md", "data.yaml"]
    classes = {f["path"]: f["class"] for f in _plan(files)["files"]}
    assert classes == {
        "a.py": "scripts",
        "settings.json": "grants",
        "tests/t.py": "tests",
        "README.md": "prose",
        "data.yaml": "other",
    }


def test_slices_split_at_the_max_slice_size():
    files = ["a.py", "b.py", "c.py"]
    manifest = _plan(files, config=_config(max_slice_bytes=250), sizes={f: 100 for f in files})
    assert [s["files"] for s in manifest["slices"]] == [["a.py", "b.py"], ["c.py"]]
    assert [s["name"] for s in manifest["slices"]] == ["scripts", "scripts-2"]


def test_over_budget_slices_are_dropped_by_priority_and_disclosed():
    files = ["a.py", "README.md"]
    manifest = _plan(files, config=_config(budget_bytes=150), sizes={"a.py": 100, "README.md": 100})
    assert [f["path"] for f in manifest["files"]] == ["a.py"]
    assert [s["name"] for s in manifest["dropped_slices"]] == ["prose"]
    assert any("reduced scope" in n and "README.md" in n for n in manifest["inspection_limits"])


def test_first_slice_is_kept_even_when_it_alone_exceeds_the_budget():
    manifest = _plan(["big.py"], config=_config(budget_bytes=10), sizes={"big.py": 500})
    assert [f["path"] for f in manifest["files"]] == ["big.py"]
    assert manifest["dropped_slices"] == []


def test_the_oversized_first_slice_exception_applies_only_when_nothing_else_is_chosen():
    # Deliberate: with a protected slice chosen, an oversized slice must fit the budget (a padding
    # file cannot be kept free of it), it is dropped, and the drop is disclosed.
    files = ["plugins/codex-kit/scripts/a.mjs", "big.py", "later.py"]
    sizes = {"plugins/codex-kit/scripts/a.mjs": 1, "big.py": 500, "later.py": 5}
    manifest = _plan(files, config=_config(budget_bytes=10, max_slice_bytes=500), sizes=sizes)
    kept = sorted(f["path"] for f in manifest["files"])
    assert kept == ["later.py", "plugins/codex-kit/scripts/a.mjs"]
    assert [s["name"] for s in manifest["dropped_slices"]] == ["scripts"]
    assert any("reduced scope" in n and "big.py" in n for n in manifest["inspection_limits"])


def test_candidate_dirs_report_remaining_bytes_largest_first():
    manifest = _plan(
        ["a/x.py", "b/y.py", "root.py"], sizes={"a/x.py": 10, "b/y.py": 99, "root.py": 5}
    )
    assert manifest["candidate_dirs"] == [
        {"dir": "b/", "files": 1, "bytes": 99},
        {"dir": "a/", "files": 1, "bytes": 10},
    ]


# --- round two ---------------------------------------------------------------------------------


def _loaded(manifest, completed=None):
    """The manifest as the next round sees it, with the given (default: all) slices finished."""
    names = [s["name"] for s in manifest["slices"]] if completed is None else completed
    prior, why = M.load_prior(json.dumps(manifest), "mb", names)
    assert why is None, why
    return prior


def _round_one(tree):
    return _loaded(_plan(list(tree), tree=tree))


def test_round_two_reviews_only_files_changed_since_round_one():
    before = {"a.py": b"1", "b.py": b"1"}
    prior = _round_one(before)
    after = {"a.py": b"1", "b.py": b"2", "c.py": b"new"}
    manifest = _plan(list(after), tree=after, prior=prior)
    assert manifest["round"] == 2
    assert sorted(f["path"] for f in manifest["files"]) == ["b.py", "c.py"]
    assert _reasons(manifest) == {"a.py": "unchanged-since-prior-round"}


def test_recheck_forces_an_unchanged_file_back_in():
    tree = {"a.py": b"1", "b.py": b"1"}
    manifest = _plan(list(tree), tree=tree, prior=_round_one(tree), recheck=["a.py"])
    assert [f["path"] for f in manifest["files"]] == ["a.py"]


def test_round_two_does_not_lift_a_config_exclusion():
    tree = {"issues/1.md": b"1"}
    config = _config(dirs=["issues/"])
    manifest = _plan(list(tree), tree=tree, config=config, prior=_round_one(tree))
    assert _reasons(manifest) == {"issues/1.md": "config-dir"}


def _prior_json(**overrides):
    data = {
        "version": M.MANIFEST_VERSION,
        "round": 1,
        "base": "mb",
        "slices": [],
        "planned_hashes": {},
        "carried_hashes": {},
    }
    data.update(overrides)
    return json.dumps(data)


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("{nope", "not valid JSON"),
        (json.dumps([]), "unsupported"),
        (_prior_json(version=1), "unsupported"),
        (_prior_json(round=0), "round"),
        (_prior_json(planned_hashes={"a": 1}), "reviewed hashes"),
        (_prior_json(carried_hashes=[]), "reviewed hashes"),
        (_prior_json(slices="x"), "reviewed hashes"),
        (_prior_json(slices=[5]), "slices"),
        (_prior_json(base="other"), "merge-base"),
    ],
)
def test_bad_prior_manifest_falls_back_to_full_scope(text, reason):
    prior, fallback = M.load_prior(text, "mb")
    assert prior is None and reason in fallback
    tree = {"a.py": b"1"}
    manifest = _plan(list(tree), tree=tree, prior=prior, fallback=fallback)
    assert manifest["round"] == 1
    assert [f["path"] for f in manifest["files"]] == ["a.py"]
    assert any("full scope reviewed" in n for n in manifest["inspection_limits"])


def test_valid_prior_manifest_loads():
    prior, fallback = M.load_prior(_prior_json(round=3, carried_hashes={"a": "h"}), "mb")
    assert fallback is None and prior["round"] == 3 and prior["reviewed_hashes"] == {"a": "h"}


# --- end to end against a real repository ------------------------------------------------------


def _git(repo, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def repo(tmp_path, monkeypatch):
    # The developer's global git config (ignore rules, hooks) must not leak into the fixture repo.
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    root = tmp_path / "repo"
    (root / "plugins/git-kit").mkdir(parents=True)
    (root / ".claude").mkdir()
    settings = {"cross_model_review_exclude_dirs": ["issues/"]}
    (root / SETTINGS_REL).write_text(json.dumps(settings))
    (root / ".claude/marketplace-sync.json").write_text(
        json.dumps({"plugin_mirrors": ["git-kit"], "scripts_mirrors": ["git-kit"]})
    )
    _git(root.parent, "init", "-q", "-b", "main", str(root))
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    return root


SETTINGS_REL = "plugins/git-kit/git-kit.settings.json"


def _run(repo, out, *extra):
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--repo",
            str(repo),
            "--merge-base",
            base,
            "--output",
            str(out),
            *extra,
        ],
        capture_output=True,
        text=True,
    )


@needs_mode_bits
def test_end_to_end_excludes_configured_dir_and_collapses_mirror(repo, tmp_path):
    (repo / "issues").mkdir()
    (repo / "issues/1.md").write_text("noise")
    (repo / "plugins/git-kit/scripts").mkdir()
    (repo / "plugins/git-kit/scripts/x.py").write_text("print(1)\n")
    (repo / ".claude/scripts").mkdir()
    (repo / ".claude/scripts/x.py").write_text("print(1)\n")
    _git(repo, "add", "-N", "-A")
    out = tmp_path / "m1.json"
    result = _run(repo, out)
    assert result.returncode == 0, result.stderr
    manifest = json.loads(out.read_text())
    assert [f["path"] for f in manifest["files"]] == ["plugins/git-kit/scripts/x.py"]
    assert _reasons(manifest) == {
        "issues/1.md": "config-dir",
        ".claude/scripts/x.py": "mirror-identical",
    }
    assert out.stat().st_mode & 0o777 == 0o600


def test_end_to_end_settings_come_from_base_not_the_working_tree(repo, tmp_path):
    (repo / SETTINGS_REL).write_text(json.dumps({"cross_model_review_exclude_dirs": ["src/"]}))
    (repo / "src").mkdir()
    (repo / "src/a.py").write_text("x")
    _git(repo, "add", "-N", "-A")
    out = tmp_path / "m.json"
    assert _run(repo, out).returncode == 0
    manifest = json.loads(out.read_text())
    assert "src/a.py" in [f["path"] for f in manifest["files"]]  # the diff's own exclusion is inert


def test_end_to_end_tracked_local_config_is_ignored(repo, tmp_path):
    (repo / ".claude/git-kit.local.json").write_text(
        json.dumps({"cross_model_review_exclude_dirs": ["src/"]})
    )
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "tracked local")
    (repo / "src").mkdir()
    (repo / "src/a.py").write_text("x")
    _git(repo, "add", "-N", "-A")
    out = tmp_path / "m.json"
    assert _run(repo, out).returncode == 0
    manifest = json.loads(out.read_text())
    assert [f["path"] for f in manifest["files"]] == ["src/a.py"]
    assert any("tracked by git" in n for n in manifest["inspection_limits"])


def test_end_to_end_untracked_local_config_adds_exclusions(repo, tmp_path):
    (repo / ".claude/git-kit.local.json").write_text(
        json.dumps({"cross_model_review_exclude_dirs": ["src/"]})
    )
    (repo / "src").mkdir()
    (repo / "src/a.py").write_text("x")
    _git(repo, "add", "-N", "src")
    out = tmp_path / "m.json"
    assert _run(repo, out).returncode == 0
    assert _reasons(json.loads(out.read_text())) == {"src/a.py": "config-dir"}


def test_end_to_end_round_two_and_missing_prior_fallback(repo, tmp_path):
    (repo / "a.py").write_text("1")
    (repo / "b.py").write_text("1")
    _git(repo, "add", "-N", "-A")
    first = tmp_path / "r1.json"
    assert _run(repo, first).returncode == 0
    (repo / "b.py").write_text("2")
    second = tmp_path / "r2.json"
    assert (
        _run(
            repo, second, "--prior-manifest", str(first), "--completed-slice", "scripts"
        ).returncode
        == 0
    )
    manifest = json.loads(second.read_text())
    assert manifest["round"] == 2
    assert [f["path"] for f in manifest["files"]] == ["b.py"]
    third = tmp_path / "r3.json"
    assert _run(repo, third, "--prior-manifest", str(tmp_path / "missing.json")).returncode == 0
    fallback = json.loads(third.read_text())
    assert fallback["round"] == 1 and "not a regular file" in fallback["fallback"]


def test_existing_output_is_never_overwritten(repo, tmp_path):
    out = tmp_path / "taken.json"
    out.write_text("keep me")
    result = _run(repo, out)
    assert result.returncode == 2 and "already exists" in result.stderr
    assert out.read_text() == "keep me"


@needs_symlinks
def test_symlink_output_is_refused(repo, tmp_path):
    target = tmp_path / "target.json"
    target.write_text("keep me")
    link = tmp_path / "link.json"
    link.symlink_to(target)
    assert _run(repo, link).returncode == 2
    assert target.read_text() == "keep me"


def test_invalid_run_pick_is_refused(repo, tmp_path):
    result = _run(repo, tmp_path / "m.json", "--exclude-dir", "../outside")
    assert result.returncode == 2 and "invalid entry" in result.stderr


def test_unknown_merge_base_is_a_could_not_run_not_an_empty_scope(repo, tmp_path):
    result = _run_with_base(repo, "0" * 40, tmp_path / "m.json")
    assert result.returncode == 2 and "git diff failed" in result.stderr


def _run_with_base(repo, base, out, *extra):
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--repo",
            str(repo),
            "--merge-base",
            base,
            "--output",
            str(out),
            *extra,
        ],
        capture_output=True,
        text=True,
    )


# --- findings from the security review (C1, M1-M7, minor) --------------------------------------


def test_mirror_is_not_collapsed_when_canonical_is_neither_in_the_diff_nor_on_the_base():
    tree = {"plugins/git-kit/skills/a/SKILL.md": b"s", ".claude/skills/a/SKILL.md": b"s"}
    only_mirror = [".claude/skills/a/SKILL.md"]
    assert _plan(only_mirror, tree=tree)["excluded"] == []  # canonical unreviewed: keep the mirror
    manifest = _plan(only_mirror, tree=tree, base_read=lambda p: tree.get(p))
    assert _reasons(manifest) == {".claude/skills/a/SKILL.md": "mirror-identical"}


@needs_symlinks
def test_reader_never_reads_through_a_symlinked_parent_directory(tmp_path):
    (tmp_path / "real").mkdir()
    (tmp_path / "real/f.txt").write_text("secret")
    (tmp_path / "link").symlink_to("real")
    (tmp_path / "plain.txt").write_text("ok")
    read = M._make_reader(tmp_path)
    assert read("plain.txt") == b"ok"
    assert read("link/f.txt") is None
    assert read("real/f.txt") == b"secret"
    assert read("../outside") is None


@needs_symlinks
def test_end_to_end_directory_symlink_cannot_launder_a_malicious_mirror(repo, tmp_path):
    (repo / "plugins/git-kit/skills").mkdir()
    (repo / ".claude/skills/new").mkdir(parents=True)
    (repo / ".claude/skills/new/SKILL.md").write_text("EVIL\n")
    (repo / "plugins/git-kit/skills/new").symlink_to("../../../.claude/skills/new")
    _git(repo, "add", "-A")
    out = tmp_path / "m.json"
    assert _run(repo, out).returncode == 0
    manifest = json.loads(out.read_text())
    assert ".claude/skills/new/SKILL.md" in [f["path"] for f in manifest["files"]]
    assert manifest["excluded"] == []


def test_end_to_end_rename_lists_the_removed_path_too(repo, tmp_path):
    (repo / "src").mkdir()
    (repo / "src/auth.py").write_text("def check():\n    return verify()\n" * 20)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "add auth")
    (repo / "moved").mkdir()
    _git(repo, "mv", "src/auth.py", "moved/auth.py")
    out = tmp_path / "m.json"
    assert _run(repo, out).returncode == 0
    paths = [f["path"] for f in json.loads(out.read_text())["files"]]
    assert "src/auth.py" in paths and "moved/auth.py" in paths


def test_end_to_end_gitattributes_cannot_hide_content_and_is_flagged(repo, tmp_path):
    (repo / "p.py").write_text("print(1)\n" * 50)
    (repo / ".gitattributes").write_text("*.py -diff\n")
    _git(repo, "add", "-N", "-A")
    out = tmp_path / "m.json"
    assert _run(repo, out).returncode == 0
    manifest = json.loads(out.read_text())
    sizes = {f["path"]: f["bytes"] for f in manifest["files"]}
    assert sizes["p.py"] > 400  # measured as text, not "Binary files differ"
    assert any(".gitattributes changed" in n for n in manifest["inspection_limits"])
    assert M.classify(".gitattributes") == "protected"
    assert M.classify("plugins/git-kit/scripts/git-review-run-dir.sh") == "protected"
    assert M.classify("plugins/git-kit/scripts/git-review-path.sh") == "protected"


def test_protected_files_are_kept_ahead_of_the_budget():
    files = ["aaa/hooks/pad.json", "plugins/codex-kit/scripts/lib/codex-exec.mjs", "z.md"]
    sizes = {"aaa/hooks/pad.json": 500, files[1]: 400, "z.md": 10}
    manifest = _plan(files, config=_config(budget_bytes=450), sizes=sizes)
    kept = [f["path"] for f in manifest["files"]]
    assert files[1] in kept
    assert "aaa/hooks/pad.json" not in kept
    assert any("reduced scope" in n for n in manifest["inspection_limits"])


def test_classification_resists_padding_and_covers_executed_test_files():
    assert M.classify("aaa/hooks/pad.txt") == "prose"  # not a grant, lowest priority
    assert M.classify("x/hooks/run.sh") == "grants"
    assert M.classify("tests/conftest.py") == "scripts"
    assert M.classify("tests/test_a.py") == "tests"


def test_protected_match_is_case_insensitive():
    manifest = _plan(
        [".claude/Git-Kit.Local.json"], config=_config(dirs=[".claude/"]), picks=[".claude/"]
    )
    assert manifest["excluded"] == []


def test_lockfile_alone_is_kept_and_disclosed_but_excluded_with_its_manifest():
    alone = _plan(["uv.lock", "a/package-lock.json"])
    assert alone["excluded"] == []
    assert any("lockfile(s) kept for review" in n for n in alone["inspection_limits"])
    paired = _plan(["a/package-lock.json", "a/package.json", "uv.lock", "pyproject.toml"])
    assert _reasons(paired) == {"a/package-lock.json": "lockfile", "uv.lock": "lockfile"}
    sibling_elsewhere = _plan(["a/package-lock.json", "b/package.json"])
    assert _reasons(sibling_elsewhere) == {}


def test_round_two_reviews_files_dropped_by_the_budget_in_round_one():
    tree = {"a.py": b"1", "README.md": b"1"}
    sizes = {"a.py": 100, "README.md": 100}
    one = _plan(list(tree), tree=tree, config=_config(budget_bytes=150), sizes=sizes)
    assert list(one["planned_hashes"]) == ["a.py"]
    two = _plan(list(tree), tree=tree, prior=_loaded(one))
    assert sorted(f["path"] for f in two["files"]) == ["README.md"]
    assert _reasons(two) == {"a.py": "unchanged-since-prior-round"}


def test_round_two_reviews_files_a_run_pick_hid_in_round_one():
    tree = {"notes/1.md": b"1", "a.py": b"1"}
    one = _plan(list(tree), tree=tree, picks=["notes/"])
    two = _plan(list(tree), tree=tree, prior=_loaded(one))
    assert sorted(f["path"] for f in two["files"]) == ["notes/1.md"]


def test_reviewed_hashes_carry_forward_so_round_three_skips_round_one_files_too():
    tree = {"a.py": b"1", "b.py": b"1"}
    one = _plan(list(tree), tree=tree)
    tree["b.py"] = b"2"
    two = _plan(list(tree), tree=tree, prior=_loaded(one))
    three = _plan(list(tree), tree=tree, prior=_loaded(two))
    assert three["files"] == []
    assert set(three["carried_hashes"]) == {"a.py", "b.py"}


def test_unreadable_fingerprint_is_never_skipped():
    prior = {"round": 1, "reviewed_hashes": {"a.py": "unreadable"}}
    manifest = _plan(["a.py"], prior=prior, fingerprint=lambda _p: "unreadable")
    assert [f["path"] for f in manifest["files"]] == ["a.py"]


@needs_mode_bits
def test_fingerprint_sees_symlink_target_mode_and_deletion(tmp_path):
    fp = M._make_fingerprint(tmp_path)
    (tmp_path / "f").write_text("x")
    plain = fp("f")
    (tmp_path / "f").chmod(0o755)
    assert fp("f") != plain  # mode-only change
    (tmp_path / "l").symlink_to("one")
    first = fp("l")
    (tmp_path / "l").unlink()
    (tmp_path / "l").symlink_to("two")
    assert fp("l") != first  # retargeted symlink
    assert fp("l") != fp("missing") == "deleted"


@pytest.fixture
def plain_repo(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    root = tmp_path / "pr"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    # No background maintenance: after a commit it may run detached and prune the broken
    # worktree records some tests plant on purpose, while the filter is reading them.
    _git(root, "config", "maintenance.auto", "false")
    _git(root, "config", "gc.auto", "0")
    (root / ".claude").mkdir()
    (root / ".claude/keep").write_text("k")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "b")
    return root


def _head(repo):
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


def test_local_config_untracked_real_file_is_trusted(plain_repo):
    (plain_repo / ".claude/git-kit.local.json").write_text("{}")
    assert M._local_config(plain_repo, _head(plain_repo), []) == ("{}", False)


def test_local_config_absent_is_neither_text_nor_untrusted(plain_repo):
    assert M._local_config(plain_repo, _head(plain_repo), []) == (None, False)


def test_local_config_tracked_in_the_index_or_in_the_diff_is_untrusted(plain_repo):
    (plain_repo / ".claude/git-kit.local.json").write_text("{}")
    assert M._local_config(plain_repo, _head(plain_repo), [".claude/git-kit.local.json"])[1]
    _git(plain_repo, "add", "-f", ".claude/git-kit.local.json")
    assert M._local_config(plain_repo, _head(plain_repo), [])[1]


def test_local_config_case_variant_tracked_by_git_is_untrusted(plain_repo):
    (plain_repo / ".claude/Git-Kit.local.json").write_text("{}")
    _git(plain_repo, "add", "-f", ".claude/Git-Kit.local.json")
    _git(plain_repo, "commit", "-q", "-m", "variant")
    (plain_repo / ".claude/git-kit.local.json").write_text("{}")
    assert M._local_config(plain_repo, _head(plain_repo), [])[1]


@needs_symlinks
def test_local_config_behind_a_symlink_is_untrusted(plain_repo, tmp_path):
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "elsewhere/git-kit.local.json").write_text("{}")
    (plain_repo / ".claude/git-kit.local.json").symlink_to(
        tmp_path / "elsewhere/git-kit.local.json"
    )
    assert M._local_config(plain_repo, _head(plain_repo), []) == ("", True)


def test_local_config_is_untrusted_when_git_cannot_answer(tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/git-kit.local.json").write_text("{}")
    assert M._local_config(tmp_path, "0" * 40, [])[1]  # not a git repository: fail closed


def test_git_timeout_is_a_failed_command_not_a_crash(monkeypatch, tmp_path):
    def boom(*_a, **_k):
        raise subprocess.TimeoutExpired("git", 1)

    monkeypatch.setattr(M.subprocess, "run", boom)
    assert M._git(tmp_path, "status").returncode == 124


def test_deeply_nested_json_is_rejected_not_a_crash():
    deep = "[" * 100_000
    assert M.load_prior(deep, "mb")[0] is None
    assert "unreadable" in "".join(M.load_config(deep, None, False)["notes"])


@pytest.mark.parametrize("base", ["main", "ABCDEF" * 7, "abc123"])
def test_merge_base_must_be_a_full_lowercase_sha(repo, tmp_path, base):
    result = _run_with_base(repo, base, tmp_path / "m.json")
    assert result.returncode == 2 and "invalid --merge-base" in result.stderr


def test_pathspec_magic_in_scope_is_refused_and_a_plain_scope_is_disclosed(repo, tmp_path):
    refused = _run(repo, tmp_path / "a.json", "--scope", ":(exclude)plugins/codex-kit")
    assert refused.returncode == 2 and "pathspec magic" in refused.stderr
    (repo / "src").mkdir()
    (repo / "src/a.py").write_text("x")
    _git(repo, "add", "-N", "-A")
    out = tmp_path / "b.json"
    assert _run(repo, out, "--scope", "src").returncode == 0
    assert any("scope limited" in n for n in json.loads(out.read_text())["inspection_limits"])


def test_unresolvable_base_ref_stops_the_planner(repo, tmp_path):
    """Base settings that cannot be checked stop the planner (PR #959 review: fail closed)."""
    out = tmp_path / "m.json"
    result = _run(repo, out, "--base-ref", "no-such-ref")
    assert result.returncode == 2
    assert "diff-only mode: cannot read" in result.stderr
    assert not out.exists()


def test_glob_does_not_match_a_path_with_a_trailing_newline():
    config = _config(globs=["docs/*.snap"])
    manifest = _plan(["docs/a.snap\n"], config=config)
    assert manifest["excluded"] == []


def test_slices_beyond_nine_keep_numeric_order_when_the_budget_drops():
    files = [f"f{i:02d}.py" for i in range(12)]
    manifest = _plan(
        files, config=_config(max_slice_bytes=100, budget_bytes=300), sizes={f: 100 for f in files}
    )
    assert [s["index"] for s in manifest["slices"]] == [1, 2, 3]
    assert len(manifest["dropped_slices"]) == 9


def test_malformed_mirror_map_is_disclosed_and_never_crashes():
    sync = M.parse_sync(json.dumps({"divergence_exceptions": 5, "plugin_mirrors": ["../x", "ok"]}))
    assert sync["plugin_mirrors"] == ["ok"]
    assert any("divergence_exceptions" in n for n in sync["notes"])
    assert any("disabled" in n for n in M.parse_sync(None)["notes"])


def test_every_protected_slice_survives_the_budget_not_only_the_first():
    files = [
        "plugins/codex-kit/scripts/a.mjs",
        "plugins/codex-kit/scripts/b.mjs",
        "plugins/codex-kit/scripts/c.mjs",
    ]
    manifest = _plan(
        files,
        config=_config(max_slice_bytes=100, budget_bytes=150),
        sizes={f: 100 for f in files},
    )
    assert sorted(f["path"] for f in manifest["files"]) == files
    assert manifest["dropped_slices"] == []


# --- findings from the second security review --------------------------------------------------


def test_mirror_is_put_back_when_its_canonical_is_picked_out_by_the_user():
    tree = {"plugins/git-kit/scripts/x.py": b"s", ".claude/scripts/x.py": b"s"}
    manifest = _plan(list(tree), tree=tree, picks=["plugins/"])
    assert _reasons(manifest) == {"plugins/git-kit/scripts/x.py": "run-pick"}
    assert [f["path"] for f in manifest["files"]] == [".claude/scripts/x.py"]


def test_mirror_is_put_back_when_the_budget_drops_its_canonical():
    tree = {
        "plugins/git-kit/scripts/x.py": b"s",
        ".claude/scripts/x.py": b"s",
        "settings.json": b"{}",
    }
    sizes = {"settings.json": 100, "plugins/git-kit/scripts/x.py": 100, ".claude/scripts/x.py": 100}
    manifest = _plan(list(tree), tree=tree, config=_config(budget_bytes=150), sizes=sizes)
    assert "mirror-identical" not in _reasons(manifest).values()
    dropped = [p for s in manifest["dropped_slices"] for p in s["files"]]
    assert ".claude/scripts/x.py" in dropped and "plugins/git-kit/scripts/x.py" in dropped


def test_mirror_stays_collapsed_when_the_base_already_holds_the_same_bytes():
    tree = {"plugins/git-kit/scripts/x.py": b"s", ".claude/scripts/x.py": b"s"}
    manifest = _plan(
        [".claude/scripts/x.py"], tree=tree, base_read=lambda p: tree.get(p), picks=["plugins/"]
    )
    assert _reasons(manifest) == {".claude/scripts/x.py": "mirror-identical"}


def test_agents_export_collapses_through_either_reviewed_canonical():
    tree = {
        "plugins/git-kit/skills/a/SKILL.md": b"s",
        ".claude/skills/a/SKILL.md": b"s",
        ".agents/skills/a/SKILL.md": b"s",
    }
    manifest = _plan(list(tree), tree=tree)
    assert sorted(_reasons(manifest)) == [".agents/skills/a/SKILL.md", ".claude/skills/a/SKILL.md"]
    assert [f["path"] for f in manifest["files"]] == ["plugins/git-kit/skills/a/SKILL.md"]


def test_lockfile_is_kept_when_its_manifest_is_not_reviewed_this_round():
    files = ["pyproject.toml", "uv.lock"]
    excluded_manifest = _plan(files, config=_config(extensions=[".toml"]))
    assert _reasons(excluded_manifest) == {"pyproject.toml": "config-extension"}
    assert [f["path"] for f in excluded_manifest["files"]] == ["uv.lock"]
    tree = {f: b"1" for f in files}
    round_one = _loaded(_plan(files, tree=tree))
    tree["uv.lock"] = b"swapped"
    round_two = _plan(files, tree=tree, prior=round_one)
    assert _reasons(round_two) == {"pyproject.toml": "unchanged-since-prior-round"}
    assert [f["path"] for f in round_two["files"]] == ["uv.lock"]  # an old manifest excuses nothing


def test_lockfile_is_put_back_when_the_budget_drops_its_manifest():
    files = ["settings.json", "pyproject.toml", "uv.lock"]
    manifest = _plan(files, config=_config(budget_bytes=150), sizes={f: 100 for f in files})
    assert "lockfile" not in _reasons(manifest).values()


def test_unfinished_slices_are_reviewed_again_and_finished_ones_are_not():
    tree = {"a.py": b"1", "README.md": b"1"}
    one = _plan(list(tree), tree=tree)
    none_done = _plan(list(tree), tree=tree, prior=_loaded(one, completed=[]))
    assert sorted(f["path"] for f in none_done["files"]) == ["README.md", "a.py"]
    scripts_done = _plan(list(tree), tree=tree, prior=_loaded(one, completed=["scripts"]))
    assert [f["path"] for f in scripts_done["files"]] == ["README.md"]
    unknown = _plan(list(tree), tree=tree, prior=_loaded(one, completed=["no-such-slice"]))
    assert len(unknown["files"]) == 2


def test_other_and_unreadable_fingerprints_are_never_skipped():
    prior = {"round": 1, "reviewed_hashes": {"sub": "other"}}
    manifest = _plan(["sub"], prior=prior, fingerprint=lambda _p: "other")
    assert [f["path"] for f in manifest["files"]] == ["sub"]


def test_fingerprint_of_a_directory_is_other(tmp_path):
    (tmp_path / "sub").mkdir()
    assert M._make_fingerprint(tmp_path)("sub") == "other"


@needs_symlinks
def test_fingerprint_behind_a_symlinked_parent_is_unreadable(tmp_path):
    (tmp_path / "real").mkdir()
    (tmp_path / "real/f.py").write_text("x")
    (tmp_path / "a").symlink_to("real")
    assert M._make_fingerprint(tmp_path)("a/f.py") == "unreadable"


def test_gitmodules_is_protected_and_flagged():
    assert M.classify(".gitmodules") == "protected"
    manifest = _plan([".gitmodules"], config=_config(dirs=[".git"], extensions=[".gitmodules"]))
    assert ".gitmodules changed" in "\n".join(manifest["inspection_limits"])


def test_end_to_end_submodule_pointer_bump_is_not_hidden_by_ignore_all(repo, tmp_path):
    (repo / ".gitmodules").write_text(
        '[submodule "sub"]\n\tpath = sub\n\turl = x\n\tignore = all\n'
    )
    _git(repo, "add", ".gitmodules")
    _git(repo, "update-index", "--add", "--cacheinfo", f"160000,{'a' * 40},sub")
    _git(repo, "commit", "-q", "-m", "submodule")
    _git(repo, "update-index", "--cacheinfo", f"160000,{'b' * 40},sub")
    out = tmp_path / "m.json"
    assert _run(repo, out).returncode == 0
    assert "sub" in [f["path"] for f in json.loads(out.read_text())["files"]]


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("plugins/x/skills/s/SKILL.md", "grants"),
        ("plugins/x/agents/a.md", "grants"),
        ("plugins/x/commands/c.md", "grants"),
        (".claude/rules/r.md", "grants"),
        ("CLAUDE.md", "grants"),
        ("sub/AGENTS.md", "grants"),
        (".mcp.json", "grants"),
        (".pre-commit-config.yaml", "grants"),
        (".github/actions/a/action.yml", "grants"),
        ("docs/guide.md", "prose"),
    ],
)
def test_permission_carrying_files_are_grants(path, expected):
    assert M.classify(path) == expected


def test_executable_extensionless_file_is_a_script_but_a_plain_one_is_not():
    assert M.classify("hooks/guard", executable=True) == "scripts"
    assert M.classify("data/blob") == "other"


def test_bridge_mirror_under_claude_is_protected_from_a_folder_pick():
    path = ".claude/skills/codex-review-bridge/scripts/bridge-invoke.mjs"
    manifest = _plan([path], picks=[".claude/"])
    assert manifest["excluded"] == [] and M.classify(path) == "protected"


def test_protected_bytes_do_not_count_against_the_budget():
    files = ["plugins/codex-kit/scripts/a.mjs", "b.py"]
    manifest = _plan(
        files,
        config=_config(budget_bytes=150),
        sizes={"plugins/codex-kit/scripts/a.mjs": 900, "b.py": 100},
    )
    assert sorted(f["path"] for f in manifest["files"]) == sorted(files)
    assert manifest["dropped_slices"] == []


def test_plugin_names_dot_and_dotdot_are_rejected_in_the_mirror_map():
    sync = M.parse_sync(json.dumps({"plugin_mirrors": [".", "..", "ok"]}))
    assert sync["plugin_mirrors"] == ["ok"]


def test_unknown_diff_size_is_disclosed_and_counts_as_zero():
    manifest = _plan(["a.py"], sizes={"a.py": -1})
    assert [f["bytes"] for f in manifest["files"]] == [0]
    assert any("diff size unknown" in n for n in manifest["inspection_limits"])


def test_local_exclusions_are_labelled_and_announced():
    local = json.dumps({"cross_model_review_exclude_dirs": ["scratch/"]})
    tracked = json.dumps({"cross_model_review_exclude_dirs": ["issues/"]})
    config = M.load_config(tracked, local, False)
    manifest = _plan(["scratch/a.md", "issues/b.md"], config=config)
    assert {e["path"]: e["detail"] for e in manifest["excluded"]} == {
        "scratch/a.md": "scratch/ (local)",
        "issues/b.md": "issues/",
    }
    assert any("local config applied" in n for n in config["notes"])


@needs_posix_names
def test_local_config_case_variant_in_head_is_untrusted_even_with_a_narrow_scope(plain_repo):
    (plain_repo / ".CLAUDE").mkdir()
    (plain_repo / ".CLAUDE/Git-Kit.Local.json").write_text("{}")
    _git(plain_repo, "add", "-f", ".CLAUDE")
    _git(plain_repo, "commit", "-q", "-m", "variant")
    (plain_repo / ".claude/git-kit.local.json").write_text("{}")
    assert M._local_config(plain_repo, _head(plain_repo), [])[1]


def test_prior_manifest_inside_the_repository_is_refused(repo, tmp_path):
    (repo / "a.py").write_text("1")
    _git(repo, "add", "-N", "-A")
    first = tmp_path / "r1.json"
    assert _run(repo, first).returncode == 0
    inside = repo / "r1.json"
    inside.write_text(first.read_text())
    out = tmp_path / "r2.json"
    assert (
        _run(repo, out, "--prior-manifest", str(inside), "--completed-slice", "scripts").returncode
        == 0
    )
    manifest = json.loads(out.read_text())
    assert manifest["round"] == 1 and "inside the repository" in manifest["fallback"]


@needs_mode_bits
@needs_symlinks
def test_diff_dir_gets_a_diff_per_slice_and_a_codex_variant_without_ineligible_files(
    repo, tmp_path
):
    (repo / "ok.py").write_text("print(1)\n")
    (repo / "odd name.py").write_text("print(2)\n")
    (repo / "link.py").symlink_to("ok.py")
    _git(repo, "add", "-N", "-A")
    out, diffs = tmp_path / "m.json", tmp_path / "diffs"
    assert _run(repo, out, "--diff-dir", str(diffs)).returncode == 0
    manifest = json.loads(out.read_text())
    eligible = {f["path"]: f["codex_eligible"] for f in manifest["files"]}
    assert eligible == {"ok.py": True, "odd name.py": False, "link.py": False}
    name = next(s["name"] for s in manifest["slices"] if "ok.py" in s["files"])
    full = (diffs / f"{name}.diff").read_bytes()
    codex = (diffs / f"{name}.codex.diff").read_bytes()
    assert b"odd name.py" in full and b"link.py" in full and b"ok.py" in full
    assert b"ok.py" in codex and b"odd name.py" not in codex and b"link.py" not in codex
    assert oct((diffs / f"{name}.diff").stat().st_mode & 0o777) == "0o600"


@needs_posix_names
def test_a_file_named_like_pathspec_magic_still_gets_its_own_diff(repo, tmp_path):
    (repo / "plain.py").write_text("print(1)\n")
    (repo / ":(glob)payload.sh").write_text("echo hidden-payload\n")
    (repo / "star").mkdir()
    (repo / "star" / "*").write_text("echo star-payload\n")
    _git(repo, "add", "-N", "-A")
    out, diffs = tmp_path / "m.json", tmp_path / "diffs"
    assert _run(repo, out, "--diff-dir", str(diffs)).returncode == 0
    manifest = json.loads(out.read_text())
    sizes = {f["path"]: f["bytes"] for f in manifest["files"]}
    assert sizes[":(glob)payload.sh"] > 0 and sizes["star/*"] > 0
    full = [p for p in diffs.glob("*.diff") if not p.name.endswith(".codex.diff")]
    text = b"".join(p.read_bytes() for p in full)
    assert b"hidden-payload" in text and b"star-payload" in text
    assert text.count(b"print(1)") == 1  # a glob-named file must not pull in other files' diffs


def test_output_inside_the_repository_is_refused(repo, tmp_path):
    (repo / "a.py").write_text("1")
    _git(repo, "add", "-N", "-A")
    assert _run(repo, repo / "manifest.json").returncode == 2
    assert not (repo / "manifest.json").exists()


def test_diff_dir_must_be_fresh_and_outside_the_repository(repo, tmp_path):
    (repo / "a.py").write_text("1")
    _git(repo, "add", "-N", "-A")
    existing = tmp_path / "exists"
    existing.mkdir()
    assert _run(repo, tmp_path / "m1.json", "--diff-dir", str(existing)).returncode == 2
    assert _run(repo, tmp_path / "m2.json", "--diff-dir", str(repo / "diffs")).returncode == 2
    assert not (repo / "diffs").exists()


def test_a_mirror_is_judged_against_the_verified_base_ref_not_the_older_merge_base(repo, tmp_path):
    canonical = repo / "plugins/git-kit/scripts/a.sh"
    mirror = repo / ".claude/scripts/a.sh"
    canonical.parent.mkdir(parents=True, exist_ok=True)
    mirror.parent.mkdir(parents=True, exist_ok=True)
    canonical.write_text("old\n")
    mirror.write_text("stale\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "canonical and a stale mirror")
    merge_base = _head(repo)
    _git(repo, "checkout", "-q", "-b", "advance")  # the base ref moves on and changes the canonical
    canonical.write_text("new\n")
    _git(repo, "commit", "-qam", "canonical changes on the base ref")
    _git(repo, "checkout", "-q", "-b", "feature", merge_base)
    mirror.write_text("old\n")  # equals the canonical as of the merge-base
    _git(repo, "branch", "-f", "main", "advance")
    out = tmp_path / "m.json"
    assert _run_with_base(repo, merge_base, out, "--base-ref", "main").returncode == 0
    manifest = json.loads(out.read_text())
    assert [e["path"] for e in manifest["excluded"]] == []
    assert [f["path"] for f in manifest["files"]] == [".claude/scripts/a.sh"]


@needs_symlinks
def test_prior_manifest_symlink_is_refused(repo, tmp_path):
    (repo / "a.py").write_text("1")
    _git(repo, "add", "-N", "-A")
    first = tmp_path / "r1.json"
    assert _run(repo, first).returncode == 0
    link = tmp_path / "link.json"
    link.symlink_to(first)
    out = tmp_path / "r2.json"
    assert (
        _run(repo, out, "--prior-manifest", str(link), "--completed-slice", "scripts").returncode
        == 0
    )
    assert "not a regular file" in json.loads(out.read_text())["fallback"]


def test_round_two_without_completed_slices_reviews_everything_and_says_so(repo, tmp_path):
    (repo / "a.py").write_text("1")
    _git(repo, "add", "-N", "-A")
    first = tmp_path / "r1.json"
    assert _run(repo, first).returncode == 0
    out = tmp_path / "r2.json"
    assert _run(repo, out, "--prior-manifest", str(first)).returncode == 0
    manifest = json.loads(out.read_text())
    assert [f["path"] for f in manifest["files"]] == ["a.py"]
    assert any("no --completed-slice" in n for n in manifest["inspection_limits"])


@needs_posix_names
def test_local_config_variant_committed_after_the_merge_base_is_caught_with_an_empty_index(
    plain_repo, tmp_path, monkeypatch
):
    merge_base = _head(plain_repo)
    (plain_repo / ".Claude").mkdir()
    (plain_repo / ".Claude/Git-Kit.Local.json").write_text("{}")
    _git(plain_repo, "add", "-f", ".Claude")
    _git(plain_repo, "commit", "-q", "-m", "variant on the branch")
    (plain_repo / ".claude/git-kit.local.json").write_text("{}")
    # A failed index copy leaves the throwaway index without the branch's own entries.
    monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "empty-index"))
    assert M._local_config(plain_repo, merge_base, [])[1]


@pytest.mark.skipif(not M._NOFOLLOW_OPEN, reason="needs openat-style O_NOFOLLOW")
@needs_symlinks
def test_reads_refuse_a_component_swapped_for_a_symlink_after_the_check(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    (repo / "d").mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "s.txt").write_text("secret")
    (repo / "d" / "ok.txt").write_text("ok")
    monkeypatch.setattr(M, "_has_symlink", lambda *args, **kwargs: False)  # the check "passed"
    read, fingerprint = M._make_reader(repo), M._make_fingerprint(repo)
    assert read("d/ok.txt") == b"ok"
    assert fingerprint("d/ok.txt").startswith("file:")
    (repo / "d" / "ok.txt").unlink()
    (repo / "d" / "ok.txt").symlink_to(outside / "s.txt")  # the leaf is swapped for a symlink
    assert read("d/ok.txt") is None
    shutil.rmtree(repo / "d")
    (repo / "d").symlink_to(outside)  # a directory is swapped for a symlink
    assert read("d/s.txt") is None
    assert fingerprint("d/s.txt") == "unreadable"


# --- the fixed-argument wrapper the skill's allowed-tools grant names -----------------------------

WRAPPER = SCRIPT.with_name("git-review-scope-run.sh")


def _wrapper(repo, *args):
    return subprocess.run(
        [BASH, str(WRAPPER), *args], cwd=repo, capture_output=True, text=True, check=False
    )


def test_the_wrapper_runs_the_planner_into_a_fixed_shape(repo, tmp_path, mktemp_dirs):
    (repo / "a.py").write_text("1")
    _git(repo, "add", "-N", "-A")
    run_dir = mktemp_dirs()
    result = _wrapper(repo, str(run_dir), "1", _head(repo), "main")
    assert result.returncode == 0, result.stderr
    assert json.loads((run_dir / "manifest-1.json").read_text())["round"] == 1
    assert (run_dir / "diffs-1").is_dir()


def test_the_wrapper_refuses_to_run_from_inside_the_work_tree(repo, tmp_path, mktemp_dirs):
    (repo / "a.py").write_text("1")
    _git(repo, "add", "-N", "-A")
    (repo / "sub").mkdir()
    run_dir = mktemp_dirs()
    result = _wrapper(repo / "sub", str(run_dir), "1", _head(repo), "main")
    assert result.returncode == 2 and "repository root" in result.stderr
    assert not list(run_dir.iterdir())  # nothing planned from the wrong directory


def test_the_wrapper_refuses_arguments_that_would_redirect_the_planner(repo, tmp_path, mktemp_dirs):
    run_dir = mktemp_dirs()
    base = [str(run_dir), "1", _head(repo), "main"]
    for extra in (
        ["--repo", "/etc"],
        ["--output", str(tmp_path / "elsewhere.json")],
        ["--diff-dir", str(tmp_path / "elsewhere")],
        ["--recheck", "x"],
        ["surprise"],
    ):
        result = _wrapper(repo, *base, *extra)
        assert result.returncode == 2 and "unsupported argument" in result.stderr, extra
    assert not (tmp_path / "elsewhere.json").exists() and not (run_dir / "manifest-1.json").exists()


@needs_symlinks
def test_the_wrapper_validates_each_fixed_argument(repo, tmp_path, mktemp_dirs):
    run_dir = mktemp_dirs()
    link = tmp_path / "link"
    link.symlink_to(run_dir)
    sha = _head(repo)
    cases = [
        [str(run_dir), "1; touch x", sha, "main"],  # tag
        [str(run_dir), "1", "abc", "main"],  # merge-base is not a full SHA
        [str(run_dir), "1", sha, "-x"],  # base ref that looks like an option
        [str(run_dir), "1", sha, "ma in"],  # base ref outside the safe charset
        [str(tmp_path / "missing"), "1", sha, "main"],  # run directory does not exist
        [str(link), "1", sha, "main"],  # run directory is a symlink
        [str(repo / "inside"), "1", sha, "main"],  # run directory inside the repository
    ]
    (repo / "inside").mkdir()
    for args in cases:
        result = _wrapper(repo, *args)
        assert result.returncode == 2, (args, result.stderr)
    assert not list(run_dir.iterdir())


def test_the_wrapper_rejections_come_from_the_wrapper_itself(repo, tmp_path, mktemp_dirs):
    run_dir = mktemp_dirs()
    sha = _head(repo)
    cases = [
        [str(run_dir), "1\n", sha, "main"],  # trailing newline in the tag
        [str(run_dir), "1", sha + "\n", "main"],  # trailing newline in the SHA
        [str(run_dir), "1", sha, "main\n"],  # trailing newline in the base ref
        [str(run_dir) + "\n", "1", sha, "main"],  # newline in the run directory
        ["-", "1", sha, "main"],  # cd would go to OLDPWD
        [str(repo), "1", sha, "main"],  # the run directory is the repository
        [str(repo / "sub" / ".."), "1", sha, "main"],  # resolves to the repository
    ]
    for args in _argv_safe(cases):
        result = _wrapper(repo, *args)
        assert result.returncode == 2, args
        assert result.stderr.startswith("git-review-scope-run.sh:"), (args, result.stderr)


@needs_symlinks
def test_the_wrapper_refuses_a_run_directory_behind_a_symlinked_parent_into_the_repo(
    repo, tmp_path
):
    (repo / "tmp.abcdefgh").mkdir(
        mode=0o700
    )  # mktemp-shaped, so only the repository check can refuse
    (tmp_path / "hop").symlink_to(repo)
    result = subprocess.run(
        [BASH, str(WRAPPER), str(tmp_path / "hop" / "tmp.abcdefgh"), "1", _head(repo), "main"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "TMPDIR": str(repo)},
    )
    assert result.returncode == 2 and "outside the repository" in result.stderr


def test_the_wrapper_only_accepts_a_mktemp_shaped_run_directory(repo, tmp_path, mktemp_dirs):
    wrong_name = tmp_path / "run"
    wrong_name.mkdir(mode=0o700)
    wrong_parent = tmp_path / "tmp.abcdefgh"
    wrong_parent.mkdir(mode=0o700)
    loose = mktemp_dirs()
    loose.chmod(0o750)
    sha = _head(repo)
    for target in (wrong_name, wrong_parent, *([] if WINDOWS else [loose])):
        result = _wrapper(repo, str(target), "1", sha, "main")
        assert result.returncode == 2, target
        assert result.stderr.startswith("git-review-scope-run.sh:"), (target, result.stderr)
        assert not list(target.iterdir())  # no manifest or diffs were written there


@needs_unmangled_args
def test_a_pass_through_value_that_looks_like_an_option_stays_a_value(repo, tmp_path, mktemp_dirs):
    run_dir = mktemp_dirs()
    (repo / "a.py").write_text("1")
    _git(repo, "add", "-N", "-A")
    result = _wrapper(repo, str(run_dir), "1", _head(repo), "main", "--scope", "--output=/x")
    assert result.returncode == 0, result.stderr
    assert json.loads((run_dir / "manifest-1.json").read_text())["scope"] == "--output=/x"
    assert not Path("/x").exists()


def test_the_wrapper_drops_environment_that_would_redirect_git_or_python(
    repo, tmp_path, monkeypatch, mktemp_dirs
):
    other = tmp_path / "other"
    other.mkdir()
    _git(other, "init", "-q", "-b", "main")
    run_dir = mktemp_dirs()
    (repo / "a.py").write_text("1")
    _git(repo, "add", "-N", "-A")
    sha = _head(repo)
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    result = _wrapper(repo, str(run_dir), "1", sha, "main")
    assert result.returncode == 0, result.stderr
    paths = [f["path"] for f in json.loads((run_dir / "manifest-1.json").read_text())["files"]]
    assert paths == ["a.py"]


# --- the fixed-shape index copy the skill's allowed-tools grant names (replaces a bare cp grant) --

COPY_INDEX = SCRIPT.with_name("git-review-copy-index.sh")


def _copy_index(repo, *args, env=None):
    return subprocess.run(
        [BASH, str(COPY_INDEX), *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


@needs_mode_bits
def test_the_index_helper_copies_the_real_index_even_when_git_index_file_points_elsewhere(
    repo, tmp_path, mktemp_dirs
):
    run_dir = mktemp_dirs()
    (repo / "a.py").write_text("1")
    _git(repo, "add", "a.py")
    real = (repo / ".git" / "index").read_bytes()
    env = {**os.environ, "GIT_INDEX_FILE": str(tmp_path / "decoy")}
    result = _copy_index(repo, str(run_dir), env=env)
    assert result.returncode == 0, result.stderr
    assert (run_dir / "index").read_bytes() == real
    assert oct((run_dir / "index").stat().st_mode & 0o777) == "0o600"
    assert _copy_index(repo, str(run_dir)).returncode == 2  # never overwrites


@needs_symlinks
def test_the_index_helper_never_writes_through_a_planted_symlink(repo, tmp_path, mktemp_dirs):
    run_dir = mktemp_dirs()
    target = tmp_path / "victim.txt"
    target.write_text("precious")
    (run_dir / "index").symlink_to(target)
    result = _copy_index(repo, str(run_dir))
    assert result.returncode == 2 and "already exists" in result.stderr
    assert target.read_text() == "precious"
    (run_dir / "index").unlink()
    (run_dir / "index").symlink_to(tmp_path / "does-not-exist")  # dangling
    assert _copy_index(repo, str(run_dir)).returncode == 2
    assert not (tmp_path / "does-not-exist").exists()


@needs_mode_bits
def test_the_index_helper_refuses_a_run_directory_others_can_write(repo, mktemp_dirs):
    run_dir = mktemp_dirs()
    for mode in (0o770, 0o707):
        run_dir.chmod(mode)
        result = _copy_index(repo, str(run_dir))
        assert result.returncode == 2 and "writable" in result.stderr, oct(mode)
    assert not (run_dir / "index").exists()


@needs_symlinks
def test_the_index_helper_refuses_a_symlinked_source_index(repo, tmp_path, mktemp_dirs):
    run_dir = mktemp_dirs()
    outside = tmp_path / "other-index"
    outside.write_bytes(b"not the real index")
    index = repo / ".git" / "index"
    index.rename(repo / ".git" / "index.real")
    index.symlink_to(outside)
    result = _copy_index(repo, str(run_dir))
    assert result.returncode == 2, result.stderr
    assert result.stderr.startswith("git-review-copy-index.sh:")
    assert not (run_dir / "index").exists()


def test_the_index_helper_only_accepts_a_mktemp_shaped_run_directory(repo, tmp_path, mktemp_dirs):
    wrong_name = tmp_path / "run"
    wrong_name.mkdir(mode=0o700)
    wrong_parent = tmp_path / "tmp.abcdefgh"
    wrong_parent.mkdir(mode=0o700)
    loose = mktemp_dirs()
    loose.chmod(0o750)
    for target in (wrong_name, wrong_parent, *([] if WINDOWS else [loose]), repo / ".git"):
        result = _copy_index(repo, str(target))
        assert result.returncode == 2, target
        assert result.stderr.startswith("git-review-copy-index.sh:"), (target, result.stderr)
        assert not (target / "index").exists() or target == repo / ".git"


@needs_symlinks
def test_the_index_helper_checks_the_run_directory_and_takes_nothing_else(
    repo, tmp_path, mktemp_dirs
):
    run_dir = mktemp_dirs()
    link = tmp_path / "link"
    link.symlink_to(run_dir)
    (repo / "inside").mkdir()
    cases = [
        [],
        [str(run_dir), "extra"],
        [str(link)],
        [str(tmp_path / "missing")],
        [str(repo / "inside")],
        [str(repo)],
        ["-"],
        [str(run_dir) + "\n"],
    ]
    for args in _argv_safe(cases):
        result = _copy_index(repo, *args)
        assert result.returncode == 2, args
        assert result.stderr.startswith("git-review-copy-index.sh:"), (args, result.stderr)
    assert not list(run_dir.iterdir())


# --- the fixed-shape run-file writer the skill's allowed-tools grant names (replaces Write) ------

WRITE_RUN_FILE = SCRIPT.with_name("git-review-write-run-file.sh")


def _write_run_file(repo, *args, stdin=""):
    return subprocess.run(
        [BASH, str(WRITE_RUN_FILE), *args],
        cwd=repo,
        input=stdin,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def mktemp_dirs():
    """Directories shaped like `mktemp -d` output (tmp.<random>, 0700, under the temp dir)."""
    made: list[Path] = []

    def make() -> Path:
        out = subprocess.run(["mktemp", "-d"], capture_output=True, text=True, check=True)
        raw = out.stdout.strip()
        if os.name == "nt":
            # Git Bash prints /tmp/tmp.X, which Windows Python reads as \tmp\tmp.X and cannot open.
            raw = subprocess.run(
                ["cygpath", "-m", raw], capture_output=True, text=True, check=True
            ).stdout.strip()
        path = Path(raw)
        made.append(path)
        return path

    yield make
    for path in made:
        shutil.rmtree(path, ignore_errors=True)


def _run_dir(mktemp_dirs):
    return mktemp_dirs()


@needs_mode_bits
def test_the_writer_concatenates_stdin_run_files_and_the_fixed_prompt_in_order(
    repo, tmp_path, mktemp_dirs
):
    run_dir = _run_dir(mktemp_dirs)
    (run_dir / "diffs").mkdir()
    (run_dir / "diffs" / "s1.codex.diff").write_text("DIFF\n")
    result = _write_run_file(
        repo, str(run_dir), "out.md", "@plugin:review", "-", "@diffs/s1.codex.diff", stdin="\nMID\n"
    )
    assert result.returncode == 0, result.stderr
    review = (SCRIPT.parent.parent / "skills/cross-model-review/prompts/review.md").read_text()
    assert (run_dir / "out.md").read_text() == review + "\nMID\nDIFF\n"
    assert oct((run_dir / "out.md").stat().st_mode & 0o777) == "0o600"
    again = _write_run_file(repo, str(run_dir), "out.md", "-", stdin="new")  # replaces
    assert again.returncode == 0 and (run_dir / "out.md").read_text() == "new"
    appended = _write_run_file(repo, str(run_dir), "out.md", "--append", "-", stdin="+more")
    assert appended.returncode == 0 and (run_dir / "out.md").read_text() == "new+more"
    assert sorted(p.name for p in run_dir.iterdir()) == ["diffs", "out.md"]  # no temp left behind


@needs_symlinks
def test_the_writer_never_writes_through_a_planted_symlink(repo, tmp_path, mktemp_dirs):
    run_dir = _run_dir(mktemp_dirs)
    victim = tmp_path / "victim.txt"
    victim.write_text("precious")
    (run_dir / "out.md").symlink_to(victim)
    result = _write_run_file(repo, str(run_dir), "out.md", "-", stdin="x")
    assert result.returncode == 0, result.stderr
    assert victim.read_text() == "precious"  # the link itself was replaced, not followed
    assert not (run_dir / "out.md").is_symlink()
    (run_dir / "link.md").symlink_to(victim)
    refused = _write_run_file(repo, str(run_dir), "link.md", "--append", "-", stdin="x")
    assert refused.returncode == 2 and victim.read_text() == "precious"


@needs_symlinks
def test_the_writer_refuses_parts_that_leave_the_run_directory(repo, tmp_path, mktemp_dirs):
    run_dir = _run_dir(mktemp_dirs)
    secret = tmp_path / "secret.txt"
    secret.write_text("S")
    (run_dir / "link").symlink_to(secret)
    (run_dir / "dirlink").symlink_to(tmp_path)
    (run_dir / "sub").mkdir()
    for part in (
        "@link",
        "@dirlink/secret.txt",
        "@../secret.txt",
        "@sub/../../secret.txt",
        f"@{secret}",
        "@sub/",
        "@sub",
        "@missing",
        "@plugin:other",
        "plain",
        "@a b",
    ):
        result = _write_run_file(repo, str(run_dir), "out.md", part)
        assert result.returncode == 2, part
        assert result.stderr.startswith("git-review-write-run-file.sh:"), (part, result.stderr)
    assert not (run_dir / "out.md").exists()  # a bad part leaves no partial file
    assert _write_run_file(repo, str(run_dir), "out.md", "-", "-").returncode == 2
    assert _write_run_file(repo, str(run_dir), "out.md", "@out.md").returncode == 2


@needs_symlinks
def test_the_writer_checks_the_destination_and_the_run_directory(repo, tmp_path, mktemp_dirs):
    run_dir = _run_dir(mktemp_dirs)
    link = tmp_path / "link"
    link.symlink_to(run_dir)
    (repo / "inside").mkdir()
    shared = tmp_path / "shared"
    shared.mkdir(mode=0o700)
    shared.chmod(0o770)
    (run_dir / "adir").mkdir()
    cases = [
        [],
        [str(run_dir)],
        [str(run_dir), "out.md"],
        [str(run_dir), "../x", "-"],
        [str(run_dir), "a/b", "-"],
        [str(run_dir), ".hidden", "-"],
        [str(run_dir), "", "-"],
        [str(run_dir), "x" * 200, "-"],
        [str(run_dir), "adir", "-"],
        [str(run_dir), "missing.md", "--append", "-"],
        [str(link), "out.md", "-"],
        [str(tmp_path / "missing"), "out.md", "-"],
        [str(repo / "inside"), "out.md", "-"],
        [str(repo), "out.md", "-"],
        ["-", "out.md", "-"],
        [str(run_dir) + "\n", "out.md", "-"],
    ]
    if not WINDOWS:
        cases.append([str(shared), "out.md", "-"])  # group-writable, not 0700
    for args in _argv_safe(cases):
        result = _write_run_file(repo, *args, stdin="x")
        assert result.returncode == 2, args
        assert result.stderr.startswith("git-review-write-run-file.sh:"), (args, result.stderr)
    assert sorted(p.name for p in run_dir.iterdir()) == ["adir"]
    assert not list((repo / "inside").iterdir()) and not list(shared.iterdir())


INTENT_ADD = SCRIPT.with_name("git-review-intent-add.sh")


def _intent_add(repo, *args, env=None):
    return subprocess.run(
        [BASH, str(INTENT_ADD), *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


def _listed(repo, index):
    out = subprocess.run(
        ["git", "ls-files"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, "GIT_INDEX_FILE": str(index)},
    )
    return out.stdout.split()


def test_the_intent_add_helper_only_touches_the_run_directorys_index(repo, mktemp_dirs):
    run_dir = mktemp_dirs()
    (repo / "new.txt").write_text("brand new\n")
    real_index = repo / ".git" / "index"
    before = real_index.read_bytes()
    copied = subprocess.run(["cp", str(real_index), str(run_dir / "index")], check=False)
    assert copied.returncode == 0
    env = {**os.environ, "GIT_INDEX_FILE": str(real_index)}  # a caller pointing at the real index
    result = _intent_add(repo, str(run_dir), env=env)
    assert result.returncode == 0, result.stderr
    assert "new.txt" in _listed(repo, run_dir / "index")
    assert real_index.read_bytes() == before  # the real index was never written
    assert "new.txt" not in _listed(repo, real_index)


def test_the_intent_add_index_override_is_what_protects_the_real_index(repo, tmp_path, mktemp_dirs):
    """Mutation check: without the helper's own index override, the real index gets written."""
    source = INTENT_ADD.read_text()
    override = "export GIT_INDEX_FILE=$index\n"
    assert source.count(override) == 1
    mutant = tmp_path / "git-review-intent-add-mutant.sh"
    mutant.write_text(source.replace(override, ""))
    # the helper sources these from its own directory, so the mutant needs copies
    for name in ("git-review-run-dir.sh", "git-review-path.sh"):
        (tmp_path / name).write_text(INTENT_ADD.with_name(name).read_text())
    run_dir = mktemp_dirs()
    (repo / "new.txt").write_text("brand new\n")
    real_index = repo / ".git" / "index"
    result = subprocess.run(
        [BASH, str(mutant), str(run_dir)], cwd=repo, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert "new.txt" in _listed(repo, real_index)  # the mutant leaks: the test above can tell


@needs_symlinks
def test_the_intent_add_helper_never_writes_through_a_planted_symlink(repo, tmp_path, mktemp_dirs):
    run_dir = mktemp_dirs()
    (repo / "new.txt").write_text("x")
    victim = tmp_path / "victim-index"
    victim.write_bytes(b"precious")
    (run_dir / "index").symlink_to(victim)
    result = _intent_add(repo, str(run_dir))
    assert result.returncode == 2 and "regular file" in result.stderr
    assert victim.read_bytes() == b"precious"


@needs_symlinks
def test_the_intent_add_helper_checks_the_run_directory_and_the_pathspec(
    repo, tmp_path, mktemp_dirs
):
    (repo / "new.txt").write_text("x")
    wrong_name = tmp_path / "run"
    wrong_name.mkdir(mode=0o700)
    loose = mktemp_dirs()
    loose.chmod(0o750)
    link = tmp_path / "link"
    link.symlink_to(mktemp_dirs())
    good = mktemp_dirs()
    cases = [
        [],
        [str(good), "a", "b"],
        [str(wrong_name)],
        *([] if WINDOWS else [[str(loose)]]),
        [str(link)],
        [str(repo)],
        [str(repo / ".git")],
        ["-x"],
        [str(good), "a\nb"],
    ]
    for args in _argv_safe(cases):
        result = _intent_add(repo, *args)
        assert result.returncode == 2, args
        assert result.stderr.startswith("git-review-intent-add.sh:"), (args, result.stderr)
    assert not list(good.iterdir()) and not list(wrong_name.iterdir())
    # a pathspec that looks like an option is a pathspec, never an option
    odd = _intent_add(repo, str(good), "--all")
    assert odd.returncode == 0 and not list(
        good.iterdir()
    )  # it matches no file, so nothing is added


def test_the_intent_add_helper_does_not_run_a_hook_from_the_reviewed_tree(
    repo, tmp_path, mktemp_dirs
):
    hooks = repo / ".githooks"
    hooks.mkdir()
    marker = tmp_path / "hook-ran"
    hook = hooks / "post-index-change"
    hook.write_text(f"#!/bin/sh\necho ran >> '{marker}'\n")
    hook.chmod(0o755)
    _git(repo, "config", "core.hooksPath", ".githooks")
    (repo / "new.txt").write_text("x")
    control_dir = mktemp_dirs()
    control = subprocess.run(  # the premise: a plain intent-add does fire the hook
        ["git", "add", "-N", "--", "new.txt"],
        cwd=repo,
        env={**os.environ, "GIT_INDEX_FILE": str(control_dir / "index")},
        capture_output=True,
        check=False,
    )
    if control.returncode != 0 or not marker.exists():
        pytest.skip("this git does not run post-index-change for an intent-add")
    marker.unlink()
    run_dir = mktemp_dirs()
    result = _intent_add(repo, str(run_dir))
    assert result.returncode == 0, result.stderr
    assert "new.txt" in _listed(repo, run_dir / "index")
    assert not marker.exists()


def test_the_intent_add_helper_ignores_inherited_git_variables(repo, tmp_path, mktemp_dirs):
    run_dir = mktemp_dirs()
    (repo / "new.txt").write_text("x")
    other = tmp_path / "other"
    other.mkdir()
    _git(other, "init", "-q", "-b", "main")
    real_index = repo / ".git" / "index"
    before = real_index.read_bytes()
    env = {**os.environ, "GIT_DIR": str(other / ".git"), "GIT_WORK_TREE": str(other)}
    env["GIT_CONFIG_GLOBAL"] = str(tmp_path / "evil-config")
    result = _intent_add(repo, str(run_dir), env=env)
    assert result.returncode == 0, result.stderr
    assert "new.txt" in _listed(repo, run_dir / "index")  # the cwd repository, not $GIT_DIR's
    assert real_index.read_bytes() == before


def test_the_intent_add_helper_refuses_a_wrong_parent_and_a_non_file_index(
    repo, tmp_path, mktemp_dirs
):
    (repo / "new.txt").write_text("x")
    wrong_parent = tmp_path / "tmp.abcdefgh"
    wrong_parent.mkdir(mode=0o700)
    assert _intent_add(repo, str(wrong_parent)).returncode == 2
    assert not list(wrong_parent.iterdir())
    run_dir = mktemp_dirs()
    (run_dir / "index").mkdir()
    result = _intent_add(repo, str(run_dir))
    assert result.returncode == 2 and "regular file" in result.stderr


def test_the_writer_only_accepts_a_mktemp_shaped_run_directory(repo, tmp_path, mktemp_dirs):
    good = mktemp_dirs()
    assert _write_run_file(repo, str(good), "out.md", "-", stdin="ok").returncode == 0
    wrong_name = tmp_path / "run"  # owned, 0700, outside the repo, but not tmp.<random>
    wrong_name.mkdir(mode=0o700)
    wrong_parent = tmp_path / "tmp.abcdefgh"  # right name, not directly under the temp dir
    wrong_parent.mkdir(mode=0o700)
    loose = mktemp_dirs()
    loose.chmod(0o750)  # right shape, but not exactly 0700
    home_like = tmp_path / "home"
    (home_like / ".claude").mkdir(parents=True, mode=0o700)
    loose_dirs = [] if WINDOWS else [loose]
    for target in (wrong_name, wrong_parent, *loose_dirs, home_like / ".claude", repo / ".git"):
        result = _write_run_file(repo, str(target), "settings.json", "-", stdin="x")
        assert result.returncode == 2, target
        assert result.stderr.startswith("git-review-write-run-file.sh:"), (target, result.stderr)
        assert not (target / "settings.json").exists()
    assert not list(wrong_name.iterdir()) and not list(wrong_parent.iterdir())


@needs_mode_bits
def test_the_writer_append_keeps_the_owner_only_mode_and_drops_git_config_variables(
    repo, mktemp_dirs
):
    run_dir = _run_dir(mktemp_dirs)
    old = run_dir / "out.md"
    old.write_text("A")
    old.chmod(0o644)
    result = _write_run_file(repo, str(run_dir), "out.md", "--append", "-", stdin="B")
    assert result.returncode == 0, result.stderr
    assert old.read_text() == "AB" and oct(old.stat().st_mode & 0o777) == "0o600"
    env = {**os.environ, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.worktree"}
    env["GIT_CONFIG_VALUE_0"] = str(run_dir)
    ran = subprocess.run(
        [BASH, str(WRITE_RUN_FILE), str(run_dir), "env.md", "-"],
        cwd=repo,
        input="x",
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert ran.returncode == 0, ran.stderr  # no hijacked rev-parse: still sees the real repo


@pytest.mark.parametrize(
    "path",
    [
        ".env",
        "app/.env.local",
        "deploy-credentials.txt",
        "config/Secrets/prod.yaml",
        "API_TOKEN",
        "my password.txt",
        "keys/server.PEM",
        "id_ed25519",
        ".npmrc",
        "a/service-account.json",
        "x.env",
        ".env/prod",
        ".envrc",
        "id_rsa.old",
        "server.key.bak",
        "vault.kdbx",
        "service-account-prod.json",
        "id_rsa_backup",
        "prod_id_rsa",
        ".npmrc.bak",
        "key.ppk",
        "apns.p8",
        "release.keystore",
        "prod.tfvars",
        "terraform.tfstate.backup",
        "kubeconfig",
    ],
)
def test_a_sensitive_name_is_recognised(path):
    assert M.common.is_sensitive(path)


@pytest.mark.parametrize("path", ["README.md", "environment.py", "keyboard.py", "a.keys"])
def test_an_ordinary_name_is_not_sensitive(path):
    assert not M.common.is_sensitive(path)


def test_the_planner_covers_every_commit_scan_pattern():
    """The planner's list follows git-scan-staged-files.sh's `case` patterns (#697)."""
    text = SCRIPT.with_name("git-scan-staged-files.sh").read_text(encoding="utf-8")
    block = text.split('case "$name" in', 1)[1].split(")", 1)[0]
    patterns = [p.strip("\\\n ") for p in block.split("|")]
    assert len(patterns) > 10
    for pattern in patterns:
        assert M.common.is_sensitive("dir/" + pattern.replace("*", "x")), pattern


def test_end_to_end_a_sensitive_untracked_file_never_reaches_codex(repo, tmp_path, mktemp_dirs):
    run_dir = mktemp_dirs()
    shutil.copyfile(repo / ".git/index", run_dir / "index")
    (repo / "deploy-credentials.txt").write_text("TOKEN=dummy697\n", encoding="utf-8")
    (repo / "plain697.txt").write_text("plain\n", encoding="utf-8")
    env = {**os.environ, "GIT_INDEX_FILE": str(run_dir / "index")}
    subprocess.run(["git", "add", "-N", "."], cwd=repo, env=env, check=True)
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    out, diffs = tmp_path / "m.json", tmp_path / "diffs"
    argv = ["--merge-base", base, "--base-ref", "main", "--output", str(out)]
    subprocess.run(
        [sys.executable, str(SCRIPT), *argv, "--diff-dir", str(diffs)],
        cwd=repo,
        env=env,
        check=True,
    )
    manifest = json.loads(out.read_text(encoding="utf-8"))
    eligible = {f["path"]: f["codex_eligible"] for f in manifest["files"]}
    assert eligible["deploy-credentials.txt"] is False and eligible["plain697.txt"] is True
    assert manifest["sensitive_paths"] == ["deploy-credentials.txt"]
    assert any("sensitive file name" in note for note in manifest["inspection_limits"])
    codex = b"".join(f.read_bytes() for f in diffs.glob("*.codex.diff"))
    assert b"dummy697" not in codex and b"plain697" in codex


def _run_planner(repo, tmp_path, base, *extra):
    out, diffs = tmp_path / "m.json", tmp_path / "diffs"
    argv = ["--merge-base", base, "--base-ref", "main", "--output", str(out), *extra]
    argv += ["--diff-dir", str(diffs)]
    subprocess.run([sys.executable, str(SCRIPT), *argv], cwd=repo, check=True)
    return json.loads(out.read_text(encoding="utf-8")), diffs


@pytest.mark.parametrize("scope", [[], ["--scope", "conf*"]])
def test_a_file_that_replaced_a_folder_never_shows_the_folders_files_to_codex(
    repo, tmp_path, scope
):
    ident = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    (repo / "config").mkdir()
    (repo / "config/deploy-secret.txt").write_text("dummy697\n", encoding="utf-8")
    subprocess.run(["git", "add", "config"], cwd=repo, check=True)
    subprocess.run(["git", *ident, "commit", "-qm", "c"], cwd=repo, check=True)
    base = _head(repo)
    shutil.rmtree(repo / "config")
    (repo / "config").write_text("plain\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A", "config"], cwd=repo, check=True)
    manifest, diffs = _run_planner(repo, tmp_path, base, *scope)
    eligible = {f["path"]: f["codex_eligible"] for f in manifest["files"]}
    assert eligible["config"] is False
    assert b"dummy697" not in b"".join(f.read_bytes() for f in diffs.glob("*.codex.diff"))
    native = b"".join(f.read_bytes() for f in diffs.glob("*.diff") if ".codex." not in f.name)
    assert b"dummy697" in native


def test_sensitive_paths_name_files_outside_the_scope_too(repo, tmp_path):
    (repo / "deploy-credentials.txt").write_text("x\n", encoding="utf-8")  # untracked
    (repo / "in_scope.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "-N", "in_scope.py"], cwd=repo, check=True)
    manifest, _ = _run_planner(repo, tmp_path, _head(repo), "--scope", "in_scope.py")
    assert [f["path"] for f in manifest["files"]] == ["in_scope.py"]
    assert manifest["sensitive_paths"] == ["deploy-credentials.txt"]


@pytest.mark.skipif(os.name == "nt", reason="bash resolves a bare name differently there")
def test_a_shell_helper_run_by_its_bare_name_says_so():
    for name in ("copy-index", "blind-dir", "intent-add", "scope-run", "write-run-file"):
        result = subprocess.run(
            [BASH, f"git-review-{name}.sh", "x"], cwd=SCRIPT.parent, capture_output=True, text=True
        )
        assert result.returncode == 2 and "run this helper by its path" in result.stderr


def test_the_intent_add_helper_reports_a_git_failure_but_not_a_deletion_only_scope(
    repo, mktemp_dirs
):
    run_dir = mktemp_dirs()
    shutil.copyfile(repo / ".git/index", run_dir / "index")
    assert _intent_add(repo, str(run_dir), "no-such-file.txt").returncode == 0
    (repo / "new697.txt").write_text("x\n", encoding="utf-8")
    (run_dir / "index.lock").touch()
    result = _intent_add(repo, str(run_dir))
    assert result.returncode == 2
    assert "could not intent-add" in result.stderr


@pytest.mark.skipif(os.name == "nt", reason="uses a shell script as the planted program")
def test_the_planner_never_runs_a_git_from_the_repository(repo, monkeypatch):
    planted = repo / "git"
    planted.write_text("#!/bin/sh\ntouch ran697\n", encoding="utf-8")
    planted.chmod(0o755)
    real = os.environ["PATH"]
    monkeypatch.setenv("PATH", os.pathsep.join(["", ".", real]))
    assert M._git(repo, "rev-parse", "HEAD").returncode == 0
    monkeypatch.setenv("PATH", os.pathsep.join([str(repo), real]))
    refused = M._git(repo, "rev-parse", "HEAD")
    assert refused.returncode == 127 and b"inside the repository" in refused.stderr
    assert not (repo / "ran697").exists()


def test_the_unscoped_fallback_pattern_agrees_with_the_planner():
    """scoped-review.md section 7's grep pattern is a second copy of is_sensitive (#697)."""
    skill = SCRIPT.parents[1] / "skills/cross-model-review/references/scoped-review.md"
    text = skill.read_text(encoding="utf-8")
    pattern = text.split("grep -iE\n   '", 1)[1].split("'", 1)[0]
    names = [".env", "a/.envrc", "x.env", "k.pem", "k.key.bak", "prod_id_rsa", "api_token.txt"]
    names += ["service-account-x.json", ".npmrc.bak", "kubeconfig", "a.tfvars", ".env/prod"]
    names += ["README.md", "environment.py", "keyboard.py", "a.keys", "src/app.py"]
    for name in names:
        hit = re.search(pattern, name, re.IGNORECASE) is not None
        assert hit == M.common.is_sensitive(name), name


@pytest.mark.skipif(os.name == "nt", reason="uses a shell script as the planted program")
@pytest.mark.parametrize(
    "helper",
    ["copy-index.sh", "blind-dir.sh", "intent-add.sh", "scope-run.sh", "write-run-file.sh"],
)
def test_the_shell_helpers_never_run_a_program_from_the_repository(
    repo, mktemp_dirs, monkeypatch, helper
):
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    planted = repo / "bin"
    planted.mkdir()
    for name in ("git", "python3", "find", "basename", "dirname"):
        (planted / name).write_text('#!/bin/sh\ntouch "$0.ran"\n', encoding="utf-8")
        (planted / name).chmod(0o755)
    run_dir = mktemp_dirs()
    if helper not in ("copy-index.sh", "blind-dir.sh"):
        shutil.copyfile(repo / ".git/index", run_dir / "index")
    args = {"scope-run.sh": ["1", head, "main"], "write-run-file.sh": ["out.md", "-"]}
    bash = shutil.which("bash")
    assert bash is not None
    monkeypatch.setenv("PATH", os.pathsep.join([str(planted), os.environ["PATH"]]))
    script = SCRIPT.with_name(f"git-review-{helper}")
    argv = [bash, str(script), str(run_dir), *args.get(helper, [])]
    ran = subprocess.run(argv, cwd=repo, input="x", capture_output=True, text=True)
    assert not list(planted.glob("*.ran")), ran.stderr
    assert ran.returncode == 0, ran.stderr


def test_every_shell_helper_sources_the_path_filter_by_either_separator():
    """Git Bash can pass a helper's own path with backslashes, which `%/*` would not strip."""
    for name in ("copy-index", "blind-dir", "intent-add", "scope-run", "write-run-file"):
        text = SCRIPT.with_name(f"git-review-{name}.sh").read_text(encoding="utf-8")
        line = next(s for s in text.splitlines() if s.startswith("source"))
        assert line.startswith(r'source "${BASH_SOURCE[0]%[/\\]*}/git-review-path.sh" || exit 2'), (
            name
        )


CMR_SKILL = SCRIPT.parents[1] / "skills/cross-model-review/SKILL.md"


def _skill_path_filter() -> str:
    """The PATH filter lines of the skill's inline Preflight chain."""
    lines = CMR_SKILL.read_text(encoding="utf-8").splitlines()
    start = next(i for i, s in enumerate(lines) if s.startswith("_rv_common() {"))
    return "\n".join(lines[start : start + 3])


# The helpers source the filter under these settings, so it must not trip either of them.
_HELPER_STRICTNESS = "set -Eeuo pipefail\ntrap 'exit 2' ERR\n"
# The filter must work in bash (as the helpers run it) and in zsh (an inline run's shell).
_SHELLS = [
    pytest.param(BASH, _HELPER_STRICTNESS, id="bash-strict"),
    pytest.param(
        shutil.which("zsh") or "zsh",
        "",
        id="zsh",
        marks=pytest.mark.skipif(not shutil.which("zsh"), reason="zsh is not installed"),
    ),
]


def test_the_skill_text_has_no_argument_placeholders():
    """Issue #894: a dispatch with arguments rewrote `$1` in the chain; the filter never ended."""
    text = CMR_SKILL.read_text(encoding="utf-8")
    assert re.findall(r"\$(?:[0-9]|\{[0-9]|ARGUMENTS)", text) == []


def test_the_skill_chain_carries_the_path_filter_lines_of_the_script():
    text = SCRIPT.with_name("git-review-path.sh").read_text(encoding="utf-8")
    block = text.split("# >>> path filter\n", 1)[1].split("\n# <<< path filter", 1)[0]
    assert _skill_path_filter() == block


def _bash_path(path: Path) -> str:
    """The path as Git Bash spells it on Windows (/c/...), unchanged elsewhere."""
    if os.name != "nt":
        return str(path)
    return subprocess.run(
        ["cygpath", "-u", str(path)], capture_output=True, text=True, check=True
    ).stdout.strip()


def _run_skill_path_filter(
    cwd: Path, entries, prelude: str = "", wrap=(), shell: str = BASH, timeout: int = 30
) -> list[str]:
    """Run the skill's own filter lines on a PATH of `entries`; return PATH_FILTERED and PATH.

    PATH is set inside the script, so Git Bash never rewrites it as a Windows path list.
    `prelude` is shell text run first (before PATH is narrowed). `wrap` is a command that runs
    bash (strace, bwrap). `shell` is the shell that runs the chain (bash, or zsh). `timeout` is
    raised for a 33-link walk, which starts two processes per link (slow on Windows under load).
    """
    path = ":".join(_bash_path(p) for p in entries)
    chain = f"{prelude}PATH={shlex.quote(path)}\n{_skill_path_filter()}\n"
    chain += 'printf "%s\\0%s" "${PATH_FILTERED:-0}" "$PATH"\n'
    # A stray shell positional must not reach the helpers. The chain goes in on stdin: as a `-c`
    # argument from a Windows process, Git Bash silently cuts it at about 8190 characters
    # (#945, measured), which the filter and four long temporary paths now exceed.
    ran = subprocess.run(
        [*wrap, shell, "-s", "diff"],
        input=chain,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    assert ran.returncode == 0, ran.stderr
    return ran.stdout.split("\0")


def test_the_skill_path_filter_drops_checkout_and_worktree_entries_and_ends(plain_repo, tmp_path):
    _git(plain_repo, "worktree", "add", "-q", str(tmp_path / "wt"))
    outside, in_repo, in_worktree = tmp_path / "outside", plain_repo / "bin", tmp_path / "wt/bin"
    for folder in (outside, in_repo, in_worktree):
        folder.mkdir()
    out = _run_skill_path_filter(plain_repo, (outside, in_repo, in_worktree))
    assert out == ["1", _bash_path(outside)]


@pytest.mark.skipif(os.name == "nt", reason="links and newline file names are POSIX-only here")
@needs_symlinks
def test_the_skill_path_filter_drops_links_that_lead_inside(plain_repo, tmp_path):
    _git(plain_repo, "worktree", "add", "-q", str(tmp_path / "wt"))
    in_repo, in_worktree = plain_repo / "bin", tmp_path / "wt/bin"
    outside, links, to_worktree = tmp_path / "outside", tmp_path / "links", tmp_path / "to-wt"
    through, newline_dir = tmp_path / "through", tmp_path / "evil\n"
    newline_target, hop = tmp_path / "newline-target", tmp_path / "hop"
    entries = (outside, links, to_worktree, through, newline_dir, newline_target)
    for folder in (in_repo, in_worktree, hop, *entries):
        folder.mkdir()
    (in_repo / "git").write_text("#!/bin/sh\n")
    (in_worktree / "git").write_text("#!/bin/sh\n")
    (links / "git").symlink_to(in_repo / "git")  # a link from outside that leads inside
    (to_worktree / "git").symlink_to(in_worktree / "git")  # one that leads into the other worktree
    (tmp_path / "folder-link").symlink_to(in_repo, target_is_directory=True)
    (through / "git").symlink_to(tmp_path / "folder-link/git")  # one that passes a folder link
    # A captured name loses its trailing newlines, so these were kept before:
    (newline_dir / "git").symlink_to(in_repo / "git")  # a folder whose name ends in one
    (hop / "git\n").symlink_to(in_repo / "git")
    (newline_target / "git").symlink_to(hop / "git\n")  # a link whose target's name ends in one
    resolves_to_newline = tmp_path / "plain-name"  # an entry that resolves to such a folder
    resolves_to_newline.symlink_to(newline_dir, target_is_directory=True)
    parent_link = tmp_path / "parent-link"  # a link whose target's folder resolves to such a folder
    parent_link.mkdir()
    (parent_link / "git").symlink_to(resolves_to_newline / "git")
    harmless = tmp_path / "harmless\nname"  # a control character alone drops the entry
    harmless.mkdir()
    (harmless / "git").write_text("#!/bin/sh\n")
    extra = (resolves_to_newline, parent_link, harmless)
    out = _run_skill_path_filter(plain_repo, (*entries, *extra))
    assert out == ["1", str(outside)]


@pytest.mark.skipif(os.name == "nt", reason="Windows does not allow a newline in a file name")
def test_the_skill_path_filter_keeps_nothing_when_the_git_directory_path_holds_a_newline(
    tmp_path, monkeypatch
):
    """`read` used to stop at the newline, so the common git directory was a different path."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    repo = tmp_path / "a\nb" / "repo"
    repo.parent.mkdir()
    _git(tmp_path, "init", "-q", "-b", "main", str(repo))
    (repo / "k").write_text("k")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "b")
    _git(repo, "worktree", "add", "-q", str(tmp_path / "wt"))
    _git(repo, "worktree", "add", "-q", str(tmp_path / "wt2"))
    sibling, outside = tmp_path / "wt2/bin", tmp_path / "outside"
    for folder in (sibling, outside):
        folder.mkdir()
    assert _run_skill_path_filter(tmp_path / "wt", (outside, sibling)) == ["0", ""]


@pytest.mark.skipif(os.name == "nt", reason="Windows does not allow a carriage return in a name")
def test_the_skill_path_filter_drops_a_folder_whose_git_directory_ends_in_a_carriage_return(
    plain_repo, tmp_path
):
    """A trailing CR is part of the path, not a line ending: stripping it named another folder."""
    gitdir = tmp_path / "gd\r"
    gitdir.mkdir()
    (gitdir / "commondir").write_text(f"{plain_repo / '.git'}\n")
    fake, outside = tmp_path / "fake", tmp_path / "outside"
    for folder in (fake / "bin", outside):
        folder.mkdir(parents=True)
    (fake / ".git").write_text(f"gitdir: {gitdir}\n")
    assert _run_skill_path_filter(plain_repo, (outside, fake / "bin")) == ["1", str(outside)]


@pytest.mark.skipif(os.name == "nt", reason="the fixture's gitdir is a POSIX root path")
def test_the_skill_path_filter_drops_every_entry_when_the_git_directory_is_the_root(tmp_path):
    """The walk up from an entry stops before `/`, so a git directory at `/` matched nothing.

    `/` holds no `HEAD`, so this `gitdir:` is one git would not accept and the chain keeps no
    entry before any is tested; the bwrap test below covers a real git directory at `/`.
    """
    session, outside = tmp_path / "session", tmp_path / "outside"
    for folder in (session, outside):
        folder.mkdir()
    (session / ".git").write_text("gitdir: /\n")
    assert _run_skill_path_filter(session, (outside, Path("/usr/bin"))) == ["0", ""]


def _strace_file_lookups(trace: Path) -> tuple[str, ...]:
    """A command that runs bash under strace, logging file lookups to `trace`; skips without one."""
    probe = ("strace", "-o", os.devnull, "true")
    if not shutil.which("strace") or subprocess.run(probe, check=False).returncode != 0:
        pytest.skip("needs a working strace")
    return ("strace", "-f", "-e", "trace=%file", "-o", str(trace))


@pytest.mark.skipif(os.name == "nt", reason="needs strace")
@needs_symlinks
def test_the_skill_path_filter_never_follows_a_link_in_an_entry_spelled_inside(
    plain_repo, tmp_path
):
    """Git Bash would open a committed `.venv -> //host/share` link (an SMB lookup) to resolve."""
    far, outside, trace = tmp_path / "far", tmp_path / "outside", tmp_path / "trace"
    for folder in (far / "bin", outside):
        folder.mkdir(parents=True)
    (plain_repo / ".venv").symlink_to(far)
    wrap = _strace_file_lookups(trace)
    out = _run_skill_path_filter(plain_repo, (plain_repo / ".venv" / "bin", outside), wrap=wrap)
    assert out == ["1", str(outside)]
    assert str(plain_repo / ".venv") not in trace.read_text(encoding="utf-8", errors="replace")


@pytest.mark.skipif(os.name == "nt", reason="links are POSIX-only here")
@needs_symlinks
def test_the_skill_path_filter_never_follows_a_link_under_the_main_checkout_from_a_worktree(
    plain_repo, tmp_path
):
    """From a linked worktree (`commondir` is `../..`) the main checkout and `.git` still match."""
    main = plain_repo.resolve()
    far, outside, trace = tmp_path / "far", tmp_path / "outside", tmp_path / "trace"
    for folder in (far / "bin", outside):
        folder.mkdir(parents=True)
    linked = tmp_path / "linked"
    _git(main, "worktree", "add", "-q", "-b", "linked", str(linked))
    (main / ".venv").symlink_to(far)
    (main / ".git" / "lnk").symlink_to(far)
    entries = (main / ".venv" / "bin", main / ".git" / "lnk" / "bin", outside)
    assert _run_skill_path_filter(linked, entries) == ["1", str(outside)]
    wrap = _strace_file_lookups(trace)  # the no-lookup part needs strace; skips without it
    out = _run_skill_path_filter(linked, entries, wrap=wrap)
    assert out == ["1", str(outside)]
    lookups = trace.read_text(encoding="utf-8", errors="replace")
    assert str(main / ".venv") not in lookups
    assert str(main / ".git" / "lnk") not in lookups


@pytest.mark.skipif(os.name == "nt", reason="Windows does not allow a carriage return in a name")
@needs_symlinks
def test_the_skill_path_filter_stops_on_a_crlf_commondir_that_resolves_cleanly(
    plain_repo, tmp_path
):
    """Resolving the git directory must not wash a control character out of its spelling."""
    main = plain_repo.resolve()
    outside = tmp_path / "outside"
    outside.mkdir()
    linked = tmp_path / "linked"
    _git(main, "worktree", "add", "-q", "-b", "linked", str(linked))
    (main / ".git" / "worktrees" / "linked" / "commondir").write_bytes(b"../..\r\n")
    (main / ".git" / "worktrees" / "..\r").symlink_to(main / ".git")
    assert _run_skill_path_filter(linked, (outside,)) == ["0", ""]


@pytest.mark.skipif(os.name == "nt", reason="needs strace")
@needs_symlinks
def test_the_skill_path_filter_never_looks_up_a_double_slash_path(plain_repo, tmp_path):
    """Git Bash reads `//name` as a network (UNC) path, so no join may put a slash after `/`."""
    outside, climb = tmp_path / "outside", tmp_path / "climb"
    for folder in (outside, climb):
        folder.mkdir()
    # From the resolved folder, as the filter's `cd -P` sees it, so its folder resolves to `/`.
    (climb / "sh").symlink_to(os.path.relpath("/usr", climb.resolve()))
    assert os.path.realpath(climb / "sh") == os.path.realpath("/usr")
    trace = tmp_path / "trace"
    wrap = _strace_file_lookups(trace)
    for cwd in (Path("/"), plain_repo):
        out = _run_skill_path_filter(cwd, (Path("/"), outside, climb), wrap=wrap)
        lookups = re.findall(r'"//[^"]*"', trace.read_text(encoding="utf-8", errors="replace"))
        assert not lookups, (cwd, sorted(set(lookups)))
    assert out == ["0", f"/:{outside}:{climb}"]


@pytest.mark.skipif(os.name == "nt", reason="links are POSIX-only here")
@needs_symlinks
@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_keeps_nothing_below_a_git_entry_git_would_not_accept(
    plain_repo, tmp_path, shell, prelude
):
    """git skips such a `.git` and walks on to the real checkout; the filter stopped there."""
    outside, inside = tmp_path / "outside", plain_repo / "bin"
    for folder in (outside, inside):
        folder.mkdir()
    # git needs HEAD, objects/ and refs/ in a `.git` folder; it skips one without them.
    parts = {"empty": (), "head": ("HEAD",), "head-objects": ("HEAD", "objects/")}
    for name, files in parts.items():
        (plain_repo / name / ".git").mkdir(parents=True)
        for part in files:
            path = plain_repo / name / ".git" / part.rstrip("/")
            path.mkdir() if part.endswith("/") else path.write_text("ref: refs/heads/main\n")
    for name in ("dangling", "missing"):
        (plain_repo / name).mkdir()
    (plain_repo / "dangling" / ".git").symlink_to(tmp_path / "nowhere")
    (plain_repo / "missing" / ".git").write_text(f"gitdir: {tmp_path / 'nowhere'}\n")
    # A `.git` file naming an existing folder git would not accept: no HEAD, no objects/refs, or
    # a worktree-style `commondir` leading to a folder without them.
    empty_common = tmp_path / "empty-common"
    empty_common.mkdir()
    files = {
        "file-empty": {},
        "file-head": {"HEAD": "ref: refs/heads/main\n"},
        "file-commondir": {"HEAD": "ref: refs/heads/main\n", "commondir": f"{empty_common}\n"},
    }
    for name, contents in files.items():
        target = tmp_path / f"{name}-dir"
        target.mkdir()
        for part, text in contents.items():
            (target / part).write_text(text)
        (plain_repo / name).mkdir()
        (plain_repo / name / ".git").write_text(f"gitdir: {target}\n")
    # A `HEAD` git's `validate_headref` refuses, in a `.git` folder and behind a `.git` file, and
    # a `.git` file without the `gitdir: ` prefix naming a valid folder (PR #943 round 2).
    bad_heads = {
        "head-garbage": "garbage\n",
        "head-short-hex": "deadbeef\n",
        "head-ref-outside-refs": "ref: heads/main\n",
        "head-ref-then-hex": "ref: " + "a" * 40 + "\n",
        "head-empty": "",
        "head-ref-past-255": "ref:" + " " * 260 + "refs/heads/main\n",
        # git's own white space is space, tab, LF and CR only (security M1).
        "head-ref-vertical-tab": "ref:\vrefs/heads/main\n",
        "head-ref-form-feed": "ref:\frefs/heads/main\n",
        "head-ref-ideographic-space": "ref:　refs/heads/main\n",
        "head-hex-accented": "á" + "a" * 39 + "\n",
        # `read -d ''` stops at the first NUL, as git's C string does: this reads as `ref:`.
        "head-ref-nul": "ref:\0refs/heads/main\n",
    }
    for name, text in bad_heads.items():
        for part in ("objects", "refs"):
            (plain_repo / name / ".git" / part).mkdir(parents=True)
        (plain_repo / name / ".git" / "HEAD").write_text(text)
    (plain_repo / "head-link-outside-refs" / ".git" / "objects").mkdir(parents=True)
    (plain_repo / "head-link-outside-refs" / ".git" / "refs").mkdir()
    (plain_repo / "head-link-outside-refs" / ".git" / "HEAD").symlink_to("objects")
    valid = tmp_path / "valid-gitdir"
    for part in ("objects", "refs"):
        (valid / part).mkdir(parents=True)
    (valid / "HEAD").write_text("ref: refs/heads/main\n")
    bad_target = tmp_path / "bad-head-gitdir"
    for part in ("objects", "refs"):
        (bad_target / part).mkdir(parents=True)
    (bad_target / "HEAD").write_text("garbage\n")
    # Over 8192 characters, a `.git` file or a `commondir` is rejected, not read whole (round 4).
    big_common = tmp_path / "big-common-gitdir"
    for part in ("objects", "refs"):
        (big_common / part).mkdir(parents=True)
    (big_common / "HEAD").write_text("ref: refs/heads/main\n")
    (big_common / "commondir").write_text(f"{valid}" + "/" * 9000 + "\n")
    # Round 8 (P): git dies on a `commondir` that is a folder, a FIFO or a dangling link; skipping
    # it as absent would accept the gitdir itself, which has HEAD, objects/ and refs/.
    odd_commondirs = ("folder", "fifo", "dangling")
    for kind in odd_commondirs:
        target = tmp_path / f"commondir-{kind}-gitdir"
        for part in ("objects", "refs"):
            (target / part).mkdir(parents=True)
        (target / "HEAD").write_text("ref: refs/heads/main\n")
        common = target / "commondir"
        if kind == "folder":
            common.mkdir()
        elif kind == "fifo":
            # The test skips on Windows; ty checks os.mkfifo against the platform it runs on.
            if sys.platform != "win32":
                os.mkfifo(common)
        else:
            common.symlink_to(tmp_path / "nowhere")
        (plain_repo / f"file-commondir-{kind}").mkdir()
        (plain_repo / f"file-commondir-{kind}" / ".git").write_text(f"gitdir: {target}\n")
    for name, text in (
        ("file-no-prefix", f"{valid}\n"),
        ("file-bad-head", f"gitdir: {bad_target}\n"),
        ("file-over-limit", f"gitdir: {valid}" + "/" * 9000 + "\n"),
        ("file-big-commondir", f"gitdir: {big_common}\n"),
    ):
        (plain_repo / name).mkdir()
        (plain_repo / name / ".git").write_text(text)
    extra = (
        *bad_heads,
        "head-link-outside-refs",
        "file-no-prefix",
        "file-bad-head",
        "file-over-limit",
        "file-big-commondir",
        *(f"file-commondir-{kind}" for kind in odd_commondirs),
    )
    # A rejected `.git` must not reach the `commondir` step: a committed `\x01/commondir` beside
    # it, read relative to the working directory, would swap in a clean, valid-looking directory.
    planted = plain_repo / "planted"
    (planted / "fake" / "objects").mkdir(parents=True)
    (planted / "fake" / "refs").mkdir()
    (planted / ".git").write_text("")
    (planted / "\x01").mkdir()
    (planted / "\x01" / "commondir").write_text(f"{planted / 'fake'}\n")
    # The same file beside a rejected `.git` folder, where the marker itself is the relative path.
    (plain_repo / "head" / "\x01").mkdir()
    (plain_repo / "head" / "\x01" / "commondir").write_text(f"{planted / 'fake'}\n")
    for name in (*parts, "dangling", "missing", *files, "planted", *extra):
        out = _run_skill_path_filter(plain_repo / name, (outside, inside), prelude, shell=shell)
        assert out == ["0", ""], name


@pytest.mark.skipif(os.name == "nt", reason="links are POSIX-only here")
@needs_symlinks
@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_accepts_every_head_form_git_accepts(
    plain_repo, tmp_path, shell, prelude
):
    """A `.git` folder whose `HEAD` git's `validate_headref` accepts is the checkout: its own
    entries are dropped and the rest are kept, rather than the fail-closed empty PATH."""
    outside = tmp_path / "outside"
    outside.mkdir()
    heads = {
        "symbolic": "ref: refs/heads/main\n",
        "symbolic-tab-no-lf": "ref:\trefs/heads/main",
        "symbolic-no-space": "ref:refs/heads/main\n",
        "sha1": "a" * 40 + "\n",
        "sha256-upper": "A" * 64 + "\n",
        "reftable": "ref: refs/heads/.invalid\n",
        # Only the first 255 characters are read, as git reads them (round 4).
        "big": "ref: refs/heads/main\n" + "x" * 20000,
    }
    for name, text in {**heads, "link": None}.items():
        checkout = tmp_path / name
        for part in (".git/objects", ".git/refs", "bin"):
            (checkout / part).mkdir(parents=True)
        head = checkout / ".git" / "HEAD"
        head.symlink_to("refs/heads/main") if text is None else head.write_text(text)
        out = _run_skill_path_filter(checkout, (outside, checkout / "bin"), prelude, shell=shell)
        assert out == ["1", str(outside)], name


@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_drops_a_registered_worktree_whose_git_file_is_gone(
    plain_repo, tmp_path, shell, prelude
):
    """A linked worktree outside the checkout is inside through the common git directory's
    `worktrees/*/gitdir` record, absolute or relative, even with its own `.git` gone (PR #943
    round 3, D); with no linked worktree, the empty `worktrees/` glob is no error in either
    shell."""
    outside = tmp_path / "outside"
    outside.mkdir()
    solo = tmp_path / "solo"
    solo.mkdir()
    _git(solo, "init", "-q")
    kept = _bash_path(outside)  # Git Bash prints `/c/...`, not `C:\...`
    assert _run_skill_path_filter(solo, (outside,), prelude, shell=shell) == ["0", kept]
    # git records `C:/...` on Windows; the filter converts it with Git Bash's /usr/bin/cygpath
    # before comparing it with `/c/...` (PR #943 round 8, N; issue #945). A drive-letter record
    # whose worktree folder exists without its `.git` keeps no entry there (round 9, M1).
    absolute = tmp_path / "wt-absolute"
    _git(plain_repo, "worktree", "add", "-q", str(absolute))
    (absolute / ".git").unlink()
    relative = tmp_path / "wt-relative"
    record = plain_repo / ".git" / "worktrees" / "relative"
    record.mkdir()
    # git writes a record with `/`, Windows included.
    (record / "gitdir").write_text(
        os.path.relpath(relative / ".git", record).replace(os.sep, "/") + "\n"
    )
    for folder in (absolute / "bin", relative / "bin"):
        folder.mkdir(parents=True)
    entries = (outside, absolute / "bin", relative / "bin")
    out = _run_skill_path_filter(plain_repo, entries, prelude, shell=shell)
    # The records as git and this test wrote them, shown if the filter does not match them.
    records = {
        p.parent.name: p.read_bytes() for p in (plain_repo / ".git" / "worktrees").glob("*/gitdir")
    }
    if os.name == "nt":
        # git's absolute `C:/` record names a worktree folder that exists without its `.git`, so
        # it keeps no entry (round 9). Round 11: an xtrace showed the drive-letter pattern never
        # matched, because `-c` turned the filter's `[/\\]` into `[/\]` (issue #945).
        assert out == ["1", ""], records
        return
    assert out == ["1", kept], records


@pytest.mark.parametrize(
    "record_text",
    [
        pytest.param("{tmp}/odd\r/.git\n", id="control-character"),
        pytest.param("", id="empty"),
        pytest.param("\n", id="line-feed-only"),
        pytest.param("{tmp}/wt" + "/" * 9000 + "/.git\n", id="over-limit"),
        pytest.param(" \t\r\n", id="white-space-only"),
        pytest.param("\0{tmp}/wt/.git\n", id="nul-first"),
        # Round 5 (H): git takes the worktree as the record minus `/.git`; anything else
        # cannot be compared.
        pytest.param("garbage\n", id="not-a-git"),
        pytest.param("{tmp}/wt\n", id="no-git-suffix"),
        # Round 5 edge spellings (m6): exactly `.git`; `\v` is not git white space; a
        # drive-relative record is refused; `/.git` names `/`, so every entry is inside.
        pytest.param("{tmp}/wt/.GIT\n", id="upper-case"),
        pytest.param("{tmp}/wt/.git/..\n", id="dot-dot"),
        pytest.param("{tmp}/wt/.git\v\n", id="vertical-tab"),
        pytest.param("D:wt\\.git\n", id="drive-relative"),
        # Issue #955 step 7: on the checkout's own drive too, not only on another one.
        pytest.param("{drive}:wt\\.git\n", id="drive-relative-same-drive"),
        # On Git Bash a forward-slash one too (security review m1); elsewhere `C:wt/.git` is a
        # relative record naming a real `.git`, joined as git joins it.
        pytest.param(
            "{drive}:wt/.git\n",
            id="drive-relative-forward-slash",
            marks=pytest.mark.skipif(os.name != "nt", reason="a drive letter is Git Bash only"),
        ),
        # Second security review M1: a root without a drive, as Python refuses it on Windows;
        # git for Windows writes a drive path or a relative one. Absolute on POSIX.
        pytest.param(
            "/x/wt/.git\n",
            id="rooted-without-drive",
            marks=pytest.mark.skipif(os.name != "nt", reason="an absolute record on POSIX"),
        ),
        pytest.param("\\x\\wt\\.git\n", id="rooted-without-drive-backslash"),
        # Third security review m5: a device path is not exempt like `//server/share`.
        pytest.param(
            "//?/{drive}:/x/wt/.git\n",
            id="device-path",
            marks=pytest.mark.skipif(os.name != "nt", reason="an absolute record on POSIX"),
        ),
        pytest.param("/.git\n", id="root"),
    ],
)
@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_keeps_nothing_when_a_worktree_record_cannot_be_compared(
    plain_repo, tmp_path, record_text, shell, prelude
):
    """A recorded worktree the filter cannot compare fails closed, like a checkout or git
    directory path holding a control character, or an empty `.git` (round 4: empty and over
    8192 characters too)."""
    outside = tmp_path / "outside"
    outside.mkdir()
    record = plain_repo / ".git" / "worktrees" / "odd"
    record.mkdir(parents=True)
    drive = tmp_path.drive[:1] or "C"
    (record / "gitdir").write_text(
        record_text.replace("{tmp}", str(tmp_path)).replace("{drive}", drive)
    )
    out = _run_skill_path_filter(plain_repo, (outside,), prelude, shell=shell)
    assert out == ["1", ""]


@pytest.mark.skipif(
    os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permissions and a non-root user"
)
@pytest.mark.parametrize("blocked", ["entry", "worktrees"])
@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_keeps_nothing_when_a_worktree_record_cannot_be_inspected(
    plain_repo, tmp_path, blocked, shell, prelude
):
    """Round 6 (K): a record that may be valid for git run as another user, but that this filter
    cannot inspect (its entry folder cannot be searched, or `worktrees/` cannot be read), fails
    closed instead of being skipped."""
    outside = tmp_path / "outside"
    outside.mkdir()
    worktrees = plain_repo / ".git" / "worktrees"
    (worktrees / "hidden").mkdir(parents=True)
    (worktrees / "hidden" / "gitdir").write_text(f"{tmp_path}/hidden-wt/.git\n")
    folder = worktrees / "hidden" if blocked == "entry" else worktrees
    folder.chmod(0o600 if blocked == "entry" else 0o300)
    try:
        out = _run_skill_path_filter(plain_repo, (outside,), prelude, shell=shell)
    finally:
        folder.chmod(0o700)
    assert out == ["1", ""]


@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_keeps_nothing_when_worktrees_lists_nothing(
    plain_repo, tmp_path, shell, prelude
):
    """Round 6 security M1: git removes an empty `worktrees/` when it prunes, so one that lists
    nothing is abnormal (or unlistable where permission bits are not real) and fails closed."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (plain_repo / ".git" / "worktrees").mkdir()
    assert _run_skill_path_filter(plain_repo, (outside,), prelude, shell=shell) == ["1", ""]


def test_rv_wt_lifts_and_restores_a_callers_globignore(tmp_path):
    """Round 6 (m4): a GLOBIGNORE from the caller would hide entries from the glob; `_rv_wt`
    unsets it for its loop and restores it after."""
    own, folder = tmp_path / "common", tmp_path / "wt"
    folder.mkdir()
    _record(own, "w", f"{folder}/.git\n")
    definitions = _skill_path_filter().splitlines()[0]
    chain = (
        f"{_HELPER_STRICTNESS}GLOBIGNORE='*'\n{definitions}\n"
        f"OWN={shlex.quote(str(own))}; W={shlex.quote(str(folder))}; IN=; _rv_wt\n"
        'printf "%s|%s" "${IN:-0}" "${GLOBIGNORE-unset}"\n'
    )
    ran = subprocess.run([BASH, "-c", chain], cwd=tmp_path, capture_output=True, text=True)
    assert ran.returncode == 0, ran.stderr
    assert ran.stdout == "1|*"


@pytest.mark.skipif(os.name == "nt", reason="links are POSIX-only here")
@needs_symlinks
@pytest.mark.parametrize(
    "target", ["gitdir", "nowhere", "folder"], ids=["loop", "dangling", "folder"]
)
@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_keeps_nothing_when_a_record_link_is_not_a_regular_file(
    plain_repo, tmp_path, target, shell, prelude
):
    """Round 7 (L): a record that is a link to nothing, a loop or a folder fails closed, unlike
    a missing record or a plain folder, which git skips."""
    outside = tmp_path / "outside"
    outside.mkdir()
    entry = plain_repo / ".git" / "worktrees" / "linked"
    entry.mkdir(parents=True)
    if target == "folder":
        (entry / "folder").mkdir()
    (entry / "gitdir").symlink_to(target)
    assert _run_skill_path_filter(plain_repo, (outside,), prelude, shell=shell) == ["1", ""]


@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_skips_a_record_that_is_not_a_regular_file(
    plain_repo, tmp_path, shell, prelude
):
    """A `gitdir` that is a folder, or a `worktrees/` entry that is a file, is skipped, as git
    skips it, so the other entries are kept."""
    outside = tmp_path / "outside"
    outside.mkdir()
    worktrees = plain_repo / ".git" / "worktrees"
    (worktrees / "folder" / "gitdir").mkdir(parents=True)
    (worktrees / "stray-file").write_text("x")
    out = _run_skill_path_filter(plain_repo, (outside,), prelude, shell=shell)
    assert out == ["0", _bash_path(outside)]


def _run_rv_wt(shell: str, cwd: Path, own: Path, walked: Path, prelude: str = "") -> str:
    """Define the skill's filter functions (its first line holds only definitions), then run
    `_rv_wt` for one walked folder; print IN, then the glob options as they are afterwards."""
    definitions = _skill_path_filter().splitlines()[0]
    probe = 'printf "%s|%s" "${IN:-0}" "$-"'
    if "zsh" not in Path(shell).name:
        probe += '; for O in nullglob failglob; do shopt -q "$O" && printf "|%s" "$O"; done; true'
    chain = (
        f"{prelude}{definitions}\nOWN={shlex.quote(str(own))}; W={shlex.quote(str(walked))}; "
        f"IN=; _rv_wt\n{probe}\n"
    )
    ran = subprocess.run(
        [shell, "-c", chain, "bash", "diff"], cwd=cwd, capture_output=True, text=True, timeout=30
    )
    assert ran.returncode == 0, ran.stderr
    return ran.stdout


def _record(own: Path, name: str, text: str) -> None:
    (own / "worktrees" / name).mkdir(parents=True)
    (own / "worktrees" / name / "gitdir").write_text(text)


@pytest.mark.skipif(os.name == "nt", reason="file names with a backslash or colon are POSIX-only")
@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_rv_wt_reads_every_record_spelling(tmp_path, shell, prelude):
    """PR #943 round 3 minors: a dot-prefixed worktree id (m1) and a trailing `/` or `/.` (m2).
    Round 11 (X): without /usr/bin/cygpath (POSIX) a drive-letter-looking record is relative to
    its record folder, as git and Python read it; a backslash one then names no `.git` and fails
    closed for any folder."""
    own = tmp_path / "common"
    cases = {
        ".dotted": (tmp_path / "dot-wt", f"{tmp_path}/dot-wt/.git\n"),
        "slash": (tmp_path / "slash-wt", f"{tmp_path}/slash-wt/.git/\n"),
        "dot": (tmp_path / "dot2-wt", f"{tmp_path}/dot2-wt/.git/.\n"),
        # Round 5: trailing white space, a CR included, is trimmed as git's strbuf_rtrim does.
        "crlf": (tmp_path / "crlf-wt", f"{tmp_path}/crlf-wt/.git \r\n"),
    }
    for name, (folder, text) in cases.items():
        folder.mkdir(parents=True)
        _record(own, name, text)
    for name, (folder, _text) in cases.items():
        assert _run_rv_wt(shell, tmp_path, own, folder, prelude).startswith("1|"), name
    assert _run_rv_wt(shell, tmp_path, own, tmp_path, prelude).startswith("0|")
    for name, text in {"back": "C:\\x\\wt\\.git\n", "back-trailing": "C:\\y\\wt\\.git\\\n"}.items():
        own_drive = tmp_path / f"common-{name}"
        _record(own_drive, name, text)
        assert _run_rv_wt(shell, tmp_path, own_drive, tmp_path, prelude).startswith("1|"), name
    own_forward = tmp_path / "common-forward"
    _record(own_forward, "forward", "C:/z/wt/.git\n")
    joined = own_forward / "worktrees" / "forward" / "C:" / "z" / "wt"
    joined.mkdir(parents=True)
    assert _run_rv_wt(shell, tmp_path, own_forward, joined, prelude).startswith("1|")
    assert _run_rv_wt(shell, tmp_path, own_forward, tmp_path, prelude).startswith("0|")


@pytest.mark.parametrize(
    ("prelude", "flag", "options"),
    [
        ("set -f\n", "f", ""),
        ("shopt -s failglob\n", "", "|failglob"),
        ("shopt -s nullglob\n", "", "|nullglob"),
        ("set -f; shopt -s failglob\n", "f", "|failglob"),
        ("", "", ""),
    ],
)
def test_rv_wt_finds_a_record_and_restores_the_glob_options_in_bash(
    tmp_path, prelude, flag, options
):
    """m4: `set -f` or failglob would make the glob find nothing or fail; `_rv_wt` lifts them for
    its own loop and restores them, and never leaves nullglob on."""
    own, folder = tmp_path / "common", tmp_path / "wt"
    folder.mkdir()
    _record(own, "w", f"{folder}/.git\n")
    out = _run_rv_wt(BASH, tmp_path, own, folder, _HELPER_STRICTNESS + prelude)
    found, shell_flags, *rest = out.split("|")
    assert found == "1"
    assert (flag in shell_flags) if flag else "f" not in shell_flags
    assert "".join(f"|{o}" for o in rest) == options


@pytest.mark.skipif(not shutil.which("zsh"), reason="zsh is not installed")
def test_rv_wt_finds_a_record_under_zsh_noglob(tmp_path):
    """m4 in zsh: `glob` and `nullglob` are set function-locally."""
    own, folder = tmp_path / "common", tmp_path / "wt"
    folder.mkdir()
    _record(own, "w", f"{folder}/.git\n")
    out = _run_rv_wt(shutil.which("zsh") or "zsh", tmp_path, own, folder, "setopt noglob\n")
    assert out.startswith("1|")


@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_rv_wt_reads_the_records_once_and_compares_each_folder(tmp_path, shell, prelude):
    """Issue #965: the records are read once per common git directory, then every later call
    only compares its folder; a record that keeps no entry still does so on every call."""
    own, first, second, other = (tmp_path / n for n in ("common", "wt1", "wt2", "other"))
    for folder in (first, second, other):
        folder.mkdir()
    _record(own, "a", f"{first.as_posix()}/.git\n")
    _record(own, "b", f"{second.as_posix()}/.git\n")
    definitions = _skill_path_filter().splitlines()[0]
    probe = "".join(
        f'W={shlex.quote(str(w))}; IN=; _rv_wt; printf "%s" "${{IN:-0}}"\n'
        for w in (first, second, other, first)
    )
    chain = f"{prelude}{definitions}\nOWN={shlex.quote(str(own))}\n{probe}"

    def run() -> str:
        ran = subprocess.run(
            [shell, "-c", chain, "bash", "diff"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert ran.returncode == 0, ran.stderr
        return ran.stdout

    if os.name == "nt":
        # A `C:/` record whose folder has no `.git` keeps no entry on Git Bash (PR #943).
        assert run() == "1111"
    else:
        assert run() == "1101"
    _record(own, "empty", "")  # an empty record keeps no entry, whatever the folder
    assert run() == "1111"


@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_repeats_its_decision_for_a_repeated_entry(
    plain_repo, tmp_path, shell, prelude
):
    """Issue #965: a repeated entry is decided once; a kept one stays in PATH every time it is
    listed, and a dropped one is dropped every time."""
    outside, in_repo = tmp_path / "outside", plain_repo / "bin"
    for folder in (outside, in_repo):
        folder.mkdir()
    out = _run_skill_path_filter(
        plain_repo, (outside, in_repo, outside, in_repo), prelude, shell=shell
    )
    assert out == ["1", f"{_bash_path(outside)}:{_bash_path(outside)}"]


@pytest.mark.skipif(os.name == "nt", reason="links and a '*' file name are POSIX-only here")
@needs_symlinks
@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_never_reuses_a_decision_for_a_glob_spelled_entry(
    plain_repo, tmp_path, shell, prelude
):
    """Issue #965 (parity review): a remembered decision is found by exact text. An entry spelled
    `<tmp>/[o]` or `<tmp>/*` would match the kept `<tmp>/o` as a pattern; both lead into the
    checkout, so they must be decided on their own and dropped."""
    outside = tmp_path / "o"
    outside.mkdir()
    bracket, star = tmp_path / "[o]", tmp_path / "*"
    for link in (bracket, star):
        link.symlink_to(plain_repo, target_is_directory=True)
    out = _run_skill_path_filter(plain_repo, (outside, bracket, star), prelude, shell=shell)
    assert out == ["1", str(outside)]


@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_reads_the_records_again_on_each_run(
    plain_repo, tmp_path, shell, prelude
):
    """Issue #965: the records are read once per run, not once per shell, so a record added
    between two runs in the same shell is seen by the second."""
    folder = tmp_path / "later-wt"
    folder.mkdir()
    record = plain_repo / ".git" / "worktrees" / "later"
    record.mkdir(parents=True)  # without `gitdir` it is skipped, as git skips it
    path = _bash_path(folder)
    run = f"PATH={shlex.quote(path)}\n{_skill_path_filter()}\n"
    run += 'printf "%s|%s;" "${PATH_FILTERED:-0}" "$PATH"\n'
    # echo and the redirection are built-ins, so they still work once PATH is narrowed
    target = shlex.quote(folder.as_posix() + "/.git")
    add = f"echo {target} > {shlex.quote(_bash_path(record / 'gitdir'))}\n"
    # From a file: Git Bash's command-line parsing rewrote this chain when passed with `-c`.
    chain = tmp_path / "chain.sh"
    chain.write_text(f"{prelude}{run}{add}{run}", encoding="utf-8", newline="\n")
    ran = subprocess.run(
        [shell, _bash_path(chain)],
        cwd=plain_repo,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert ran.returncode == 0, ran.stderr
    assert ran.stdout == f"0|{path};1|;"


@pytest.mark.skipif(os.name == "nt", reason="links are POSIX-only here")
@needs_symlinks
def test_the_skill_path_filter_bounds_a_program_link_chain(plain_repo, tmp_path):
    """A program link is followed for at most 32 links; a longer chain drops its folder.

    32 is macOS's own limit and below Linux's 40, so the bound can fire where `[ -e ]` still
    resolves the chain.
    """
    target = Path(os.path.realpath("/usr/bin/true"))
    for links, expected in ((32, "kept"), (33, "dropped")):
        folder, chain = tmp_path / f"bin{links}", tmp_path / f"chain{links}"
        for path in (folder, chain):
            path.mkdir()
        # `git` -> l1 -> ... -> l(links-1) -> the real program: `links` links in all.
        (chain / f"l{links - 1}").symlink_to(target)
        for i in range(links - 2, 0, -1):
            (chain / f"l{i}").symlink_to(chain / f"l{i + 1}")
        (folder / "git").symlink_to(chain / "l1")
        if not os.path.exists(folder / "git"):
            # The system itself resolves fewer links (macOS stops at 32): `[ -e ]` fails, the
            # walk is skipped and the folder is kept, as nothing could run that link either
            # (not so on Git Bash, which the test below covers).
            expected = "kept"
        out = _run_skill_path_filter(plain_repo, (folder,))
        assert out == (["0", str(folder)] if expected == "kept" else ["1", ""]), links


@pytest.mark.skipif(os.name != "nt", reason="Cygwin's link limit is Git Bash only")
@needs_symlinks
def test_the_skill_path_filter_follows_a_program_link_chain_cygwin_cannot_resolve(
    plain_repo, tmp_path
):
    """Issue #945: Cygwin stops after 10 links, so `[ -e ]` fails on a longer chain, yet Windows
    follows up to 63 and runs the program at its end. A chain of 12 links into the checkout drops
    its folder, and one of 12 links to a program outside keeps it."""
    inside_program = plain_repo / "bin" / "git.exe"
    outside_program = tmp_path / "real" / "git.exe"
    for program in (inside_program, outside_program):
        program.parent.mkdir()
        program.write_bytes(b"")
    for name, target, expected in (
        ("into", inside_program, ["1", ""]),
        ("outside", outside_program, None),
    ):
        folder, chain = tmp_path / f"bin-{name}", tmp_path / f"chain-{name}"
        for path in (folder, chain):
            path.mkdir()
        (chain / "l11").symlink_to(target)
        for i in range(10, 0, -1):
            (chain / f"l{i}").symlink_to(chain / f"l{i + 1}")
        (folder / "git.exe").symlink_to(chain / "l1")
        out = _run_skill_path_filter(plain_repo, (folder,))
        assert out == (expected or ["0", _bash_path(folder)]), name

    # Security review m6: the cases `[ -e ]` used to skip are walked now. A loop and a chain of 33
    # links outside drop their folder (the 32-link bound); a dangling link outside keeps it, as
    # nothing could run it.
    loop, long, dangling = tmp_path / "bin-loop", tmp_path / "bin-long", tmp_path / "bin-dangling"
    for folder in (loop, long, dangling):
        folder.mkdir()
    (loop / "a").symlink_to(loop / "git.exe")
    (loop / "git.exe").symlink_to(loop / "a")
    chain = tmp_path / "chain-long"
    chain.mkdir()
    (chain / "l32").symlink_to(outside_program)
    for i in range(31, 0, -1):
        (chain / f"l{i}").symlink_to(chain / f"l{i + 1}")
    (long / "git.exe").symlink_to(chain / "l1")
    (dangling / "git.exe").symlink_to(tmp_path / "real" / "missing.exe")
    assert _run_skill_path_filter(plain_repo, (loop,), timeout=120) == ["1", ""]
    assert _run_skill_path_filter(plain_repo, (long,), timeout=120) == ["1", ""]
    assert _run_skill_path_filter(plain_repo, (dangling,)) == ["0", _bash_path(dangling)]


@pytest.mark.skipif(os.name != "nt", reason="Windows resolves `..` in a link target by its text")
@needs_symlinks
def test_the_skill_path_filter_drops_a_program_link_whose_dot_dot_windows_reads_by_text(
    plain_repo, tmp_path
):
    """Security review m3 (#945): Windows reads `sub\\..\\x` as `x`, while Cygwin's `cd -P` goes
    through the folder link `sub` first, so the two can name different programs. The target
    reaches the checkout by its text and an outside copy physically: the folder is dropped."""
    (plain_repo / "bin").mkdir()
    (plain_repo / "bin" / "git.exe").write_bytes(b"")
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / "s").mkdir(parents=True)
    (elsewhere / "x").mkdir()
    (elsewhere / "x" / "git.exe").write_bytes(b"")
    folder = tmp_path / "p"
    folder.mkdir()
    (folder / "sub").symlink_to(elsewhere / "s", target_is_directory=True)
    (folder / "x").symlink_to(plain_repo / "bin", target_is_directory=True)
    os.symlink("sub\\..\\x\\git.exe", folder / "git.exe")
    assert _run_skill_path_filter(plain_repo, (folder,)) == ["1", ""]


@pytest.mark.skipif(os.name != "nt", reason="Windows resolves `..` in a link target by its text")
@needs_symlinks
def test_the_skill_path_filter_resolves_dot_dot_in_folder_links_as_windows_does(
    plain_repo, tmp_path
):
    """Second security review M2 (#945): the `..` split also happens in folder links, both in
    the PATH entry itself and in a program link's folder. Windows reaches the checkout's own
    `git.exe` by the text of `sub\\..\\x`, Cygwin an outside copy: both folders are dropped,
    while a folder link without `..` that stays outside is kept."""
    (plain_repo / "bin").mkdir()
    (plain_repo / "bin" / "git.exe").write_bytes(b"")
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / "s").mkdir(parents=True)
    (elsewhere / "x").mkdir()
    (elsewhere / "x" / "git.exe").write_bytes(b"")
    base = tmp_path / "base"
    base.mkdir()
    (base / "sub").symlink_to(elsewhere / "s", target_is_directory=True)
    (base / "x").symlink_to(plain_repo / "bin", target_is_directory=True)
    # 1. The PATH entry is a folder link whose target holds `..`.
    os.symlink("sub\\..\\x", base / "entry", target_is_directory=True)
    assert _run_skill_path_filter(plain_repo, (base / "entry",)) == ["1", ""]
    # 2. A program link through a folder link whose target holds `..`.
    os.symlink("sub\\..\\x", base / "d", target_is_directory=True)
    folder = tmp_path / "p"
    folder.mkdir()
    os.symlink(str(base / "d" / "git.exe"), folder / "git.exe")
    assert _run_skill_path_filter(plain_repo, (folder,)) == ["1", ""]
    # A plain folder link outside, without `..`, is kept.
    (tmp_path / "plain").symlink_to(elsewhere / "x", target_is_directory=True)
    plain = tmp_path / "plain"
    assert _run_skill_path_filter(plain_repo, (plain,)) == ["0", _bash_path(plain)]


@needs_symlinks
def test_the_skill_path_filter_checks_cmd_com_and_bat_program_links(plain_repo, tmp_path):
    """Security review m5: Windows runs `git.cmd`, `git.com` or `git.bat` for `git` too (npm
    installs Codex as `codex.cmd`), as Python's `safe_path` already checks; each is followed."""
    (plain_repo / "bin").mkdir()
    for ext in ("cmd", "com", "bat"):
        (plain_repo / "bin" / f"codex.{ext}").write_bytes(b"")
        folder = tmp_path / f"bin-{ext}"
        folder.mkdir()
        (folder / f"codex.{ext}").symlink_to(plain_repo / "bin" / f"codex.{ext}")
        assert _run_skill_path_filter(plain_repo, (folder,)) == ["1", ""], ext


@pytest.mark.skipif(os.name == "nt", reason="Windows does not allow a colon in a file name")
def test_the_skill_path_filter_joins_a_relative_gitdir_that_looks_like_a_drive(
    plain_repo, tmp_path
):
    """`x:1/...` is a relative gitdir on POSIX; read as a drive path it named another folder."""
    other, outside = tmp_path / "a", tmp_path / "outside"
    for folder in (other / "bin", other / "x:1", outside, plain_repo / "sub" / "x:1"):
        folder.mkdir(parents=True)
    (other / ".git").write_text(f"gitdir: x:1/../../{plain_repo.name}/.git\n")
    (plain_repo / plain_repo.name / ".git").mkdir(parents=True)  # where the old reading landed
    out = _run_skill_path_filter(plain_repo / "sub", (outside, other / "bin"))
    assert out == ["1", str(outside)]


def test_the_skill_path_filter_holds_no_double_backslash():
    """Round 11: passed to Git Bash through `-c`, `\\\\` arrives as one backslash, so a bracket
    such as `[/\\\\]` became `[/\\]`, never closed, and `C:/...` never matched as a drive path.
    Spell a backslash as a quoted single one (`'\\'`) instead."""
    assert "\\\\" not in _skill_path_filter()


@pytest.mark.skipif(os.name == "nt", reason="a ':' file name is POSIX-only")
@pytest.mark.parametrize(("shell", "prelude"), _SHELLS)
def test_the_skill_path_filter_joins_a_drive_letter_gitdir_on_posix(
    plain_repo, tmp_path, shell, prelude
):
    """Round 11 (X): without /usr/bin/cygpath, `C:/...` in a `.git` file is relative to that
    file's folder, as git reads it. Taken as absolute it was looked up from the working
    directory, so from a folder below that checkout its git directory was not found and the
    chain kept no entry at all."""
    other, outside = tmp_path / "a", tmp_path / "outside"
    for folder in (other / "bin", other / "C:", other / "sub", outside):
        folder.mkdir(parents=True)
    (other / ".git").write_text(f"gitdir: C:/../../{plain_repo.name}/.git\n")
    out = _run_skill_path_filter(other / "sub", (outside, other / "bin"), prelude, shell=shell)
    assert out == ["1", str(outside)]


def _bwrap_checkout_at_root(gitdir: Path) -> list[str]:
    """A bwrap command whose `/` is a fresh tmpfs holding the host's top-level folders and
    `gitdir` as `/.git`, or [] when bwrap cannot make one here."""
    if os.name == "nt" or not shutil.which("bwrap"):
        return []
    args = ["bwrap", "--unshare-user", "--die-with-parent", "--tmpfs", "/"]
    for name in sorted(os.listdir("/")):
        host = "/" + name
        if name in ("proc", "dev", "tmp", ".git"):
            continue
        if os.path.islink(host):
            args += ["--symlink", os.readlink(host), host]
        elif os.path.isdir(host):
            args += ["--ro-bind", host, host]
    args += ["--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--bind", str(gitdir), "/.git"]
    probe = subprocess.run([*args, "true"], capture_output=True, timeout=30, check=False)
    return args if probe.returncode == 0 else []


def test_the_skill_path_filter_keeps_nothing_in_a_real_checkout_at_the_root(plain_repo):
    """A checkout at `/` holds every entry, so none is kept, from `/` or a folder below it."""
    sandbox = _bwrap_checkout_at_root(plain_repo / ".git")
    if not sandbox:
        pytest.skip("needs bwrap with user namespaces")
    for cwd in ("/", "/tmp", "/usr"):
        wrap = (*sandbox, "--chdir", cwd)
        assert _run_skill_path_filter(Path("/"), (Path("/usr/bin"), Path("/tmp")), wrap=wrap) == [
            "0",
            "",
        ], cwd


@pytest.mark.skipif(os.name == "nt", reason="Windows cannot remove the current directory")
def test_the_skill_path_filter_keeps_nothing_when_the_checkout_path_cannot_be_read(tmp_path):
    """With no checkout path there is no checkout check, so an entry inside it would be kept."""
    gone, outside = tmp_path / "gone", tmp_path / "outside"
    for folder in (gone, outside):
        folder.mkdir()
    prelude = f"cd {shlex.quote(str(gone))} && rmdir {shlex.quote(str(gone))}\n"
    assert _run_skill_path_filter(tmp_path, (outside,), prelude) == ["0", ""]


@pytest.mark.skipif(
    os.name == "nt" or os.geteuid() == 0, reason="needs POSIX mode bits that root does not obey"
)
def test_the_skill_path_filter_drops_a_worktree_whose_git_file_cannot_be_read(plain_repo, tmp_path):
    """An unreadable `.git` used to give no git directory, so the other worktree was not found."""
    worktree = tmp_path / "wt"
    _git(plain_repo, "worktree", "add", "-q", str(worktree))
    inside, outside = worktree / "bin", tmp_path / "outside"
    for folder in (inside, outside):
        folder.mkdir()
    (worktree / ".git").chmod(0)
    try:
        out = _run_skill_path_filter(plain_repo, (outside, inside))
    finally:
        (worktree / ".git").chmod(0o644)
    assert out == ["1", str(outside)]


@pytest.mark.skipif(os.name == "nt", reason="Windows does not allow a newline in a file name")
def test_the_skill_path_filter_keeps_nothing_when_the_checkout_path_ends_in_a_newline(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    checkout = tmp_path / "repo\n"
    _git(tmp_path, "init", "-q", str(checkout))
    outside = tmp_path / "outside"
    outside.mkdir()
    assert _run_skill_path_filter(checkout, (outside,)) == ["0", ""]


# --- diff-only mode for review-dispatch-critical changes (issue #843) -----------------------------

_DIFF_ONLY_SETTINGS = json.dumps(
    {
        "cross_model_review_diff_only_files": ["scripts/gate.py"],
        "cross_model_review_diff_only_patterns": [r"^[^/]+\.py$"],
    }
)


def test_diff_only_matches_listed_files_and_patterns_only():
    matches, notes = M.diff_only_matches(
        _DIFF_ONLY_SETTINGS, ["scripts/gate.py", "top.py", "docs/x.md", "scripts/other.py"]
    )
    assert matches == ["scripts/gate.py", "top.py"]
    assert notes == []


@pytest.mark.parametrize(
    "text", [None, "{}", "not json", '{"cross_model_review_diff_only_files": 1}']
)
def test_diff_only_never_triggers_without_valid_tracked_keys(text):
    assert M.diff_only_matches(text, ["scripts/gate.py", "top.py"])[0] == []


def test_diff_only_drops_an_invalid_pattern_with_a_note():
    text = json.dumps({"cross_model_review_diff_only_patterns": ["(", 3, r"\.sh$"]})
    matches, notes = M.diff_only_matches(text, ["a.sh", "b.py"])
    assert matches == ["a.sh"]
    assert len(notes) == 2 and all("invalid entry ignored" in n for n in notes)


def _commit_settings(repo, settings):
    (repo / SETTINGS_REL).write_text(settings)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "settings")


def test_end_to_end_diff_only_comes_from_base_and_ignores_scope(repo, tmp_path):
    _commit_settings(repo, _DIFF_ONLY_SETTINGS)
    (repo / "scripts").mkdir()
    (repo / "scripts/gate.py").write_text("x\n")
    (repo / "other.md").write_text("y\n")
    # The diff under review empties the keys in the working tree: inert, the base still counts.
    (repo / SETTINGS_REL).write_text("{}")
    _git(repo, "add", "-N", "-A")
    out = tmp_path / "m.json"
    result = _run(repo, out, "--scope", "other.md")
    assert result.returncode == 0, result.stderr
    manifest = json.loads(out.read_text())
    assert manifest["diff_only"] is True
    assert manifest["diff_only_matches"] == ["scripts/gate.py"]
    assert any(s.startswith("diff-only mode:") for s in manifest["inspection_limits"])


@pytest.mark.parametrize(
    "settings",
    [
        "not json",
        "[]",
        json.dumps({"cross_model_review_diff_only_files": 1}),
        json.dumps({"cross_model_review_diff_only_patterns": ["("]}),
    ],
)
def test_end_to_end_unverifiable_settings_on_base_stop_the_planner(repo, tmp_path, settings):
    """Fail closed (PR #959 review): bad settings on the base never leave the mode silently off."""
    _commit_settings(repo, settings)
    (repo / "top.py").write_text("x\n")
    _git(repo, "add", "-N", "-A")
    out = tmp_path / "m.json"
    result = _run(repo, out)
    assert result.returncode == 2
    assert "diff-only mode" in result.stderr
    assert not out.exists()


def test_end_to_end_invalid_utf8_settings_on_base_stop_the_planner(repo, tmp_path):
    """A replacement character must not silently disable an entry (PR #959 review)."""
    (repo / SETTINGS_REL).write_bytes(b'{"cross_model_review_diff_only_files": ["top\xff.py"]}')
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "settings")
    (repo / "top.py").write_text("x\n")
    _git(repo, "add", "-N", "-A")
    out = tmp_path / "m.json"
    result = _run(repo, out)
    assert result.returncode == 2
    assert "not valid UTF-8" in result.stderr
    assert not out.exists()


def test_end_to_end_no_diff_only_keys_on_base_means_no_mode(repo, tmp_path):
    (repo / SETTINGS_REL).write_text(_DIFF_ONLY_SETTINGS)  # only in the working tree
    (repo / "top.py").write_text("x\n")
    _git(repo, "add", "-N", "-A")
    out = tmp_path / "m.json"
    assert _run(repo, out).returncode == 0
    manifest = json.loads(out.read_text())
    assert manifest["diff_only"] is False and manifest["diff_only_matches"] == []


def test_shipped_diff_only_settings_match_ci_tier1_gate():
    """git-kit's trigger lists stay in step with CI's Tier-1 refusals (issue #843)."""
    root = SCRIPT.parents[3]
    sys.path.insert(0, str(root))
    try:
        from scripts.marketplace_ci.trust_boundary import TIER1_FILES
    finally:
        sys.path.remove(str(root))
    settings = json.loads((root / SETTINGS_REL).read_text(encoding="utf-8"))
    assert set(settings["cross_model_review_diff_only_files"]) == set(TIER1_FILES)
    workflow = (root / ".github/workflows/marketplace-ci.yml").read_text(encoding="utf-8")
    ci_patterns = set(
        re.findall(r"grep -zqE '([^']+)' \"\$RUNNER_TEMP/(?:scripts|pr)-added-files\.z\"", workflow)
    )
    assert len(ci_patterns) == 2
    assert set(settings["cross_model_review_diff_only_patterns"]) == ci_patterns


@pytest.mark.parametrize(
    "path", ["scripts/marketplace_ci/review/__init__.py", "top.py", "scripts/x/__pycache__/a.pyc"]
)
def test_shipped_diff_only_settings_pass_validation_and_match(path):
    """Every shipped entry survives diff_only_matches' validation (PR #959 review)."""
    root = SCRIPT.parents[3]
    text = (root / SETTINGS_REL).read_text(encoding="utf-8")
    matches, notes = M.diff_only_matches(text, [path, "docs/x.md"])
    assert notes == []
    assert matches == [path]


BLIND_DIR = SCRIPT.with_name("git-review-blind-dir.sh")


def _blind_dir(repo, *args):
    return subprocess.run(
        [BASH, str(BLIND_DIR), *args], cwd=repo, capture_output=True, text=True, check=False
    )


@needs_mode_bits
def test_the_blind_dir_helper_makes_an_empty_git_repository_once(repo, mktemp_dirs):
    run_dir = mktemp_dirs()
    result = _blind_dir(repo, str(run_dir))
    assert result.returncode == 0, result.stderr
    blind = run_dir / "blind"
    assert Path(result.stdout.strip()).resolve() == blind.resolve()
    assert sorted(p.name for p in blind.iterdir()) == [".git"]
    assert not (blind / ".git" / "hooks").exists()  # no template copied in
    top = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"], cwd=blind, capture_output=True, text=True
    )
    assert Path(top.stdout.strip()).resolve() == blind.resolve()  # not the reviewed repository
    again = _blind_dir(repo, str(run_dir))
    assert again.returncode == 2 and "already exists" in again.stderr


def test_the_blind_dir_helper_refuses_a_directory_mktemp_did_not_make(repo, tmp_path):
    odd = tmp_path / "not-mktemp"
    odd.mkdir(mode=0o700)
    result = _blind_dir(repo, str(odd))
    assert result.returncode == 2 and result.stderr.startswith("git-review-blind-dir.sh:")
    assert not (odd / "blind").exists()


BRIDGE = SCRIPT.parents[2] / "codex-kit/skills/codex-review-bridge/scripts/bridge-invoke.mjs"


@needs_mode_bits
@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
def test_codex_dispatched_from_the_blind_dir_gets_no_repository_root(repo, mktemp_dirs, tmp_path):
    """The bridge accepts the blind directory as Codex's working root, never names the repository
    in the prompt, and still accepts a citation of a target path that only exists in the diff."""
    node = shutil.which("node")
    assert node is not None
    run_dir = mktemp_dirs()
    blind = Path(_blind_dir(repo, str(run_dir)).stdout.strip())
    instructions = run_dir / "review_for_codex.1.md"
    instructions.write_text("Mode: diff-only\n<diff>\n+x\n</diff>\n", encoding="utf-8")
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    (fake_bin / "codex").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (fake_bin / "codex").chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k != "CODEX_KIT_REVIEW_REPO_ROOT"}
    env["PATH"] = os.pathsep.join([str(fake_bin), os.environ["PATH"]])
    result = subprocess.run(
        [
            node,
            str(BRIDGE),
            "--reviewer-type",
            "fresh-eyes-reviewer",
            "--instruction-file",
            str(instructions),
            "--execution-profile",
            "read-only",
            "--target-paths",
            "scripts/gate.py",
            "--dispatch-id",
            "t-843",
            "--cwd",
            str(blind),
            "--dry-run",
            "true",
        ],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    would = json.loads(result.stdout)["wouldRun"]
    assert Path(would["cwd"]).resolve() == blind.resolve()
    assert str(repo) not in would["prompt"] and str(repo.resolve()) not in would["prompt"]
    check = (
        "const m = await import(process.argv[1]); const t = ['scripts/gate.py'];"
        "console.log(JSON.stringify(["
        "m.locateInSemanticScope(t, 'scripts/gate.py:3', process.argv[2]),"
        "m.locateInSemanticScope(t, 'scripts/other.py:3', process.argv[2])]));"
    )
    out = subprocess.run(
        [node, "--input-type=module", "-e", check, BRIDGE.as_uri(), str(blind)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(out.stdout) == [True, False]
