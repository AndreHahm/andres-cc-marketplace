"""git-codex-parity-review.py reads its Python child's output as UTF-8 everywhere (issue #1011).

Kept apart from test_codex_parity_review_script.py, which is skipped on Windows (its stub
executables are POSIX shell scripts): the mismatch these tests pin only shows on Windows, where a
piped Python child writes the locale codec (cp1252) unless told otherwise.
"""

import importlib.util
import os
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "plugins/git-kit/scripts/git-codex-parity-review.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("git_codex_parity_review_encoding", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_run_in_group_reads_a_python_childs_non_ascii_output():
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    code = "import sys; print('\\u2192 \\u2014'); print('\\u2192', file=sys.stderr)"
    result = _load_module()._run_in_group([sys.executable, "-c", code], env=env, timeout=30)
    assert result is not None and result.returncode == 0
    assert result.stdout == "→ —\n" and result.stderr == "→\n"


def test_run_in_group_tells_the_child_to_write_utf8_without_changing_the_callers_env(monkeypatch):
    module = _load_module()
    seen = {}

    class FakeProc:
        pid = 4242
        returncode = 0

        def communicate(self, timeout=None):
            return "", ""

    def popen(argv, **kwargs):
        seen.update(kwargs)
        return FakeProc()

    monkeypatch.setattr(module.subprocess, "Popen", popen)
    monkeypatch.setattr(module, "_windows_job", lambda pid: None)
    monkeypatch.setattr(module, "_close_windows_job", lambda job: None)
    env = {"KEEP": "1"}
    module._run_in_group(["uv"], env=env, timeout=1)
    assert seen["encoding"] == "utf-8"
    assert seen["env"]["PYTHONIOENCODING"] == "utf-8" and seen["env"]["KEEP"] == "1"
    assert env == {"KEEP": "1"}
