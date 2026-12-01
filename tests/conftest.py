"""Fixtures shared by every test package."""

from __future__ import annotations

import pytest

from scripts.marketplace_ci import review, review_contract


@pytest.fixture(autouse=True)
def _no_real_codex_version(monkeypatch):
    """Every result records the version the `codex` CLI reports (issue #818). No test may run the
    real Codex CLI, and a run's result must not depend on whether one is installed, so every test
    sees CI's pin; `observed_codex_version` itself is tested in test_reviewer_dispatch.py with
    `subprocess.run` faked."""
    monkeypatch.setattr(review, "observed_codex_version", lambda: review_contract.CODEX_CLI_VERSION)
