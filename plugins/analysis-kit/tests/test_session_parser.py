"""Tests for scripts/anls_session_parser.py: the command-line entry point, usage totals, the
date-only --since/--until bounds, an unreadable session file and the no-session-files result."""

import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "anls_session_parser.py"


def _run(*args: str, home: Path | None = None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    if home is not None:
        env["HOME"] = str(home)
        env["USERPROFILE"] = str(home)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )


def _write_session(path: Path) -> None:
    records = [
        {
            "type": "user",
            "timestamp": "2026-12-01T10:00:00Z",
            "sessionId": "s1",
            "message": {"role": "user", "content": "hello"},
        },
        {
            "type": "assistant",
            "timestamp": "2026-12-01T10:00:05Z",
            "sessionId": "s1",
            "message": {
                "role": "assistant",
                "content": [
                    {"type": "text", "text": "hi"},
                    {"type": "tool_use", "name": "Read", "id": "t1", "input": {}},
                ],
                "usage": {
                    "input_tokens": 100,
                    "output_tokens": 20,
                    "cache_read_input_tokens": 5,
                    "cache_creation_input_tokens": 7,
                },
            },
        },
        {
            "type": "assistant",
            "timestamp": "2026-12-03T09:00:00Z",
            "sessionId": "s1",
            "message": {"role": "assistant", "content": "later", "usage": {"input_tokens": 1}},
        },
    ]
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


def test_session_file_summary_and_usage(tmp_path):
    session = tmp_path / "s1.jsonl"
    _write_session(session)

    proc = _run("--session-file", str(session))

    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    summary = out["summary"]
    assert summary["session_files"] == 1
    assert summary["event_count"] == 3
    assert summary["assistant_turns"] == 2
    assert summary["tool_calls"] == 1
    assert summary["total_input_tokens"] == 101
    assert summary["total_output_tokens"] == 20
    usage = out["sessions"][0]["events"][1]["usage"]
    assert usage == {
        "input_tokens": 100,
        "output_tokens": 20,
        "cache_read_input_tokens": 5,
        "cache_creation_input_tokens": 7,
    }
    assert out["sessions"][0]["events"][0]["usage"] is None
    assert out["sessions"][0]["provenance"]["timestamp_range"] == {
        "start": "2026-12-01T10:00:00Z",
        "end": "2026-12-03T09:00:00Z",
    }


def test_date_only_bounds_cover_whole_days(tmp_path):
    session = tmp_path / "s1.jsonl"
    _write_session(session)

    proc = _run("--session-file", str(session), "--since", "2026-12-01", "--until", "2026-12-01")

    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["summary"]["event_count"] == 2
    assert out["summary"]["total_input_tokens"] == 100


def test_unreadable_session_file_is_reported(tmp_path):
    missing = tmp_path / "missing.jsonl"

    proc = _run("--session-file", str(missing))

    assert proc.returncode == 0, proc.stderr
    out = json.loads(proc.stdout)
    assert out["summary"]["event_count"] == 0
    assert out["sessions"][0]["provenance"]["source_file"] == str(missing.resolve())
    assert out["sessions"][0]["error"]


def test_no_session_files_found(tmp_path):
    project = tmp_path / "project"
    project.mkdir()

    proc = _run("--project-root", str(project), home=tmp_path / "home")

    assert proc.returncode == 1
    out = json.loads(proc.stdout)
    assert out["error"] == "no_session_files_found"
    assert out["events"] == []
