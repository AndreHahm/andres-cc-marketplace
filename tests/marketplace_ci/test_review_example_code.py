"""Findings in example code never block a merge, except secret or PII leaks (issue #1041): a line
inside a fenced block of a skill's reference, asset or template Markdown, or any file under its
`examples/`, read from the checkout by `mark_example_code`."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.marketplace_ci import review_contract as rc
from scripts.marketplace_ci.review import (
    Finding,
    ReviewResult,
    aggregate_findings,
    fenced_lines,
    gate_decision,
    mark_example_code,
)

SKILL_DIR = "plugins/demo-kit/skills/x"
REFERENCE = f"{SKILL_DIR}/references/advanced-patterns.md"
# Line numbers: 1 heading, 3 prose, 5 fence, 6-7 code, 8 fence, 10 prose.
REFERENCE_TEXT = (
    "# Patterns\n"
    "\n"
    "This hook is read-only.\n"
    "\n"
    "```bash\n"
    "#!/bin/bash\n"
    'grep -q DROP "$1" && exit 2\n'
    "```\n"
    "\n"
    "Agents must copy this hook as written.\n"
)
PROSE_LINE, CODE_LINE = 3, 7


def _finding(path, line=CODE_LINE, severity="Critical", **extra):
    return Finding(
        reviewer=extra.pop("reviewer", "security-reviewer"),
        severity=severity,
        rule=extra.pop("rule", "security-guidance"),
        path=path,
        evidence=extra.pop("evidence", "the keyword filter misses lowercase drop"),
        remediation=extra.pop("remediation", "match case-insensitively"),
        line=line,
        **extra,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    doc = tmp_path / REFERENCE
    doc.parent.mkdir(parents=True)
    doc.write_text(REFERENCE_TEXT, encoding="utf-8")
    return tmp_path


def _mark(root, *findings):
    (result,) = mark_example_code([ReviewResult("r", "fail", tuple(findings))], root)
    return result.findings


def _outcome(finding):
    return gate_decision(finding, in_diff=True).outcome


# --- fenced_lines --------------------------------------------------------------------------


def test_fenced_lines_marks_only_the_content_lines():
    flags = fenced_lines(REFERENCE_TEXT)
    assert flags is not None
    assert [i + 1 for i, f in enumerate(flags) if f] == [6, 7]


def test_an_unclosed_fence_counts_as_prose():
    assert fenced_lines("# X\n```\nprose\nmore prose\n") == [False] * 4


def test_a_backtick_info_string_with_a_backtick_makes_the_text_unknown():
    """Inline code is no fence, and a fence-like line this parser does not open fails closed."""
    assert fenced_lines("```x``` is inline code\nprose\n```\ncode\n```\n") is None


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_a_closing_fence_needs_the_same_character_and_length(fence):
    other = "~~~" if fence == "```" else "```"
    text = f"{fence}{fence[0]}\ncode\n{other}\n{fence}\nstill code\n{fence}{fence[0]}\n"
    assert fenced_lines(text) == [False, True, True, True, True, False]


def test_a_fence_line_with_text_after_it_does_not_close_the_block():
    assert fenced_lines("```\ncode\n``` text\n```\n") == [False, True, True, False]


@pytest.mark.parametrize(
    "text",
    [
        "    ```\ncode\n    ```\n",
        "> ```\n> code\n> ```\n",
        "- ```bash\n  code\n  ```\n",
        # PR #1044 review (Codex connector): the list item's fence is not recognized, and its
        # indented closing fence used to open a block that turned the prose after it into code.
        "4. ```bash\n   code\n   ```\nprose\n```\ncode\n```\n",
    ],
)
def test_a_fence_this_parser_cannot_place_makes_the_text_unknown(text):
    assert fenced_lines(text) is None


def test_a_fence_like_line_inside_a_block_is_content():
    assert fenced_lines("````\n```\n    ```\n> ```\n````\n") == [False, True, True, True, False]


def test_a_list_item_fence_in_a_real_reference_is_unknown():
    """The document the PR #1044 review cited: line 65 is a list item's fence."""
    path = Path(__file__).parents[2] / (
        "plugins/git-kit/skills/handling-review-findings/references/fix-self-review.md"
    )
    assert fenced_lines(path.read_text(encoding="utf-8")) is None


@pytest.mark.parametrize("text", ["\ufeff```\nx\n```\n", "```\nx\r```\n", "```\nx\u2028\n```\n"])
def test_a_bom_or_foreign_line_break_is_unknown(text):
    assert fenced_lines(text) is None


def test_crlf_lines_are_read_like_lf():
    assert fenced_lines("prose\r\n```\r\ncode\r\n```\r\n") == [False, False, True, False]


# --- mark_example_code ---------------------------------------------------------------------


def test_a_line_inside_a_fence_is_example_code(repo):
    (marked,) = _mark(repo, _finding(REFERENCE))
    assert marked.in_example_code
    assert _outcome(marked) == "notice"


@pytest.mark.parametrize("line", [5, 8])
def test_a_fence_line_keeps_the_normal_gate(repo, line):
    """Security review M1: a line one off from the prose next to a block lands on a fence."""
    (marked,) = _mark(repo, _finding(REFERENCE, line=line))
    assert not marked.in_example_code
    assert _outcome(marked) == "block"


def test_a_prose_line_keeps_the_normal_gate(repo):
    (marked,) = _mark(repo, _finding(REFERENCE, line=PROSE_LINE))
    assert not marked.in_example_code
    assert _outcome(marked) == "block"


@pytest.mark.parametrize(
    "path",
    [
        f"{SKILL_DIR}/examples/validate-bash.sh",
        f"{SKILL_DIR}/examples/workflows/monorepo-ci.yml",
        ".claude/skills/x/examples/hooks/hooks.json",
        ".agents/skills/x/examples/notes.md",
    ],
)
def test_any_file_under_examples_counts_whole(repo, path):
    (marked,) = _mark(repo, _finding(path, line=None))
    assert marked.in_example_code


@pytest.mark.parametrize(
    "path",
    [
        f"{SKILL_DIR}/SKILL.md",
        f"{SKILL_DIR}/scripts/check.sh",
        f"{SKILL_DIR}/hooks/hooks.json",
        f"{SKILL_DIR}/references/example.sh",  # not Markdown
        "plugins/demo-kit/agents/a.md",
        "plugins/demo-kit/commands/c.md",
        "plugins/demo-kit/hooks/hooks.json",
        "scripts/marketplace_ci/review.py",
        f"{SKILL_DIR}/references/../examples\\x.sh",  # backslash: not a plain path
    ],
)
def test_other_paths_are_not_example_code(repo, path):
    (marked,) = _mark(repo, _finding(path))
    assert not marked.in_example_code


def test_mirrors_and_exports_of_a_reference_are_read(repo):
    for root in (".claude", ".agents"):
        mirror = repo / root / "skills/x/references/advanced-patterns.md"
        mirror.parent.mkdir(parents=True)
        mirror.write_text(REFERENCE_TEXT, encoding="utf-8")
        (marked,) = _mark(repo, _finding(f"{root}/skills/x/references/advanced-patterns.md"))
        assert marked.in_example_code


@pytest.mark.parametrize("sub", ["assets", "templates"])
def test_asset_and_template_markdown_are_read(repo, sub):
    doc = repo / SKILL_DIR / sub / "t.md"
    doc.parent.mkdir(parents=True)
    doc.write_text(REFERENCE_TEXT, encoding="utf-8")
    (marked,) = _mark(repo, _finding(f"{SKILL_DIR}/{sub}/t.md"))
    assert marked.in_example_code


def test_unknown_lines_and_files_fail_closed(repo):
    findings = _mark(
        repo,
        _finding(REFERENCE, line=None),
        _finding(REFERENCE, line=0),
        _finding(REFERENCE, line=99),
        _finding(f"{SKILL_DIR}/references/missing.md"),
    )
    assert not any(f.in_example_code for f in findings)


def test_an_oversized_or_undecodable_file_fails_closed(repo):
    big = repo / SKILL_DIR / "references/big.md"
    big.write_text("```\n" + "x\n" * (1 << 20) + "```\n", encoding="utf-8")
    bad = repo / SKILL_DIR / "references/bad.md"
    bad.write_bytes(b"```\n\xff\n```\n")
    findings = _mark(
        repo,
        _finding(f"{SKILL_DIR}/references/big.md", line=2),
        _finding(f"{SKILL_DIR}/references/bad.md", line=2),
    )
    assert not any(f.in_example_code for f in findings)


def test_every_component_must_be_example_code(repo):
    inside = f"{REFERENCE}:{CODE_LINE - 1}"
    (marked,) = _mark(repo, _finding(REFERENCE, components=(inside,)))
    assert marked.in_example_code
    for component in (f"{REFERENCE}:{PROSE_LINE}", REFERENCE, f"{SKILL_DIR}/SKILL.md:4"):
        (mixed,) = _mark(repo, _finding(REFERENCE, components=(inside, component)))
        assert not mixed.in_example_code
        assert _outcome(mixed) == "block"


def test_a_symlinked_citation_is_never_example_code(repo):
    (marked,) = _mark(repo, _finding(REFERENCE, via_symlink=True))
    assert not marked.in_example_code


# --- the gate ------------------------------------------------------------------------------


@pytest.mark.parametrize("severity", ["Critical", "Major"])
def test_example_code_is_a_notice_at_any_severity(repo, severity):
    (marked,) = _mark(repo, _finding(REFERENCE, severity=severity))
    assert _outcome(marked) == "notice"


@pytest.mark.parametrize("category", [None, rc.CATEGORY_EXAMPLE_AGENT, rc.CATEGORY_OTHER])
def test_any_label_but_secret_is_capped(repo, category):
    (marked,) = _mark(repo, _finding(REFERENCE, category=category))
    assert _outcome(marked) == "notice"


def test_a_secret_or_pii_label_keeps_blocking(repo):
    (marked,) = _mark(repo, _finding(REFERENCE, category=rc.CATEGORY_SENSITIVE_DATA))
    assert marked.in_example_code
    assert _outcome(marked) == "block"


@pytest.mark.parametrize(
    "field, text",
    [
        ("evidence", "the audit log writes full command lines, which can hold passwords"),
        ("remediation", "never log the API key"),
        ("rule", "credential-exposure"),
        ("claim", "leaks personal data to the log"),
        # Security review M2: phrasings the first keyword list missed.
        ("evidence", "real email address and phone number in sample output"),
        # CI parity review: a bare "email" or "phone" names personal data too.
        ("evidence", "the example prints the user's email"),
        ("claim", "logs each caller's phone"),
        ("evidence", "the AWS access key is hardcoded"),
        ("remediation", "do not print the session ID or the connection string"),
        ("evidence", "the SSH key is committed"),
        ("evidence", "the JWT is logged"),
        ("evidence", "sends the user's date of birth"),
        # PR #1044 review (Claude delta review, security): more phrasings.
        ("evidence", "the example hardcodes a passphrase"),
        ("evidence", "logs the card number"),
        ("claim", "prints the Authorization header"),
        ("evidence", "the OAuth client is embedded"),
        ("evidence", "stores the passport scan"),
        ("evidence", "records each visitor's IP address"),
        ("remediation", "never write the encryption key to disk"),
        ("evidence", "collects a national ID"),
    ],
)
def test_a_leak_named_in_the_text_keeps_blocking(repo, field, text):
    (marked,) = _mark(repo, _finding(REFERENCE, **{field: text}))
    assert marked.in_example_code
    assert _outcome(marked) == "block"


def test_a_script_finding_is_not_capped(repo):
    (marked,) = _mark(repo, _finding(REFERENCE, source="script", rule="R18"))
    assert marked.in_example_code
    assert _outcome(marked) == "block"


def test_off_a_changed_line_it_is_a_notice_anyway(repo):
    (marked,) = _mark(repo, _finding(REFERENCE, line=PROSE_LINE))
    assert gate_decision(marked, in_diff=False).outcome == "notice"


# --- merging -------------------------------------------------------------------------------


def test_a_merged_finding_is_example_code_only_when_every_copy_is(repo):
    inside, prose = _mark(
        repo,
        _finding(REFERENCE, reviewer="a"),
        _finding(REFERENCE, reviewer="b", components=(f"{REFERENCE}:{PROSE_LINE}",)),
    )
    (merged,) = aggregate_findings(
        [ReviewResult("a", "fail", (inside,)), ReviewResult("b", "fail", (prose,))]
    )
    assert not merged.in_example_code
    assert _outcome(merged) == "block"


def test_a_copy_naming_a_leak_keeps_the_merged_finding_blocking(repo):
    plain, leak = _mark(
        repo,
        _finding(REFERENCE, reviewer="a"),
        _finding(REFERENCE, reviewer="b", evidence="writes the token to the log"),
    )
    (merged,) = aggregate_findings(
        [ReviewResult("a", "fail", (plain,)), ReviewResult("b", "fail", (leak,))]
    )
    assert merged.in_example_code
    assert _outcome(merged) == "block"


def test_copies_all_in_example_code_stay_a_notice(repo):
    a, b = _mark(repo, _finding(REFERENCE, reviewer="a"), _finding(REFERENCE, reviewer="b"))
    (merged,) = aggregate_findings(
        [ReviewResult("a", "fail", (a,)), ReviewResult("b", "fail", (b,))]
    )
    assert merged.in_example_code
    assert _outcome(merged) == "notice"


def test_a_minor_copy_naming_a_leak_keeps_a_major_merged_finding_blocking(repo):
    """Security review m3: the kept copy is the Major one, whose own text names no leak; the Minor
    copy's text does, and the merged finding still blocks."""
    leak, plain = _mark(
        repo,
        _finding(REFERENCE, reviewer="a", severity="Minor", evidence="hardcoded password"),
        _finding(REFERENCE, reviewer="b", severity="Major"),
    )
    (merged,) = aggregate_findings(
        [ReviewResult("a", "fail", (leak,)), ReviewResult("b", "fail", (plain,))]
    )
    assert merged.severity == "Major"
    assert merged.leak_mentioned
    assert _outcome(merged) == "block"


def test_a_merged_finding_spelled_two_ways_is_checked_on_every_spelling(repo):
    """PR #1044 review (Claude delta review, security, Minor): copies merge only on the same
    normalized path and line, and each copy's own spelling was marked, so the merged finding is
    example code only when every spelling is."""
    plain, dotted = _mark(
        repo, _finding(REFERENCE, reviewer="a"), _finding(f"./{REFERENCE}", reviewer="b")
    )
    assert plain.in_example_code and dotted.in_example_code
    (merged,) = aggregate_findings(
        [ReviewResult("a", "fail", (plain,)), ReviewResult("b", "fail", (dotted,))]
    )
    assert merged.in_example_code
    assert merged.path == REFERENCE
    assert f"./{REFERENCE}:{CODE_LINE}" in merged.components
    assert _outcome(merged) == "notice"
    prose, dotted = _mark(
        repo,
        _finding(REFERENCE, reviewer="a", components=(f"{REFERENCE}:{PROSE_LINE}",)),
        _finding(f"./{REFERENCE}", reviewer="b"),
    )
    (merged,) = aggregate_findings(
        [ReviewResult("a", "fail", (prose,)), ReviewResult("b", "fail", (dotted,))]
    )
    assert not merged.in_example_code
    assert _outcome(merged) == "block"
