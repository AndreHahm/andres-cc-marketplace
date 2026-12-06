"""Tests for scripts/anls_sequence_miner.py: repeated-subsequence counting and the command-line
entry point, including its input validation."""

import json
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
SCRIPT = SCRIPTS_DIR / "anls_sequence_miner.py"
sys.path.insert(0, str(SCRIPTS_DIR))
import anls_sequence_miner as sequence_miner  # noqa: E402


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def test_find_repeated_subsequences_counts_repeats():
    found = sequence_miner.find_repeated_subsequences(["a", "b", "a", "b", "c"], 2, 2)
    assert {"sequence": ["a", "b"], "length": 2, "count": 2} in found
    assert all(item["count"] >= 2 for item in found)


def test_cli_reports_repeats(tmp_path):
    tokens = tmp_path / "tokens.json"
    tokens.write_text(json.dumps(["x", "y", "x", "y", "x", "y"]), encoding="utf-8")

    proc = _run("--input", str(tokens), "--min-length", "2", "--min-occurrences", "3")

    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["token_count"] == 6
    assert {"sequence": ["x", "y"], "length": 2, "count": 3} in out["repeated_subsequences"]


def test_cli_rejects_non_string_array(tmp_path):
    tokens = tmp_path / "tokens.json"
    tokens.write_text(json.dumps([1, 2]), encoding="utf-8")

    proc = _run("--input", str(tokens))

    assert proc.returncode == 1
    assert "JSON array of strings" in proc.stderr


def test_cli_reports_unreadable_input(tmp_path):
    proc = _run("--input", str(tmp_path / "missing.json"))

    assert proc.returncode == 1
    assert "could not read" in proc.stderr
