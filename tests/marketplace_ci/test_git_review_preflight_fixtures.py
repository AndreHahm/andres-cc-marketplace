"""Runs cross-model-review's Preflight fixture checks (issue #915): the script is standalone and
outside pytest's testpaths, so no workflow ran it and a failing check went unreported."""

import importlib.util
import os
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "plugins"
    / "git-kit"
    / "skills"
    / "cross-model-review"
    / "scripts"
    / "preflight_fixtures_test.py"
)


def _load():
    spec = importlib.util.spec_from_file_location("git_review_preflight_fixtures", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FIXTURES = _load()

# Checks that cannot pass on Windows by design, with the reason.
POSIX_ONLY = {
    "test_a_program_in_the_checkout_is_never_run": "builds PATH from native paths and symlinks",
    "test_intent_add_refusal_is_disclosed": "refuses through POSIX mode bits (chmod 750)",
}


@pytest.mark.parametrize("check", FIXTURES.CHECKS, ids=lambda check: check.__name__)
def test_the_preflight_fixture_check_passes(check):
    if os.name == "nt" and check.__name__ in POSIX_ONLY:
        pytest.skip(POSIX_ONLY[check.__name__])
    ok, message = check()
    assert ok, message
