#!/usr/bin/env python3
"""Fixture-based regression test for wmgt_bridge_caller.py. Run:
    python scripts/wmgt_test_bridge_caller.py

Builds a temporary fake checkout (a .git marker, a copy of the script and its agents
under plugins/workmanagement-kit, optionally a stub bridge-invoke.mjs), runs the script
from it as a subprocess, and asserts on exit code + JSON output shape. The copy matters:
--repo-root never selects the bridge, only the script's own checkout or the registry
does. Every run replaces _home() with a test folder, so the real installed_plugins.json
is never read.

Scratch-file leak detection points the subprocess's own tempfile.mkdtemp()
at a per-case, test-controlled directory via the TMP/TEMP/TMPDIR environment
variables (Python's tempfile module reads these to pick its default temp
base) -- wmgt_bridge_caller.py's scratch directory otherwise lives in the real OS
temp location, which a test can't predict or glob safely.

Added per Devin's PR #278 round-2 review ("Bridge caller lacks regression
coverage") -- also regression-covers: a leaked instruction file when
bridge-invoke.mjs is missing (round 2, BUG_0002); the round-1 fix for
relative --target-paths resolving against the wrong cwd; and the full-review
fix moving the scratch instruction file outside the repository entirely
(round 2, full review -- a broad --target-paths value like the repo root
itself used to always contain the old in-repo scratch dir, rejecting every
such dispatch); and the round-2 CodeRabbit fix for an invalid --agent choice
or a missing required option bypassing the typed-failure contract entirely
via argparse's own direct sys.exit(2).
"""

import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "wmgt_bridge_caller.py"
AGENTS_DIR = SCRIPT.parent.parent / "agents"
REGISTRY_KEY = "codex-kit@andres-cc-marketplace"
BRIDGE = Path("skills/codex-review-bridge/scripts/bridge-invoke.mjs")

# Runs argv[1] as __main__ would, with the account's home replaced by argv[2].
DRIVER = """
import importlib.util, pathlib, sys
script, home = sys.argv[1], pathlib.Path(sys.argv[2])
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("caller", script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
module._home = lambda: home
sys.argv = [script, *sys.argv[3:]]
module.main()
"""

STUB_BRIDGE_SUCCESS = """#!/usr/bin/env node
console.log(JSON.stringify({
  contract_version: "1",
  dispatch: {id: "test", reviewer: "test", backend: "codex", target_paths: []},
  provenance: {
    provider: "test", model: "test", cli_version: "test", execution_profile: "read-only"
  },
  findings: [],
  verdict: "pass",
  inspection_limits: []
}));
"""

STUB_BRIDGE_STDERR_FAILURE = """#!/usr/bin/env node
console.error(JSON.stringify(
  {ok: false, category: "non_zero_exit", detail: "stub failure on stderr"}
));
process.exit(1);
"""


def run(args, cwd=None, tmp_env=None, script=None, home=None, extra_env=None):
    """tmp_env, if given, is a Path -- set as TMP/TEMP/TMPDIR so the
    subprocess's own tempfile.mkdtemp() calls land there instead of the
    real OS temp directory, so a test can glob for scratch-dir leaks."""
    # A host that sets this itself would hide a missing one in the child.
    unset = "NODEFAULTCURRENTDIRECTORYINEXEPATH"
    env = {k: v for k, v in os.environ.items() if k.upper() != unset}
    if tmp_env is not None:
        env["TMP"] = str(tmp_env)
        env["TEMP"] = str(tmp_env)
        env["TMPDIR"] = str(tmp_env)
    env.update(extra_env or {})
    if script is None and "--repo-root" in args:
        script = plugin_copy(Path(args[args.index("--repo-root") + 1]))
    script = script or SCRIPT
    home = home or Path(tempfile.gettempdir()) / "wmgt-test-no-such-home"
    result = subprocess.run(
        [sys.executable, "-c", DRIVER, str(script), str(home), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=cwd,
        env=env,
    )
    return result.returncode, result.stdout, result.stderr


# Where FOUNDATION_CONTRACTS.md writes evidence; the only place the caller accepts targets.
EVIDENCE = ".temp/workmanagement-kit-bridge/evidence.md"


def make_fake_repo(tmp_path, bridge_stub=None):
    """A minimal fake repo root: .git marker + a real target evidence file.
    bridge_stub, if given, is written as plugins/codex-kit/skills/
    codex-review-bridge/scripts/bridge-invoke.mjs (executable)."""
    root = tmp_path / "fake-repo"
    (root / ".git").mkdir(parents=True)
    copy_plugin(root / "plugins" / "workmanagement-kit")
    target = root / EVIDENCE
    target.parent.mkdir(parents=True)
    target.write_text("evidence content", encoding="utf-8")
    if bridge_stub is not None:
        write_bridge(root / "plugins" / "codex-kit", bridge_stub)
    return root


def write_bridge(kit, stub_text):
    (kit / BRIDGE).parent.mkdir(parents=True)
    (kit / BRIDGE).write_text(stub_text, encoding="utf-8")
    return kit


def restore_evidence(root):
    """(Re)write the evidence file under root, as a skill does before each dispatch."""
    target = Path(root) / EVIDENCE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("evidence content", encoding="utf-8")


def copy_plugin(dest):
    """This plugin's script and agents at dest; returns the script's path."""
    (dest / "scripts").mkdir(parents=True)
    (dest / "agents").mkdir()
    shutil.copy(SCRIPT, dest / "scripts")
    for name in ("work-transition-reviewer.md", "work-intake-classifier.md"):
        shutil.copy(AGENTS_DIR / name, dest / "agents")
    return dest / "scripts" / SCRIPT.name


def plugin_copy(root):
    return root / "plugins" / "workmanagement-kit" / "scripts" / SCRIPT.name


def make_home(base, *install_paths, raw=None):
    """A home whose installed_plugins.json registers codex-kit at install_paths."""
    folder = base / "home" / ".claude" / "plugins"
    folder.mkdir(parents=True)
    entries = [{"scope": "user", "installPath": str(p)} for p in install_paths]
    text = raw if raw is not None else json.dumps({"plugins": {REGISTRY_KEY: entries}})
    (folder / "installed_plugins.json").write_text(text, encoding="utf-8")
    return base / "home"


def stub(verdict):
    return STUB_BRIDGE_SUCCESS.replace('"pass"', json.dumps(verdict))


def locator_cases(base, failures):
    """Issue #279: where the bridge that gets executed may come from."""
    total = 0

    def check(
        name,
        script,
        cwd,
        verdict=None,
        detail="",
        extra=(),
        home=None,
        env=None,
        missing=False,
        agent="work-intake-classifier",
        target=EVIDENCE,
    ):
        nonlocal total
        total += 1
        if not missing:
            # A dispatch that reached the bridge deletes its evidence; write it fresh.
            restore_evidence(cwd)
        argv = ["--agent", agent, "--target-paths", target]
        argv += ["--dispatch-id", "loc", "--execution-profile", "read-only", *extra]
        code, out, err = run(argv, cwd=cwd, script=script, home=home, extra_env=env)
        payload = json.loads(out) if out.strip() else {}
        if verdict is not None:
            good = code == 0 and payload.get("verdict") == verdict
        else:
            good = code == 1 and payload.get("ok") is False
            good = good and detail in str(payload.get("detail"))
        if not good:
            failures.append(f"[{name}] unexpected result: code={code} out={out!r} err={err!r}")

    def checkout(name, bridge="sibling"):
        """(root, the script inside it)"""
        (base / name).mkdir()
        root = make_fake_repo(base / name, stub(bridge) if bridge else None)
        return root, plugin_copy(root)

    root, script = checkout("wins")
    home = make_home(base / "wins", write_bridge(base / "wins" / "kit", stub("installed")))
    check("registry wins over the sibling", script, root, verdict="installed", home=home)

    root, script = checkout("no-entry")
    home = make_home(base / "no-entry")
    check("no entry falls back to the sibling", script, root, verdict="sibling", home=home)

    root, _ = checkout("mirror")
    script = copy_plugin(root / ".claude")
    check("the .claude mirror uses the same sibling", script, root, verdict="sibling")

    # An installed plugin: the cache has no .git, the project is the working directory's
    # repository, and that project's own plugins/codex-kit must never be executed.
    def installed(name):
        project, _ = checkout(name)
        return project, copy_plugin(base / name / "cache" / "workmanagement-kit" / "1.0.0")

    project, script = installed("standalone")
    kit = write_bridge(base / "standalone" / "cache" / "codex-kit" / "1.0.0", stub("installed"))
    home = make_home(base / "standalone", kit)
    check("standalone install", script, project, verdict="installed", home=home)

    # What the child is really given: the root, the targets, isolation and cmd.exe's lookup.
    project, script = installed("echo")
    (project / "sub").mkdir()
    echo = "console.log(JSON.stringify({verdict: process.argv.slice(2).join(' ') + ' ' +"
    echo += " process.env.NoDefaultCurrentDirectoryInExePath}))"
    home = make_home(base / "echo", write_bridge(base / "echo" / "kit", echo))
    for where in (project, project / "sub"):
        total += 1
        restore_evidence(project)
        argv = ["--agent", "work-intake-classifier", "--target-paths", EVIDENCE]
        argv += ["--dispatch-id", "echo", "--execution-profile", "read-only"]
        _, out, err = run(argv, cwd=where, script=script, home=home)
        got = json.loads(out).get("verdict", "") if out.strip() else ""
        wanted = [f"--cwd {project.as_posix()} ", f"--target-paths {EVIDENCE} "]
        if not all(w in got for w in [*wanted, "--isolate-project true 1"]):
            failures.append(f"[child arguments from {where.name}] {out!r} {err!r}")

    root, script = checkout("pointer")
    (root / ".git").rmdir()
    (root / ".git").write_text("gitdir: /no/such/dir\n", encoding="utf-8")
    check("an unreadable git pointer", script, root, detail="could not read the git directory")

    project, script = installed("missing")
    (project / EVIDENCE).unlink()
    home = make_home(base / "missing", write_bridge(base / "missing" / "kit", stub("installed")))
    check("a missing target", script, project, detail="does not exist", home=home, missing=True)

    project, script = installed("alone")
    check("no codex-kit installed", script, project, detail="codex-kit is not installed")

    # The classifier refuses --repo-root, so the cases that pass one use the reviewer.
    project, script = installed("hostile")
    check(
        "--repo-root never selects the bridge",
        script,
        project,
        detail="codex-kit is not installed",
        extra=("--repo-root", str(project)),
        agent="work-transition-reviewer",
    )

    root, script = checkout("in-repo")
    home = make_home(base / "in-repo", root / "plugins" / "codex-kit")
    check("an installed root in the repository", script, root, detail="lies inside", home=home)

    root, script = checkout("worktree")
    other = base / "worktree" / "other"
    kit = write_bridge(other / "plugins" / "codex-kit", stub("other"))
    entry = root / ".git" / "worktrees" / "other"
    entry.mkdir(parents=True)
    (entry / "gitdir").write_text(f"{other / '.git'}\n", encoding="utf-8")
    (other / ".git").write_text(f"gitdir: {entry}\n", encoding="utf-8")
    home = make_home(base / "worktree", kit)
    check("an installed root in a worktree", script, root, detail="lies inside", home=home)

    # An entry whose gitdir cannot be read: refused, not left out of the forbidden roots.
    root, script = checkout("unreadable-entry")
    (root / ".git" / "worktrees" / "bad" / "gitdir").mkdir(parents=True)
    check("an unreadable worktree entry", script, root, detail="could not read the worktree entry")

    # An entry with no gitdir is not a worktree, for git either: skipped.
    root, script = checkout("leftover-entry")
    (root / ".git" / "worktrees" / "leftover").mkdir(parents=True)
    (root / ".git" / "worktrees" / "notes.bak").write_text("x", encoding="utf-8")
    check("a leftover entry and a stray file", script, root, verdict="sibling")

    root, script = checkout("narrow")
    elsewhere, _ = checkout("elsewhere")
    home = make_home(base / "narrow", root / "plugins" / "codex-kit")
    # A --repo-root naming another repository is now refused before the forbidden roots are
    # computed (PR #1005), so it can no longer narrow them; the run still ends in a refusal.
    check(
        "--repo-root cannot narrow the refusal",
        script,
        root,
        detail="neither this plugin's checkout",
        extra=("--repo-root", str(elsewhere)),
        home=home,
        agent="work-transition-reviewer",
    )

    # The classifier's own limits, checked before any path is resolved: no --repo-root or
    # --cwd, and evidence only as a relative .md path directly in the evidence directory.
    # A refused call keeps every file it was given.
    root, script = checkout("classifier-limits")
    for flag in ("--repo-root", "--cwd"):
        check(f"classifier {flag}", script, root, detail="refuses", extra=(flag, str(root)))
    # An empty value is still a value: only an omitted flag gets the default root.
    check("classifier empty --repo-root=", script, root, detail="refuses", extra=("--repo-root=",))
    check("classifier --repo", script, root, detail="unrecognized", extra=("--repo", str(root)))
    bridge = ".temp/workmanagement-kit-bridge"
    for name, target in (
        ("a double suffix", f"{bridge}/x.md.txt"),
        ("a stream name", f"{bridge}/x.txt:s.md"),
    ):
        check(f"classifier evidence: {name}", script, root, detail="relative .md", target=target)
    for name, target in (
        ("a repository file", "notes.md"),
        ("a nested file", f"{bridge}/sub/x.md"),
        ("a non-Markdown file", f"{bridge}/x.txt"),
        ("a parent step", f"{bridge}/../x.md"),
        ("an absolute path", str(root / EVIDENCE)),
    ):
        written = Path(target) if Path(target).is_absolute() else root / target
        written.parent.mkdir(parents=True, exist_ok=True)
        written.write_text("evidence content", encoding="utf-8")
        check(f"classifier evidence: {name}", script, root, detail="relative .md", target=target)
        if not written.is_file():
            failures.append(f"[classifier evidence: {name}] deleted a file it refused")
    check("classifier evidence accepted", script, root, verdict="sibling")
    if (root / EVIDENCE).exists():
        failures.append("[classifier evidence accepted] evidence left after the dispatch")
    check("classifier evidence: ./ prefix", script, root, verdict="sibling", target=f"./{EVIDENCE}")

    root, script = checkout("ambiguous")
    kits = [write_bridge(base / "ambiguous" / n, stub(n)) for n in ("a", "b")]
    home = make_home(base / "ambiguous", *kits)
    check("two roots are refused, no fallback", script, root, detail="found 2", home=home)

    root, script = checkout("broken")
    home = make_home(base / "broken", raw="{")
    check("a broken registry, no fallback", script, root, detail="could not be read", home=home)

    root, script = checkout("relative")
    home = make_home(base / "relative", "plugins/codex-kit")
    check("a relative installPath", script, root, detail="not absolute", home=home)

    root, script = checkout("planted")
    bin_dir = root / "bin"
    bin_dir.mkdir()
    shutil.copy(sys.executable, bin_dir / ("node.exe" if os.name == "nt" else "node"))
    path = str(bin_dir) + os.pathsep + os.environ["PATH"]
    check("a node inside the repository", script, root, detail="node on PATH", env={"PATH": path})

    root, script = checkout("preload", bridge=None)
    write_bridge(
        root / "plugins" / "codex-kit",
        "console.log(JSON.stringify({verdict: ['NODE_OPTIONS', 'GIT_DIR', 'LD_PRELOAD',"
        " 'DYLD_INSERT_LIBRARIES', 'GLIBC_TUNABLES', 'BASH_ENV', 'ENV', 'CODEX_HOME']"
        ".filter(k => k in process.env).join()}))",
    )
    env = {"NODE_OPTIONS": "--no-warnings", "GIT_DIR": "x", "LD_PRELOAD": "x"}
    env.update(DYLD_INSERT_LIBRARIES="x", GLIBC_TUNABLES="x", BASH_ENV="x", ENV="x")
    check("loader and shell start-up variables are dropped", script, root, verdict="", env=env)

    # CODEX_HOME selects Codex's configuration: kept outside the repository, refused inside it.
    outside = str(base / "codex-home")
    check(
        "a CODEX_HOME outside is kept",
        script,
        root,
        verdict="CODEX_HOME",
        env={"CODEX_HOME": outside},
    )
    for name, value in (("inside", str(root / ".codex")), ("relative", "codex-home")):
        check(f"a CODEX_HOME {name}", script, root, detail="CODEX_HOME", env={"CODEX_HOME": value})

    # Issue #918: endpoint variables are dropped; credentials, proxies and checked knobs stay.
    root, script = checkout("endpoints", bridge=None)
    kept = ["CODEX_API_KEY", "HTTPS_PROXY", "CODEX_KIT_REVIEW_MODEL"]
    gone = ["OPENAI_BASE_URL", "CODEX_OSS_BASE_URL", "CODEX_APP_SERVER_LOGIN_ISSUER"]
    gone += ["CODEX_KIT_REVIEW_REPO_ROOT", "CODEX_REFRESH_TOKEN_URL_OVERRIDE"]
    write_bridge(
        root / "plugins" / "codex-kit",
        f"console.log(JSON.stringify({{verdict: {json.dumps(kept + gone)}"
        ".filter(k => k in process.env).join()}))",
    )
    env = {k: "x" for k in kept + gone}
    env["CODEX_KIT_REVIEW_REPO_ROOT"] = str(root)
    check("endpoint variables are dropped", script, root, verdict=",".join(kept), env=env)

    # Certificate variables: kept outside the repository, refused inside it or relative.
    outside = str(base / "certs.pem")
    check("a certificate outside is kept", script, root, verdict="", env={"SSL_CERT_FILE": outside})
    # Empty values and empty list entries are skipped, not read as the working directory.
    empty = {"SSL_CERT_FILE": "", "SSL_CERT_DIR": os.pathsep.join(["", str(base), ""])}
    check("empty certificate entries are skipped", script, root, verdict="", env=empty)
    # Git for Windows' home when HOME is unset: the joined HOMEDRIVE + HOMEPATH.
    planted_home = root / "home"
    split = {
        "HOMEDRIVE": planted_home.drive,
        "HOMEPATH": str(planted_home)[len(planted_home.drive) :],
    }
    check("a HOMEDRIVE/HOMEPATH inside", script, root, detail="HOMEDRIVE/HOMEPATH", env=split)
    # A home outside the repository is kept, unless what Codex or git reads below it is the
    # repository: a checkout named .codex under HOME, or git under XDG_CONFIG_HOME.
    check("a home above the repository", script, root, verdict="", env={"HOME": str(base)})
    for name, folder in (("HOME", ".codex"), ("HOME", ".config/git"), ("XDG_CONFIG_HOME", "git")):
        named, _ = checkout(f"below-{folder.replace('/', '-')}")
        home = named.parent
        (home / folder).parent.mkdir(parents=True, exist_ok=True)
        renamed = named.rename(home / folder)
        check(
            f"a checkout named {folder} below {name}",
            plugin_copy(renamed),
            renamed,
            detail=name,
            env={name: str(home)},
        )
    # On Linux and macOS Node's os.tmpdir() reads TMP before TEMP, Python's tempfile TEMP before
    # TMP: each is checked.
    temp = {"TMPDIR": str(base), "TEMP": str(base), "TMP": str(root / "tmp2")}
    check("a TMP inside the repository", script, root, detail="TMP is relative", env=temp)
    for name, value in (
        ("HOME", str(root / "home")),
        ("XDG_CONFIG_HOME", str(root / "config")),
        ("SSL_CERT_FILE", str(root / "ca.pem")),
        ("CODEX_CA_CERTIFICATE", "ca.pem"),
        ("REQUESTS_CA_BUNDLE", str(root / "ca.pem")),
        ("SSL_CERT_DIR", os.pathsep.join([str(base), str(root / "certs")])),
    ):
        check(f"a {name} inside or relative", script, root, detail=name, env={name: value})

    # The scratch directory follows TMPDIR/TMP/TEMP: never one inside the repository.
    planted = root / "tmp"
    planted.mkdir()
    temp = {"TMP": str(planted), "TEMP": str(planted), "TMPDIR": str(planted)}
    check("a temp directory inside the repository", script, root, detail="temp directory", env=temp)
    if scratch_leaks(planted):
        failures.append("[a temp directory inside the repository] scratch left behind")

    # SystemRoot and ComSpec: from the OS on Windows, dropped on Linux and macOS.
    root, script = checkout("windows-variables", bridge=None)
    write_bridge(
        root / "plugins" / "codex-kit",
        "console.log(JSON.stringify({verdict: "
        "[process.env.SystemRoot, process.env.ComSpec].join('|')}))",
    )
    expected = "|"
    if os.name == "nt":
        found = ctypes.create_unicode_buffer(32768)
        ctypes.windll.kernel32.GetSystemWindowsDirectoryW(found, len(found))
        expected = f"{found.value}|{Path(found.value) / 'System32' / 'cmd.exe'}"
    planted = {"SystemRoot": str(root), "ComSpec": str(root / "cmd.exe")}
    check("SystemRoot and ComSpec come from the OS", script, root, verdict=expected, env=planted)

    # The real _home(): no variable a repository's settings could set may move it.
    code = (
        "import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1]); "
        "import wmgt_bridge_caller as m; print(m._home())"
    )
    homes = []
    for value in (None, str(base)):
        env = dict(os.environ)
        if value:
            env.update(HOME=value, USERPROFILE=value, CLAUDE_CONFIG_DIR=value)
        argv = [sys.executable, "-c", code, str(SCRIPT.parent)]
        homes.append(subprocess.run(argv, capture_output=True, text=True, env=env).stdout.strip())
    total += 1
    if not homes[0] or homes[0] != homes[1]:
        failures.append(f"[environment moves the home] {homes}")
    return total


def make_dir_link(link, target):
    """A directory symlink at link, or on Windows without symlink rights a junction.
    Returns False when neither can be created, so the caller skips the case."""
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except OSError:
        pass
    if sys.platform == "win32":
        try:
            import _winapi

            _winapi.CreateJunction(str(target), str(link))
            return True
        except OSError:
            pass
    return False


def make_tmp_env(tmp_path, name):
    tmp_env = tmp_path / name
    tmp_env.mkdir()
    return tmp_env


def scratch_leaks(tmp_env):
    """Any workmanagement-kit-bridge-* directory left under tmp_env is a
    leak -- a successful cleanup removes both the instruction file and its
    containing mkdtemp() directory."""
    return list(tmp_env.glob("workmanagement-kit-bridge-*"))


def main():
    failures = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # 1. Empty target_paths -> clean typed failure, not a crash.
        root = make_fake_repo(tmp_path / "case1")
        code, out, err = run(
            [
                "--agent",
                "work-transition-reviewer",
                "--target-paths",
                "",
                "--dispatch-id",
                "t1",
                "--execution-profile",
                "read-only",
                "--repo-root",
                str(root),
            ]
        )
        payload = json.loads(out) if out.strip() else None
        if code != 1 or not payload or payload.get("ok") is not False:
            failures.append(
                f"[empty target_paths] expected clean ok:false/exit 1, got code={code} out={out!r}"
            )
        elif "target_paths" not in payload.get("detail", ""):
            failures.append(f"[empty target_paths] detail doesn't mention target_paths: {payload}")

        # 2. danger-full-access is rejected locally (defense in depth).
        root = make_fake_repo(tmp_path / "case2")
        code, out, err = run(
            [
                "--agent",
                "work-transition-reviewer",
                "--target-paths",
                str(root / EVIDENCE),
                "--dispatch-id",
                "t2",
                "--execution-profile",
                "danger-full-access",
                "--repo-root",
                str(root),
            ]
        )
        payload = json.loads(out) if out.strip() else None
        if code != 1 or not payload or "danger-full-access" not in payload.get("detail", ""):
            failures.append(f"[danger-full-access] expected rejection, got code={code} out={out!r}")

        # 3. Invalid dispatch_id is rejected before any path is touched.
        root = make_fake_repo(tmp_path / "case3")
        tmp_env = make_tmp_env(tmp_path, "case3-tmp")
        code, out, err = run(
            [
                "--agent",
                "work-transition-reviewer",
                "--target-paths",
                str(root / EVIDENCE),
                "--dispatch-id",
                "../../evil",
                "--execution-profile",
                "read-only",
                "--repo-root",
                str(root),
            ],
            tmp_env=tmp_env,
        )
        payload = json.loads(out) if out.strip() else None
        if code != 1 or not payload or "does not match" not in payload.get("detail", ""):
            failures.append(
                f"[bad dispatch_id] expected clean rejection, got code={code} out={out!r}"
            )
        if scratch_leaks(tmp_env):
            failures.append("[bad dispatch_id] should never have written any scratch dir")

        # 4. --cwd diverging from --repo-root is rejected.
        root = make_fake_repo(tmp_path / "case4")
        other_dir = tmp_path / "case4-other"
        other_dir.mkdir()
        code, out, err = run(
            [
                "--agent",
                "work-transition-reviewer",
                "--target-paths",
                str(root / EVIDENCE),
                "--dispatch-id",
                "t4",
                "--execution-profile",
                "read-only",
                "--repo-root",
                str(root),
                "--cwd",
                str(other_dir),
            ]
        )
        payload = json.loads(out) if out.strip() else None
        if code != 1 or not payload or "--cwd" not in payload.get("detail", ""):
            failures.append(f"[cwd != root] expected rejection, got code={code} out={out!r}")

        # 5. Regression (BUG_0002, Devin round 2): a missing bridge-invoke.mjs
        # raises FileNotFoundError AFTER the instruction file is written --
        # confirm it's still cleaned up, not leaked.
        root = make_fake_repo(tmp_path / "case5")  # no bridge_stub -> missing
        tmp_env = make_tmp_env(tmp_path, "case5-tmp")
        code, out, err = run(
            [
                "--agent",
                "work-transition-reviewer",
                "--target-paths",
                str(root / EVIDENCE),
                "--dispatch-id",
                "t5",
                "--execution-profile",
                "read-only",
                "--repo-root",
                str(root),
            ],
            tmp_env=tmp_env,
        )
        payload = json.loads(out) if out.strip() else None
        if code != 1 or not payload or payload.get("ok") is not False:
            failures.append(
                f"[missing bridge script] expected clean ok:false, got code={code} out={out!r}"
            )
        leaked = scratch_leaks(tmp_env)
        if leaked:
            failures.append(f"[missing bridge script] instruction dir leaked: {leaked}")

        # 6. Targets are pinned to the evidence directory: the repo root itself, a file
        # elsewhere in the repository and a root without .git are refused before any
        # scratch directory is created (security review of the pinned grant, M2).
        root = make_fake_repo(tmp_path / "case6", bridge_stub=STUB_BRIDGE_SUCCESS)
        (root / "secret.txt").write_text("secret", encoding="utf-8")
        bare = tmp_path / "case6-bare"
        (bare / ".temp" / "workmanagement-kit-bridge").mkdir(parents=True)
        (bare / EVIDENCE).write_text("evidence content", encoding="utf-8")
        copy_plugin(bare / "plugins" / "workmanagement-kit")
        nested = root / ".temp" / "workmanagement-kit-bridge" / "sub"
        nested.mkdir()
        (nested / "evidence.md").write_text("nested evidence", encoding="utf-8")
        refusals = [
            ("repo root as target", str(root), root, "must be a file under"),
            (
                "file in a subdirectory of the evidence directory",
                ".temp/workmanagement-kit-bridge/sub/evidence.md",
                root,
                "must be a file under",
            ),
            ("file outside the evidence directory", "secret.txt", root, "must be a file under"),
            (
                "evidence directory itself",
                str(root / ".temp" / "workmanagement-kit-bridge"),
                root,
                "must be a file under",
            ),
            ("root without .git", EVIDENCE, bare, "not a repository root"),
        ]
        # A hard link in the evidence directory to a file elsewhere passes the path checks
        # (PR #1005 CI Codex review, round 1).
        outside = tmp_path / "case6-outside-secret.txt"
        outside.write_text("outside secret", encoding="utf-8")
        hard_link = root / ".temp" / "workmanagement-kit-bridge" / "linked.md"
        try:
            os.link(outside, hard_link)
        except OSError:
            print("SKIP: [hard-linked evidence file] no hard link support")
        else:
            refusals.append(
                (
                    "hard-linked evidence file",
                    ".temp/workmanagement-kit-bridge/linked.md",
                    root,
                    "is a hard link",
                )
            )
        for label, target, repo, needle in refusals:
            tmp_env = make_tmp_env(tmp_path, "case6-" + re.sub(r"\W+", "-", label))
            code, out, err = run(
                [
                    "--agent",
                    "work-transition-reviewer",
                    "--target-paths",
                    target,
                    "--dispatch-id",
                    "t6",
                    "--execution-profile",
                    "read-only",
                    "--repo-root",
                    str(repo),
                ],
                tmp_env=tmp_env,
            )
            payload = json.loads(out) if out.strip() else None
            if code != 1 or not payload or needle not in payload.get("detail", ""):
                failures.append(f"[{label}] expected refusal, got code={code} out={out!r}")
            if scratch_leaks(tmp_env):
                failures.append(f"[{label}] instruction dir created for a refused target")

        # 6a. An explicit --repo-root naming another repository is refused: the script runs from
        # this checkout and the working directory is no repository (PR #1005 Claude review).
        other = make_fake_repo(tmp_path / "case6a-other", bridge_stub=STUB_BRIDGE_SUCCESS)
        outside_cwd = tmp_path / "case6a-cwd"
        outside_cwd.mkdir()
        tmp_env = make_tmp_env(tmp_path, "case6a")
        code, out, err = run(
            [
                "--agent",
                "work-transition-reviewer",
                "--target-paths",
                EVIDENCE,
                "--dispatch-id",
                "t6a",
                "--execution-profile",
                "read-only",
                "--repo-root",
                str(other),
            ],
            cwd=str(outside_cwd),
            tmp_env=tmp_env,
            script=SCRIPT,
        )
        payload = json.loads(out) if out.strip() else None
        if (
            code != 1
            or not payload
            or "neither this plugin's checkout" not in payload.get("detail", "")
        ):
            failures.append(f"[foreign --repo-root] expected refusal, got code={code} out={out!r}")
        if scratch_leaks(tmp_env):
            failures.append("[foreign --repo-root] instruction dir created for a refused root")

        # 6b. A linked .temp or evidence directory that resolves onto the root, and a `..`
        # traversal out of the evidence directory, are refused (security review pass 2, m1/m5).
        link_cases = []
        root = make_fake_repo(tmp_path / "case6b-traversal", bridge_stub=STUB_BRIDGE_SUCCESS)
        (root / "secret.txt").write_text("secret", encoding="utf-8")
        link_cases.append(
            (
                "dotdot traversal",
                root,
                ".temp/workmanagement-kit-bridge/../../secret.txt",
                "must be a file under",
            )
        )
        root = make_fake_repo(tmp_path / "case6b-temp-link", bridge_stub=STUB_BRIDGE_SUCCESS)
        shutil.rmtree(root / ".temp")
        (root / "workmanagement-kit-bridge").mkdir()
        (root / "workmanagement-kit-bridge" / "evidence.md").write_text("x", encoding="utf-8")
        if make_dir_link(root / ".temp", root):
            link_cases.append(("linked .temp", root, EVIDENCE, "linked .temp or evidence"))
        else:
            print("SKIP: [linked .temp] no symlink or junction support")
        root = make_fake_repo(tmp_path / "case6b-dir-link", bridge_stub=STUB_BRIDGE_SUCCESS)
        (root / "secret.txt").write_text("secret", encoding="utf-8")
        shutil.rmtree(root / ".temp" / "workmanagement-kit-bridge")
        if make_dir_link(root / ".temp" / "workmanagement-kit-bridge", root):
            link_cases.append(
                (
                    "linked evidence directory",
                    root,
                    ".temp/workmanagement-kit-bridge/secret.txt",
                    "linked .temp or evidence",
                )
            )
        else:
            print("SKIP: [linked evidence directory] no symlink or junction support")
        for label, repo, target, needle in link_cases:
            tmp_env = make_tmp_env(tmp_path, "case6b-" + re.sub(r"\W+", "-", label))
            code, out, err = run(
                [
                    "--agent",
                    "work-transition-reviewer",
                    "--target-paths",
                    target,
                    "--dispatch-id",
                    "t6b",
                    "--execution-profile",
                    "read-only",
                    "--repo-root",
                    str(repo),
                ],
                tmp_env=tmp_env,
            )
            payload = json.loads(out) if out.strip() else None
            if code != 1 or not payload or needle not in payload.get("detail", ""):
                failures.append(f"[{label}] expected refusal, got code={code} out={out!r}")
            if scratch_leaks(tmp_env):
                failures.append(f"[{label}] instruction dir created for a refused target")

        # 7. Happy path with a stub bridge: relative --target-paths resolves
        # against root even when invoked from an unrelated cwd (regression
        # for the round-1 fix: paths used to resolve against the process's
        # actual cwd instead of --repo-root). Also confirms cleanup after
        # a successful dispatch.
        root = make_fake_repo(tmp_path / "case7", bridge_stub=STUB_BRIDGE_SUCCESS)
        unrelated_cwd = tmp_path / "case7-unrelated-cwd"
        unrelated_cwd.mkdir()
        tmp_env = make_tmp_env(tmp_path, "case7-tmp")
        code, out, err = run(
            [
                "--agent",
                "work-transition-reviewer",
                "--target-paths",
                EVIDENCE,  # relative -- must resolve against root, not cwd
                "--dispatch-id",
                "t7",
                "--execution-profile",
                "read-only",
                "--repo-root",
                str(root),
            ],
            cwd=str(unrelated_cwd),
            tmp_env=tmp_env,
        )
        payload = json.loads(out) if out.strip() else None
        if code != 0 or not payload or payload.get("verdict") != "pass":
            failures.append(
                f"[relative target from unrelated cwd] expected success, "
                f"got code={code} out={out!r}"
            )
        if scratch_leaks(tmp_env):
            failures.append(
                "[relative target from unrelated cwd] instruction dir not cleaned up after success"
            )
        if (root / EVIDENCE).exists():
            failures.append(
                "[relative target from unrelated cwd] evidence not deleted after dispatch"
            )

        # 7b. The evidence survives a dry run and a refusal before the bridge runs (a node on
        # PATH inside the repository), so the caller can retry.
        root = make_fake_repo(tmp_path / "case7b", bridge_stub=STUB_BRIDGE_SUCCESS)
        base_args = ["--agent", "work-transition-reviewer", "--target-paths", EVIDENCE]
        base_args += ["--dispatch-id", "t7b", "--execution-profile", "read-only"]
        base_args += ["--repo-root", str(root)]
        planted = root / "bin"
        planted.mkdir()
        (planted / ("node.exe" if os.name == "nt" else "node")).write_text("", encoding="utf-8")
        (planted / ("node.exe" if os.name == "nt" else "node")).chmod(0o755)
        # A node outside the repository that cannot start (an empty file): found, then the
        # launch raises OSError, so the bridge never ran (cross-model review of issue #252, F1).
        broken = tmp_path / "case7b-broken-node"
        broken.mkdir()
        (broken / ("node.exe" if os.name == "nt" else "node")).write_text("", encoding="utf-8")
        (broken / ("node.exe" if os.name == "nt" else "node")).chmod(0o755)
        kept_cases = [
            ("dry run", [*base_args, "--dry-run"], None, '"verdict": "pass"'),
            ("refusal before the bridge", base_args, {"PATH": str(planted)}, "node on PATH"),
            ("node that fails to start", base_args, {"PATH": str(broken)}, '"category"'),
        ]
        for label, argv, env, needle in kept_cases:
            tmp_env = make_tmp_env(tmp_path, "case7b-" + label.replace(" ", "-"))
            code, out, err = run(argv, tmp_env=tmp_env, extra_env=env)
            if needle not in out:
                failures.append(f"[{label}] unexpected result: code={code} out={out!r}")
            if not (root / EVIDENCE).exists():
                failures.append(f"[{label}] evidence deleted although the bridge did not run")

        # 8. Regression (Devin/Codex round 1, Finding E): a typed failure the
        # bridge writes to stderr (not stdout) is parsed and its real
        # category surfaces -- not the generic bridge_caller_invocation_error.
        root = make_fake_repo(tmp_path / "case8", bridge_stub=STUB_BRIDGE_STDERR_FAILURE)
        tmp_env = make_tmp_env(tmp_path, "case8-tmp")
        code, out, err = run(
            [
                "--agent",
                "work-transition-reviewer",
                "--target-paths",
                str(root / EVIDENCE),
                "--dispatch-id",
                "t8",
                "--execution-profile",
                "read-only",
                "--repo-root",
                str(root),
            ],
            tmp_env=tmp_env,
        )
        payload = json.loads(out) if out.strip() else None
        if code != 1 or not payload or payload.get("category") != "non_zero_exit":
            failures.append(
                f"[stderr typed failure] expected category non_zero_exit, "
                f"got code={code} out={out!r}"
            )
        if scratch_leaks(tmp_env):
            failures.append("[stderr typed failure] instruction dir not cleaned up after failure")

        # 9. Regression (CodeRabbit round 2): an invalid --agent choice used
        # to bypass the typed-failure contract entirely (raw argparse usage
        # text on stderr, bare exit(2), no JSON on stdout at all).
        code, out, err = run(
            [
                "--agent",
                "nonexistent-agent",
                "--target-paths",
                "x",
                "--dispatch-id",
                "t9",
                "--execution-profile",
                "read-only",
            ]
        )
        payload = json.loads(out) if out.strip() else None
        if code != 1 or not payload or "invalid choice" not in payload.get("detail", ""):
            failures.append(
                f"[invalid --agent] expected clean typed failure, "
                f"got code={code} out={out!r} err={err!r}"
            )

        # 10. Regression (CodeRabbit round 2): a missing required option hit
        # the same bypass as case 9 above.
        code, out, err = run(["--agent", "work-transition-reviewer", "--target-paths", "x"])
        payload = json.loads(out) if out.strip() else None
        if code != 1 or not payload or "required" not in payload.get("detail", ""):
            failures.append(
                f"[missing required option] expected clean typed failure, "
                f"got code={code} out={out!r} err={err!r}"
            )

        # 11-14. Pinned flags: a skill's prefix grant names one agent and read-only, so a
        # different profile, a repeated --agent/--execution-profile or an abbreviated flag
        # (argparse's last value would otherwise win) is refused before any dispatch.
        base = ["--target-paths", "x", "--dispatch-id", "t11"]
        pinned_cases = [
            (
                "workspace-write profile",
                [
                    "--agent",
                    "work-transition-reviewer",
                    *base,
                    "--execution-profile",
                    "workspace-write",
                ],
                "refused",
            ),
            (
                "repeated --agent",
                [
                    "--agent",
                    "work-transition-reviewer",
                    *base,
                    "--execution-profile",
                    "read-only",
                    "--agent=work-intake-classifier",
                ],
                "only once",
            ),
            (
                "repeated --execution-profile",
                [
                    "--agent",
                    "work-transition-reviewer",
                    *base,
                    "--execution-profile",
                    "read-only",
                    "--execution-profile",
                    "workspace-write",
                ],
                "only once",
            ),
            (
                "abbreviated --agent",
                [
                    "--agent",
                    "work-transition-reviewer",
                    *base,
                    "--execution-profile",
                    "read-only",
                    "--agen",
                    "work-intake-classifier",
                ],
                "unrecognized",
            ),
        ]
        for label, argv, needle in pinned_cases:
            code, out, err = run(argv)
            payload = json.loads(out) if out.strip() else None
            if code != 1 or not payload or needle not in payload.get("detail", ""):
                failures.append(f"[{label}] expected typed refusal, got code={code} out={out!r}")

    with tempfile.TemporaryDirectory() as tmp:
        total = (
            10
            + len(refusals)
            - 1
            + len(link_cases)
            + len(kept_cases)
            + len(pinned_cases)
            + locator_cases(Path(tmp).resolve(), failures)
        )

    if failures:
        print(f"FAIL: {len(failures)} case(s) failed")
        for f in failures:
            print(f"  - {f}")
        return 1

    print(f"PASS: all {total} fixture cases behaved as expected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
