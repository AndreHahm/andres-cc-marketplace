"""git-kit's review scripts write UTF-8 to their own stdout and stderr (issue #1011).

They decode git's and gh's output as UTF-8, so text can hold characters the Windows locale codec
(cp1252, what a piped stream uses there) cannot encode; printing or forwarding it would then fail,
for add-waiver after its write has already landed. Each script switches both streams to UTF-8
first thing in main(), before argument parsing, so even --help goes through the new streams.
"""

import importlib.util
import io
import os
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "plugins/git-kit/scripts"
NAMES = [
    "git-codex-parity-review",
    "git-review-accepted-findings",
    "git-review-api",
    "git-review-ledger",
    "git-review-locate-rva",
    "git-verify-fix-diff",
]


def _load(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_") + "_streams", SCRIPTS / f"{name}.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("name", NAMES)
def test_main_switches_a_cp1252_stdout_and_stderr_to_utf8(name, monkeypatch):
    module = _load(name)
    # git-verify-fix-diff's main() drops GIT_* and pins git's environment before parsing
    # arguments; give it a copy so --help leaves the pytest process's environment alone.
    monkeypatch.setattr(os, "environ", os.environ.copy())
    out, err = io.BytesIO(), io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(out, encoding="cp1252"))
    monkeypatch.setattr(sys, "stderr", io.TextIOWrapper(err, encoding="cp1252"))
    monkeypatch.setattr(sys, "argv", [name, "--help"])
    try:
        module.main()
    except SystemExit:
        pass
    assert sys.stdout.encoding == "utf-8" and sys.stderr.encoding == "utf-8"
    print("→")
    print("→", file=sys.stderr)
    sys.stdout.flush()
    sys.stderr.flush()
    # rstrip: a TextIOWrapper on Windows writes \r\n.
    assert out.getvalue().decode("utf-8").rstrip().endswith("→")
    assert err.getvalue().decode("utf-8").rstrip().endswith("→")
