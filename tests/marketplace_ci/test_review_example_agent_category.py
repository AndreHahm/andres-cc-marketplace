"""Example-agent findings (issue #990): a Minor or Major finding about an example agent's tool
grants or database guidance, in a skill's `references/` or `assets/` documents, is a notice; a
Critical one still blocks. Same guards as #862 and #988."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from scripts.marketplace_ci import review_contract as rc
from scripts.marketplace_ci.review import (
    Finding,
    ReviewResult,
    aggregate_findings,
    gate_decision,
)

AGENT = rc.CATEGORY_EXAMPLE_AGENT
SECRET = rc.CATEGORY_SENSITIVE_DATA
SKILL_DIR = "plugins/demo-kit/skills/x"


def _finding(category, path, severity="Major", **extra):
    return Finding(
        reviewer=extra.pop("reviewer", "security-reviewer"),
        severity=severity,
        rule=extra.pop("rule", "security-guidance"),
        path=path,
        evidence="e",
        remediation="r",
        line=extra.pop("line", 3),
        category=category,
        **extra,
    )


def _outcome(finding):
    return gate_decision(finding, in_diff=True).outcome


EXAMPLE_AGENT_DOCUMENTS = [
    f"{SKILL_DIR}/references/configuration-reference.md",
    f"{SKILL_DIR}/references/deep/tool-scoping.md",
    f"{SKILL_DIR}/assets/template-database-query.md",
    ".claude/skills/x/references/a.md",
    ".agents/skills/x/assets/example-db-analyzer.md",
    f"./{SKILL_DIR}//references/a.md",
]


@pytest.mark.parametrize("severity", ["Major", "Minor"])
@pytest.mark.parametrize("reviewer", ["security-reviewer", "skill-reviewer", "dependency-reviewer"])
@pytest.mark.parametrize("path", EXAMPLE_AGENT_DOCUMENTS)
def test_a_major_or_minor_example_agent_finding_is_a_notice(severity, reviewer, path):
    assert _outcome(_finding(AGENT, path, severity, reviewer=reviewer)) == "notice"


@pytest.mark.parametrize("path", EXAMPLE_AGENT_DOCUMENTS)
def test_a_critical_example_agent_finding_still_blocks(path):
    assert _outcome(_finding(AGENT, path, "Critical")) == "block"


@pytest.mark.parametrize(
    "path",
    [
        "plugins/demo-kit/agents/db-analyst.md",
        ".claude/agents/db-analyst.md",
        f"{SKILL_DIR}/SKILL.md",
        f"{SKILL_DIR}/examples/db-analyst.md",
        f"{SKILL_DIR}/templates/agent.md",
        f"{SKILL_DIR}/assets/settings.json",
        f"{SKILL_DIR}/references/query.py",
        f"{SKILL_DIR}/scripts/check.md",
        "plugins/demo-kit/commands/query.md",
        "docs/ci.md",
        f"{SKILL_DIR}/references/agents/db.md",
        f"{SKILL_DIR}/assets/agents/db.md",
        f"{SKILL_DIR}/references/deep/hooks/a.md",
        f"{SKILL_DIR}/assets/scripts/a.md",
    ],
)
def test_an_example_agent_label_anywhere_else_still_blocks(path):
    assert _outcome(_finding(AGENT, path, skill_section="body")) == "block"


def test_every_named_path_must_be_in_a_reference_or_asset_document():
    agent = _finding(AGENT, f"{SKILL_DIR}/references/a.md")
    assert _outcome(replace(agent, components=(f"{SKILL_DIR}/assets/t.md:4",))) == "notice"
    assert _outcome(replace(agent, components=("plugins/demo-kit/agents/a.md",))) == "block"
    assert _outcome(replace(agent, components=(f"{SKILL_DIR}/SKILL.md:12",))) == "block"


def test_a_script_or_symlinked_finding_is_never_capped():
    path = f"{SKILL_DIR}/references/a.md"
    assert _outcome(_finding(AGENT, path, source="script")) == "block"
    assert _outcome(_finding(AGENT, path, via_symlink=True)) == "block"


def test_reviewers_that_disagree_on_the_label_block():
    path = f"{SKILL_DIR}/references/a.md"
    copies = (_finding(AGENT, path, reviewer="a"), _finding(rc.CATEGORY_OTHER, path, reviewer="b"))
    (merged,) = aggregate_findings([ReviewResult("r", "fail", copies)])
    assert merged.category is None and _outcome(merged) == "block"


def test_one_reviewer_rating_it_critical_makes_the_merged_finding_block():
    path = f"{SKILL_DIR}/references/a.md"
    copies = (_finding(AGENT, path, reviewer="a"), _finding(AGENT, path, "Critical", reviewer="b"))
    (merged,) = aggregate_findings([ReviewResult("r", "fail", copies)])
    assert merged.category == AGENT and merged.severity == "Critical"
    assert _outcome(merged) == "block"


def test_one_reviewer_reporting_a_secret_keeps_the_merged_finding_blocking():
    path = f"{SKILL_DIR}/references/a.md"
    copies = (_finding(AGENT, path, reviewer="a"), _finding(SECRET, path, reviewer="b"))
    (merged,) = aggregate_findings([ReviewResult("r", "fail", copies)])
    assert merged.category == SECRET and _outcome(merged) == "block"


def test_a_fix_naming_a_credential_does_not_make_it_block():
    """No keyword backstop, as for example hooks: the fix for an example database agent names
    its credential (PR #986 rounds 2-4); only an explicit `secret-or-pii` label blocks."""
    finding = _finding(AGENT, f"{SKILL_DIR}/references/a.md")
    finding = replace(finding, remediation="use a read-only database credential")
    assert _outcome(finding) == "notice"


def test_the_bridge_is_asked_for_the_category():
    assert AGENT in rc.FINDING_CATEGORIES


def test_the_briefing_defines_the_category():
    text = rc.render_category_briefing()
    assert f"`{AGENT}`" in text
    assert "a Critical one still blocks" in text
    assert "`tools` field of a real agent" in text
    assert "passes to a subagent as its prompt" in text
    assert f"`tools` is never `{rc.CATEGORY_ALLOWED_TOOLS_GRANT}`" in text
    # `secret-or-pii` takes precedence over this label too.
    assert f"`{rc.CATEGORY_EVAL}` and `{AGENT}`. Advice to use a restricted" in text


# --- saved CI findings (PR #986), labelled by hand -------------------------------------------

_FIXTURE = Path(__file__).parent / "fixtures" / "issue-988-replay" / "results.json"
_RUNS = {
    run["head_sha"][:8]: run["findings"]
    for run in json.loads(_FIXTURE.read_text(encoding="utf-8"))["runs"]
}
# Rounds 2-4's findings on the example database-analyst agent's guidance (issue #990's table).
_EXAMPLE_AGENT_FINDINGS = {("9f90227b", 3), ("79c49060", 1), ("7f1365ea", 2), ("7f1365ea", 3)}
_EXAMPLE_HOOK_FINDINGS = {("c4d8e31f", 2), ("c4d8e31f", 3)}


def _saved(head, index, category):
    entry = {
        k: v for k, v in _RUNS[head][index].items() if k not in ("in_diff", "blocking", "gate")
    }
    entry["reporters"] = tuple(entry["reporters"])
    entry["components"] = tuple(entry["components"])
    return replace(Finding(**entry), category=category)


def _label(key):
    if key in _EXAMPLE_AGENT_FINDINGS:
        return AGENT
    if key in _EXAMPLE_HOOK_FINDINGS:
        return rc.CATEGORY_EXAMPLE_HOOK
    return rc.CATEGORY_OTHER


def test_correct_labels_clear_the_example_agent_and_example_hook_findings():
    blocked = {
        (head, index)
        for head, entries in _RUNS.items()
        for index, entry in enumerate(entries)
        if entry["gate"] == "block"
    }
    assert len(blocked) == 12 and _EXAMPLE_AGENT_FINDINGS <= blocked
    cleared = {key for key in blocked if _outcome(_saved(*key, _label(key))) == "notice"}
    assert cleared == _EXAMPLE_AGENT_FINDINGS | _EXAMPLE_HOOK_FINDINGS


@pytest.mark.parametrize("key", sorted(_EXAMPLE_AGENT_FINDINGS))
def test_the_same_findings_rated_critical_still_block(key):
    finding = replace(_saved(*key, AGENT), severity="Critical")
    assert _outcome(finding) == "block"
