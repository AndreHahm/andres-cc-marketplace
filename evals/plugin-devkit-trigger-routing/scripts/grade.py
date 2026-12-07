"""Grade one iteration's routes against phrases-expected.json and write skill-tester grading files.

Reads <iteration>/routes-with_skill.json and <iteration>/routes-baseline.json, and writes one
eval per source skill: eval-N/eval_metadata.json and eval-N/{with_skill,baseline}/grading.json.
Only the phrase ids present in the routes are graded. Run skill-tester's
aggregate_benchmark.py on the iteration afterwards for benchmark.json.

Usage:
    python3 evals/plugin-devkit-trigger-routing/scripts/grade.py <iteration dir>
"""

import json
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent.parent
ARMS = {"with_skill": "routes-with_skill.json", "baseline": "routes-baseline.json"}


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def claim(e: dict) -> str:
    return f'"{e["phrase"]}" routes to {" or ".join(e["accept"])}'


def main() -> None:
    ws = Path(sys.argv[1])
    routes = {
        arm: {r["id"]: r["route"] for r in json.loads((ws / name).read_text(encoding="utf-8"))}
        for arm, name in ARMS.items()
    }
    ids = set(routes["with_skill"])
    if set(routes["baseline"]) != ids:
        sys.exit("the two arms route different phrase ids")
    expected = [
        e
        for e in json.loads((EVAL_DIR / "phrases-expected.json").read_text(encoding="utf-8"))
        if e["id"] in ids
    ]
    if {e["id"] for e in expected} != ids:
        sys.exit("routes name a phrase id that phrases-expected.json lacks")
    for n, skill in enumerate(sorted({e["source_skill"] for e in expected}), 1):
        own = [e for e in expected if e["source_skill"] == skill]
        write_json(
            ws / f"eval-{n}" / "eval_metadata.json",
            {
                "eval_id": n,
                "name": f"routing: {skill}",
                "skill_path": f"plugins/plugin-devkit/skills/{skill}/SKILL.md",
                "assertions": [
                    {"text": claim(e), "type": "functionality", "target": e["phrase"]} for e in own
                ],
            },
        )
        for arm in ARMS:
            rows = [
                {
                    "text": claim(e),
                    "passed": routes[arm][e["id"]] in e["accept"],
                    "evidence": f"routed to {routes[arm][e['id']]}",
                }
                for e in own
            ]
            passed = sum(1 for r in rows if r["passed"] is True)
            write_json(
                ws / f"eval-{n}" / arm / "grading.json",
                {
                    "eval_id": n,
                    "configuration": arm,
                    "assertions_evaluated": rows,
                    "summary": {
                        "assertions_total": len(rows),
                        "assertions_passed": passed,
                        "pass_rate": round(passed / len(rows), 4),
                    },
                },
            )


if __name__ == "__main__":
    main()
