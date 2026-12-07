"""A run with an anchor judges and gates model findings only on the lines changed since it (#1052).

`narrow_to_unreviewed` already picked the files by the anchor, but the briefing and the gate still
used the whole PR's changed lines, so a one-line fix re-opened every PR-changed line of its file to
a fresh model review. `anchor_delta_scope` keeps, of each kept file's PR ranges, only the lines that
also changed between the anchor and HEAD. Script findings keep the whole PR delta (R13), and the
first run is unchanged.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.marketplace_ci.__main__ import _ci_review_delta, _diff_scope, main
from scripts.marketplace_ci.review import (
    Finding,
    LineRanges,
    _changed_path_set,
    _subtract_spans,
    anchor_delta_scope,
    compute_changed_line_ranges,
    compute_pr_delta,
    map_unchanged_line,
    narrow_to_unreviewed,
    render_diff_scope,
)

WHOLE = (1, sys.maxsize)


def _git(root, *args):
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def _commit(git_repo, message, **files):
    for rel, content in files.items():
        git_repo.write(rel.replace("__", "/"), content)
    _git(git_repo.root, "add", "-A", "-f")
    _git(git_repo.root, "commit", "-q", "-m", message)
    return _git(git_repo.root, "rev-parse", "HEAD")


def _lines(n, changed=(), text="pr"):
    return "".join(f"{text if i in changed else 'line'} {i}\n" for i in range(1, n + 1))


def _scope(root, base, anchor):
    changed = compute_pr_delta(root, base)
    kept, ranges = anchor_delta_scope(
        root, changed, base, anchor, compute_changed_line_ranges(root, base)
    )
    return sorted(_changed_path_set(kept)), ranges


# --- Span arithmetic -------------------------------------------------------------------------


def test_spans_subtract_inclusively():
    assert _subtract_spans([(1, 10)], [(3, 4), (8, 12)]) == [(1, 2), (5, 7)]
    assert _subtract_spans([WHOLE], [(1, 5)]) == [(6, sys.maxsize)]
    assert _subtract_spans([(2, 3)], [(1, 9)]) == []


def test_an_unchanged_line_maps_through_the_hunks():
    # line 3 replaced by two lines, line 7 deleted, one line inserted after line 9
    hunks = [(3, 1, 3, 2), (7, 1, 7, 0), (9, 0, 9, 1)]
    mapped = [map_unchanged_line(hunks, n) for n in (1, 2, 3, 4, 6, 7, 8, 9, 10)]
    assert mapped == [1, 2, None, 5, 7, None, 8, 9, 11]
    assert map_unchanged_line([(0, 0, 1, 2)], 1) == 3  # inserted at the top


# --- The scope -------------------------------------------------------------------------------


def test_a_one_line_fix_scopes_only_that_line(git_repo):
    # The issue's case: the PR changed many lines of a.md; a later push fixes one of them.
    base = _commit(git_repo, "base", a_md=_lines(40), b_md=_lines(5))
    anchor = _commit(git_repo, "pr 1", a_md=_lines(40, range(5, 31)), b_md=_lines(5, {2}))
    _commit(git_repo, "pr 2", a_md=_lines(40, range(5, 31)).replace("pr 17", "fixed 17"))
    paths, ranges = _scope(git_repo.root, base, anchor)
    assert paths == ["a_md"] and ranges == {"a_md": ((17, 17),)}
    # the whole PR still changed lines 5-30 of a.md, and b.md
    whole_pr = compute_changed_line_ranges(git_repo.root, base)
    assert whole_pr is not None and whole_pr["a_md"] == ((5, 30),)


def test_base_changes_a_rebase_brings_into_the_file_judge_every_pr_line(git_repo):
    root = git_repo.root
    _commit(git_repo, "base", a_md=_lines(30))
    _git(root, "checkout", "-q", "-b", "pr")
    anchor = _commit(git_repo, "pr 1", a_md=_lines(30, {20, 21}))
    _git(root, "checkout", "-q", "-")
    new_base = _commit(git_repo, "main moves", a_md=_lines(30, {2}, "main"))
    _git(root, "checkout", "-q", "pr")
    _git(root, "rebase", "-q", new_base)
    _commit(git_repo, "pr 2", a_md=_lines(30, {20, 21, 25}).replace("line 2\n", "main 2\n"))
    paths, ranges = _scope(root, new_base, anchor)
    # line 2 changed since the anchor too: not a clean edit of the PR's own lines, so the
    # file is judged as before issue #1052
    assert paths == ["a_md"] and ranges == {"a_md": ((20, 21), (25, 25))}


def test_undoing_a_pr_change_since_the_anchor_judges_every_pr_line(git_repo):
    # Security review M1: line 3 goes back to the base text, which is not a clean edit, so every
    # PR line of the file is judged, as before issue #1052.
    base = _commit(git_repo, "base", a_md=_lines(10))
    anchor = _commit(git_repo, "pr 1", a_md=_lines(10, {3, 8}))
    _commit(git_repo, "pr 2", a_md=_lines(10, {8}))
    paths, ranges = _scope(git_repo.root, base, anchor)
    assert paths == ["a_md"] and ranges == {"a_md": ((8, 8),)}


def test_removing_a_line_judges_every_pr_line(git_repo):
    base = _commit(git_repo, "base", a_md=_lines(10))
    guarded = _lines(10, {9}).replace("line 4\n", "line 4\nguard\n")
    anchor = _commit(git_repo, "pr 1", a_md=guarded)
    _commit(git_repo, "pr 2", a_md=_lines(10, {9}))
    paths, ranges = _scope(git_repo.root, base, anchor)
    # a removal is not a clean edit: every PR line of the file, as before issue #1052
    assert paths == ["a_md"] and ranges == {"a_md": ((9, 9),)}


def test_removing_a_base_line_next_to_judged_pr_lines_judges_every_pr_line(git_repo):
    # Security review, second pass, C1: G (a base guard) is deleted next to the PR's judged D.
    base = _commit(git_repo, "base", a_md="G\nz\n")
    anchor = _commit(git_repo, "pr 1", a_md="G\nD\nz\n")
    _commit(git_repo, "pr 2", a_md="D\nz\n")
    paths, ranges = _scope(git_repo.root, base, anchor)
    assert paths == ["a_md"] and ranges == {"a_md": ((1, 1),)}


def test_an_older_base_line_re_added_after_a_rebase_is_judged(git_repo):
    # Security review C3: the anchor's branch was cut from a base that still had X; current main
    # removed it, and the rebased PR adds it back. X is unchanged since the anchor, but the
    # anchor's run never judged it (it was base content there), so it is in scope now.
    root = git_repo.root
    old_main = _commit(git_repo, "old main", a_md=_lines(10).replace("line 6\n", "X\n"))
    _git(root, "checkout", "-q", "-b", "pr")
    anchor = _commit(git_repo, "pr 1", a_md=_lines(10, {2}).replace("line 6\n", "X\n"))
    _git(root, "checkout", "-q", "-")
    new_main = _commit(git_repo, "main drops X", a_md=_lines(10))
    _git(root, "checkout", "-q", "pr")
    _git(root, "reset", "-q", "--hard", new_main)
    rebased = _lines(10, {2}).replace("line 6\n", "X\n").replace("pr 2\n", "fix 2\n")
    _commit(git_repo, "pr rebased", a_md=rebased)
    paths, ranges = _scope(root, new_main, anchor)
    assert old_main != new_main
    # a clean edit of line 2, so the file is narrowed; X (6) was never judged and stays
    assert paths == ["a_md"] and ranges == {"a_md": ((2, 2), (6, 6))}


def test_a_line_either_side_of_an_anchor_removal_that_a_rebase_keeps_is_judged(git_repo):
    # Third security pass, M1: the anchor removed D after base line L, so L was only the removal's
    # neighbour then, never a line the anchor's pull request added. Main later changed L; the
    # rebased PR keeps the old L, so it is a PR line now, unchanged since the anchor, and judged.
    root = git_repo.root
    b0 = _commit(git_repo, "b0", a_md="a\nL\nD\nz\n")
    _git(root, "checkout", "-q", "-b", "pr")
    anchor = _commit(git_repo, "pr 1", a_md="a\nL\nz\nown\n")
    _git(root, "checkout", "-q", "-")
    b1 = _commit(git_repo, "main fixes L", a_md="a\nL2\nD\nz\n")
    _git(root, "checkout", "-q", "pr")
    _git(root, "reset", "-q", "--hard", b1)
    _commit(git_repo, "pr rebased", a_md="a\nL\nz\nown2\n")
    paths, ranges = _scope(root, b1, anchor)
    assert b0 != b1 and paths == ["a_md"]
    assert ranges is not None and any(s <= 2 <= e for s, e in ranges["a_md"])


def test_a_file_is_narrowed_only_when_the_pr_head_agrees(git_repo):
    # Third security pass, C1: the anchor copies main's line L; the next push removes it again
    # and edits its own Y. On the merge ref main still has L, so only Y changed: a clean edit
    # there. On the PR head, where compute-scope's carry decides, the removal is not clean, so
    # the carry releases its finding; the gate must then judge the file in full too.
    root = git_repo.root
    b0 = _commit(git_repo, "b0", a_md="a\nb\nc\nd\ne\n")
    _git(root, "branch", "-q", "pr")
    b1 = _commit(git_repo, "main adds L", a_md="a\nL\nb\nc\nd\ne\n")
    _git(root, "checkout", "-q", "pr")
    anchor = _commit(git_repo, "pr 1", a_md="a\nL\nb\nc\nZ\nY\nd\ne\n")
    _commit(git_repo, "pr 2", a_md="a\nb\nc\nZ\nY2\nd\ne\n")
    _git(root, "checkout", "-q", "-B", "merge-ref", b1)
    _git(root, "merge", "-q", "--no-ff", "-m", "merge", "pr")
    assert _git(root, "show", "HEAD:a_md") == "a\nL\nb\nc\nZ\nY2\nd\ne"
    changed = compute_pr_delta(root, b1)
    pr_ranges = compute_changed_line_ranges(root, b1)
    assert pr_ranges is not None and b0 != b1
    # alone, the merge ref's view narrows a.md to Y2 (line 6)
    _kept, merge_only = anchor_delta_scope(root, changed, b1, anchor, pr_ranges)
    assert merge_only == {"a_md": ((6, 6),)}
    # with the PR head's view, every PR line of a.md is judged
    _kept, both = anchor_delta_scope(
        root, changed, b1, anchor, pr_ranges, pr_head="HEAD^2", pr_base=b1
    )
    assert both == {"a_md": pr_ranges["a_md"]} and pr_ranges["a_md"] == ((5, 6),)
    # a PR head without the carry's base cannot be checked: the whole PR (fifth pass, m2)
    assert anchor_delta_scope(root, changed, b1, anchor, pr_ranges, pr_head="HEAD^2")[1] is None


def test_a_file_a_branch_update_changed_stays_in_the_gate(git_repo):
    # Fourth security pass, M1: "Update branch" merges a base change into f, far from the PR's
    # line 10. Against the event's base (still the old main) f changed since the anchor, so the
    # carry releases its finding; against the merge ref's first parent nothing of the PR changed,
    # so the merge ref alone drops f. f must stay in the gate with its PR lines.
    root = git_repo.root
    b0 = _commit(git_repo, "b0", f_md=_lines(30))
    _git(root, "branch", "-q", "pr")
    b1 = _commit(git_repo, "main edits line 25", f_md=_lines(30, {25}, "main"))
    _git(root, "checkout", "-q", "pr")
    anchor = _commit(git_repo, "pr 1", f_md=_lines(30, {10}))
    _git(root, "merge", "-q", "--no-ff", "-m", "update branch", b1)
    _git(root, "checkout", "-q", "-B", "merge-ref", b1)
    _git(root, "merge", "-q", "--no-ff", "-m", "merge", "pr")
    changed = compute_pr_delta(root, b1)
    pr_ranges = compute_changed_line_ranges(root, b1)
    assert pr_ranges is not None and pr_ranges["f_md"] == ((10, 10),)
    kept, ranges = anchor_delta_scope(
        root, changed, b1, anchor, pr_ranges, pr_head="HEAD^2", pr_base=b1
    )
    assert kept == () and ranges == {}  # both frames on the merge parent
    kept, ranges = anchor_delta_scope(
        root, changed, b1, anchor, pr_ranges, pr_head="HEAD^2", pr_base=b0
    )
    assert sorted(_changed_path_set(kept)) == ["f_md"] and ranges == {"f_md": ((10, 10),)}


def test_a_file_a_branch_update_changed_is_dispatched_again(git_repo):
    # Pre-#1052 residual: the carry (PR head against the event's base) releases f's finding
    # after a branch update, while the merge ref alone left f out of the reviewer dispatch, so
    # nobody judged f again. The dispatch keeps a path either frame counts as changed.
    root = git_repo.root
    b0 = _commit(git_repo, "b0", f_md=_lines(30))
    _git(root, "branch", "-q", "pr")
    b1 = _commit(git_repo, "main edits line 25", f_md=_lines(30, {25}, "main"))
    _git(root, "checkout", "-q", "pr")
    anchor = _commit(git_repo, "pr 1", f_md=_lines(30, {10}))
    _git(root, "merge", "-q", "--no-ff", "-m", "update branch", b1)
    _git(root, "checkout", "-q", "-B", "merge-ref", b1)
    _git(root, "merge", "-q", "--no-ff", "-m", "merge", "pr")
    changed = compute_pr_delta(root, b1)

    def delta(pr_base, pr_head="HEAD^2"):
        args = argparse.Namespace(
            ci_delta=True, review_exclusions="codex", anchor_sha=anchor, pr_base_sha=pr_base
        )
        return sorted(_changed_path_set(_ci_review_delta(args, root, changed, b1, pr_head)))

    assert delta("") == []  # the merge ref alone drops f
    assert delta(b1) == []  # both frames on the merge parent
    assert delta(b0) == ["f_md"]
    assert delta(b0, pr_head=None) == []  # not a merge ref: one frame


def test_a_file_added_since_the_anchor_is_scoped_in_full(git_repo):
    base = _commit(git_repo, "base", a_md=_lines(3))
    anchor = _commit(git_repo, "pr 1", a_md=_lines(3, {1}))
    _commit(git_repo, "pr 2", n_md=_lines(4))
    paths, ranges = _scope(git_repo.root, base, anchor)
    whole_pr = compute_changed_line_ranges(git_repo.root, base)
    assert whole_pr is not None and WHOLE in whole_pr["n_md"]
    assert paths == ["n_md"] and ranges == {"n_md": whole_pr["n_md"]}


@pytest.mark.skipif(
    sys.platform == "win32", reason="':' and '*' are not valid in Windows file names"
)
def test_a_file_named_like_pathspec_magic_is_matched_literally(git_repo):
    # PR #1054 round 3 (Claude security pass): unhardened, `:(exclude)*` excludes every file, so
    # the PR-side patch is empty at both heads and the file edited since the anchor was dropped.
    name = ":(exclude)*"
    base = _commit(git_repo, "base", a_md=_lines(3))
    git_repo.write(name, _lines(3))
    anchor = _commit(git_repo, "pr 1")
    git_repo.write(name, _lines(3, {2}))
    _commit(git_repo, "pr 2")
    changed = compute_pr_delta(git_repo.root, base)
    assert [cp.new_path for cp in narrow_to_unreviewed(git_repo.root, changed, base, anchor)] == [
        name
    ]


def test_scope_fails_closed(git_repo, monkeypatch):
    base = _commit(git_repo, "base", a_md=_lines(3))
    anchor = _commit(git_repo, "pr 1", a_md=_lines(3, {1}))
    _commit(git_repo, "pr 2", a_md=_lines(3, {1, 2}))
    root = git_repo.root
    changed = compute_pr_delta(root, base)
    ranges = compute_changed_line_ranges(root, base)
    # no PR ranges, or an anchor this checkout cannot resolve: nothing narrower is claimed
    assert anchor_delta_scope(root, changed, base, anchor, None)[1] is None
    assert anchor_delta_scope(root, changed, base, "1" * 40, ranges) == ((), None)
    # the anchor diff cannot be computed
    from scripts.marketplace_ci import review as review_module

    real = review_module.compute_changed_line_ranges

    def no_anchor_diff(repo, base_sha, *, revs=None, paths=(), hunks=None):
        return None if revs else real(repo, base_sha)

    monkeypatch.setattr(review_module, "compute_changed_line_ranges", no_anchor_diff)
    assert anchor_delta_scope(root, changed, base, anchor, ranges)[1] is None


# --- Briefing --------------------------------------------------------------------------------


def test_the_briefing_says_the_lines_are_the_ones_changed_since_the_last_review():
    ranges: LineRanges = {"a.md": ((17, 17),), "b.md": ()}
    text = render_diff_scope(["a.md", "b.md"], ranges, ["a.md", "b.md"], since_anchor=True)
    assert "only the lines listed below are to be judged" in text
    assert "a.md: lines 17" in text
    assert "b.md: nothing left to judge since the last review (context only)" in text
    first = render_diff_scope(["a.md"], {"a.md": ((17, 17),)}, ["a.md"])
    assert "This pull request changed only the lines listed below" in first
    assert "since that review" not in first


# --- Gate ------------------------------------------------------------------------------------


def _finding(line, source="model"):
    return Finding(
        reviewer="skill-reviewer",
        severity="Major",
        rule="R6",
        path="a_md",
        evidence="e",
        remediation="r",
        line=line,
        reporters=("skill-reviewer",),
        source=source,
    )


def test_the_gate_narrows_model_findings_only(git_repo):
    base = _commit(git_repo, "base", a_md=_lines(40))
    anchor = _commit(git_repo, "pr 1", a_md=_lines(40, range(5, 31)))
    _commit(git_repo, "pr 2", a_md=_lines(40, range(5, 31)).replace("pr 17", "fixed 17"))
    root = git_repo.root
    changed = compute_pr_delta(root, base)
    pr_ranges = compute_changed_line_ranges(root, base)
    kept, ranges = anchor_delta_scope(root, changed, base, anchor, pr_ranges)
    old, new, script_old = _finding(6), _finding(17), _finding(6, "script")
    findings = [old, new, script_old]
    blocking, in_diff, scoped = _diff_scope(
        findings,
        root,
        base,
        _changed_path_set(changed),
        (pr_ranges,),
        model_scope=(_changed_path_set(kept), ranges),
    )
    assert scoped and blocking == {new, script_old} and in_diff == {new, script_old}
    # the first run (no anchor): every PR-changed line, as before
    blocking, _, _ = _diff_scope(findings, root, base, _changed_path_set(changed), (pr_ranges,))
    assert blocking == {old, new, script_old}


# --- run-codex-review ------------------------------------------------------------------------

CHANGED = "plugins/demo-kit/commands/a.md"
AGENTS = Path(__file__).resolve().parents[2] / ".codex" / "agents"


def _envelope(reviewer, line):
    findings = [
        {
            "id": "C1",
            "severity": "major",
            "axis": "R6",
            "location": f"{CHANGED}:{line}",
            "evidence": "e",
            "finding": "f",
            "fix": "m",
            "confidence": "high",
        }
    ]
    return json.dumps(
        {
            "contract_version": "1",
            "dispatch": {
                "id": "test-dispatch",
                "reviewer": reviewer,
                "backend": "codex",
                "target_paths": [CHANGED],
            },
            "provenance": {
                "provider": "openai",
                "model": "test-model",
                "cli_version": "9.9.9",
                "execution_profile": "read-only",
            },
            "findings": findings,
            "verdict": "reject",
            "inspection_limits": [],
        }
    ).encode()


def _doc(changed=()):
    return "".join(f"{'edited' if i in changed else 'text'} {i}\n" for i in range(1, 41))


def _run_review(monkeypatch, git_repo, tmp_path, *, anchored, line):
    for toml in AGENTS.glob("*.toml"):
        git_repo.write(f".codex/agents/{toml.name}", 'developer_instructions = """\ncheck\n"""\n')
    files = {"base": _doc(), "pr 1": _doc(range(10, 31))}
    base = _commit(git_repo, "base", **{CHANGED.replace("/", "__"): files["base"]})
    anchor = _commit(git_repo, "pr 1", **{CHANGED.replace("/", "__"): files["pr 1"]})
    fixed = files["pr 1"].replace("edited 20\n", "fix 20\n")
    _commit(git_repo, "pr 2", **{CHANGED.replace("/", "__"): fixed})
    briefings: list[str] = []
    real_run = subprocess.run

    def fake_run(argv, **kw):
        if argv[0] == "node":
            name = argv[argv.index("--reviewer-type") + 1]
            text = Path(argv[argv.index("--instruction-file") + 1]).read_text(encoding="utf-8")
            briefings.append(text)
            return subprocess.CompletedProcess(argv, 0, stdout=_envelope(name, line), stderr=b"")
        return real_run(argv, **kw)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.chdir(git_repo.root)
    out = tmp_path / "result.json"
    argv = ["run-codex-review", "--base-sha", base, "--output", str(out)]
    if anchored:
        argv += ["--ci-delta", "--anchor-sha", anchor]
    rc = main(argv)
    return rc, json.loads(out.read_text(encoding="utf-8")), briefings


def test_run_codex_review_does_not_block_on_an_earlier_reviewed_line(
    monkeypatch, git_repo, tmp_path
):
    rc, payload, briefings = _run_review(monkeypatch, git_repo, tmp_path, anchored=True, line=15)
    assert payload["anchor_scoped"] is True
    finding = next(f for f in payload["findings"] if f["source"] == "model")
    assert finding["in_diff"] is False and finding["blocking"] is False and rc == 0
    scoped = [b for b in briefings if "[diff scope]" in b]
    assert scoped and all(f"{CHANGED}: lines 20\n" in b for b in scoped)
    assert all("only the lines listed below are to be judged" in b for b in scoped)


def test_run_codex_review_blocks_on_a_line_changed_since_the_anchor(
    monkeypatch, git_repo, tmp_path
):
    rc, payload, _ = _run_review(monkeypatch, git_repo, tmp_path, anchored=True, line=20)
    finding = next(f for f in payload["findings"] if f["source"] == "model")
    assert finding["blocking"] is True and rc == 1


def test_run_codex_review_without_an_anchor_still_gates_every_pr_line(
    monkeypatch, git_repo, tmp_path
):
    rc, payload, _ = _run_review(monkeypatch, git_repo, tmp_path, anchored=False, line=15)
    assert payload["anchor_scoped"] is False
    finding = next(f for f in payload["findings"] if f["source"] == "model")
    assert finding["blocking"] is True and rc == 1
