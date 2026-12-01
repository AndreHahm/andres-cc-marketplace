"""Score the reviewers against the labelled corpus (Phase 4 of #568, issue #586).

Precision and recall come from `reviewer-eval/corpus/`; stability comes from repeated archived runs
of one head. This only measures: it never changes a reviewer prompt, pin or weight.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from scripts.reviewer_eval.corpus import _HEAD_SHA, RESERVED_REVIEWER, CorpusError, load_corpus

OVERALL = RESERVED_REVIEWER
STABILITY_REPEATS = 5
STABILITY_MIN_AGREE = 4


def _is_int(value: object) -> bool:
    """A real integer: `bool` is an `int` subclass and would otherwise pass as line 1 or 0."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _rate(part: int, whole: int) -> float | None:
    return part / whole if whole else None


def score_corpus(cases: list[dict]) -> dict[str, dict]:
    """Precision per reviewer and recall against the corpus's known issues.

    Only a finding labelled `true` is correct. A known issue counts as found by a reviewer when one
    of that reviewer's findings links to it; `overall` counts it found when any reviewer's does.
    """
    known_total = sum(len(case["known_issues"]) for case in cases)
    reported: Counter[str] = Counter()
    correct: Counter[str] = Counter()
    found: dict[str, set[tuple[int, str, str]]] = {OVERALL: set()}
    for case in cases:
        for finding in case["findings"]:
            reviewer = finding["reviewer"]
            for name in (reviewer, OVERALL):
                reported[name] += 1
                correct[name] += finding["label"] == "true"
            if finding["known_issue"] is not None:
                key = (case["pr"], case["head_sha"], finding["known_issue"])
                found.setdefault(reviewer, set()).add(key)
                found[OVERALL].add(key)
    names = sorted(set(reported) - {OVERALL}) + [OVERALL]
    return {
        name: {
            "reported": reported[name],
            "true": correct[name],
            "precision": _rate(correct[name], reported[name]),
            "known_found": len(found.get(name, ())),
            "known_total": known_total,
            "recall": _rate(len(found.get(name, ())), known_total),
        }
        for name in names
    }


def blocking_set(result: dict, reviewer: str) -> frozenset[tuple[str, int | None]]:
    """The (path, line) of every finding `reviewer` reported as blocking in one archived result.

    A merged finding keeps one representative `reviewer` and lists every contributor in `reporters`
    (`aggregate_findings`), so a co-reporter counts as having reported it. The result is untrusted
    CI output, so a missing or mistyped field is a clear `ValueError`.
    """
    if not isinstance(result, dict):
        raise ValueError("archived result: must be a JSON object")
    findings = result.get("findings")
    if not isinstance(findings, list):
        raise ValueError("archived result: findings must be a list")
    blocking = set()
    for finding in findings:
        if not (
            isinstance(finding, dict)
            and isinstance(finding.get("reviewer"), str)
            and isinstance(finding.get("path"), str)
            and isinstance(finding.get("blocking"), bool)
            and "line" in finding
            and (finding["line"] is None or _is_int(finding["line"]))
        ):
            raise ValueError("archived result: a finding has a missing or mistyped field")
        reporters = finding.get("reporters", [])
        if not _is_str_list(reporters):
            raise ValueError("archived result: a finding's reporters must be a list of strings")
        if reviewer in (finding["reviewer"], *reporters) and finding["blocking"]:
            blocking.add((finding["path"], finding["line"]))
    return frozenset(blocking)


def stability(blocking_sets: list[frozenset]) -> dict:
    """How many repeats of one head gave the same blocking set; stable means at least 4 of 5.

    With more than 5 repeats the same 4-in-5 share applies (8 of 10, not 4 of 10). `stable` is None
    until the full number of repeats exists, since fewer say nothing about it.
    """
    agree = max(Counter(blocking_sets).values(), default=0)
    stable = None
    if len(blocking_sets) >= STABILITY_REPEATS:
        stable = agree * STABILITY_REPEATS >= len(blocking_sets) * STABILITY_MIN_AGREE
    return {"repeats": len(blocking_sets), "agree": agree, "stable": stable}


# The recorded pins and the CLI version read from the binary that ran (issue #818), not
# `model`/`cli_version`: those are the reviewers' own report about themselves, which varies
# between runs under the same pins (issue #586) and is not evidence.
_CONTEXT_PROVENANCE = ("base_sha", "configured_model", "pinned_cli_version", "observed_cli_version")


def _review_context(result: dict, provenance: dict) -> dict:
    """What a run's reviewers were given besides the head; runs that differ here are not repeats.

    A field a run does not record reads as None, so a run with it and a run without it differ.
    """
    reviewed = result.get("reviewed_paths")
    context = {field: provenance.get(field) for field in _CONTEXT_PROVENANCE}
    if isinstance(reviewed, list) and _is_str_list(reviewed):
        context["reviewed_paths"] = tuple(sorted(reviewed))
    else:
        context["reviewed_paths"] = None
    return context


def _print_stability(paths: list[str], reviewer: str) -> int:
    sets = []
    head = None
    first_context = None
    seen: dict[Path, str] = {}
    for name in paths:
        try:
            # One sample given twice is not two runs: the same file under any spelling or link.
            resolved = Path(name).resolve()
            if resolved in seen:
                raise ValueError(f"same file as {seen[resolved]}, which is already counted")
            seen[resolved] = name
            result = json.loads(Path(name).read_text(encoding="utf-8"))
            sets.append(blocking_set(result, reviewer))
            # A name no run lists gives an empty blocking set in every run, which would agree.
            roster = result.get("reviewers")
            if not _is_str_list(roster):
                raise ValueError("reviewers must be a list of strings, the run's reviewer roster")
            if reviewer not in roster:
                raise ValueError(
                    f"reviewer {reviewer!r} is not among this run's reviewers {roster}"
                )
            provenance = result.get("provenance")
            run_head = provenance.get("head_sha") if isinstance(provenance, dict) else None
            if not isinstance(run_head, str):
                raise ValueError(
                    "no provenance.head_sha, so it cannot be shown to be a repeat of one head"
                )
            if not _HEAD_SHA.fullmatch(run_head):
                raise ValueError("provenance.head_sha must be 40 lowercase hex characters")
            if head is not None and run_head != head:
                raise ValueError(f"head {run_head} differs from {head}, the head of the first run")
            head = run_head
            # Runs that all lack a pin agree on None, but that says nothing about what ran.
            for pin in ("configured_model", "pinned_cli_version", "observed_cli_version"):
                value = provenance.get(pin)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"no provenance.{pin}, so the run is not under a recorded pin")
            # Likewise for the base and the reviewed paths: runs that all lack them would agree.
            base = provenance.get("base_sha")
            if not isinstance(base, str) or not _HEAD_SHA.fullmatch(base):
                raise ValueError("provenance.base_sha must be 40 lowercase hex characters")
            if not _is_str_list(result.get("reviewed_paths")):
                raise ValueError(
                    "reviewed_paths must be a list of strings, the paths the run reviewed"
                )
            context = _review_context(result, provenance)
            if first_context is None:
                first_context = context
            for field, value in context.items():
                if value != first_context[field]:
                    raise ValueError(f"{field} differs from the first run's, so it is not a repeat")
        except (OSError, ValueError) as exc:
            print(f"{name}: {exc}", file=sys.stderr)
            return 1
    print(json.dumps({"reviewer": reviewer, "head_sha": head, **stability(sets)}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="reviewer_eval.score", description=__doc__)
    parser.add_argument("directory", nargs="?", default="reviewer-eval/corpus")
    parser.add_argument(
        "--stability",
        nargs="+",
        metavar="RESULT",
        help="archived results of repeated runs of one head; scores their agreement instead",
    )
    parser.add_argument("--reviewer", help="the reviewer whose blocking set --stability compares")
    args = parser.parse_args(argv)
    if args.stability:
        if not args.reviewer:
            parser.error("--stability needs --reviewer")
        return _print_stability(args.stability, args.reviewer)
    try:
        cases = load_corpus(Path(args.directory))
    except CorpusError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(json.dumps(score_corpus(cases), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
