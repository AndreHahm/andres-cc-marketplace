"""Grade one iteration's routes against phrases-expected.json and write skill-tester grading files.

Reads <iteration>/routes-with_skill.json and <iteration>/routes-baseline.json, and writes one
eval per source skill: eval-N/eval_metadata.json and eval-N/{with_skill,baseline}/grading.json.
The expected phrase ids are 1 to the iteration's max_id under evals.json's reproduce.iterations;
each arm must route exactly those ids, once each. Run skill-tester's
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


def load_routes(path: Path, ids: set[int]) -> dict[int, str]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    got = [r["id"] for r in rows]
    if len(got) != len(set(got)):
        sys.exit(f"{path.name}: a phrase id appears more than once")
    if set(got) != ids:
        missing, extra = sorted(ids - set(got)), sorted(set(got) - ids)
        sys.exit(f"{path.name}: missing ids {missing}, unexpected ids {extra}")
    return {r["id"]: r["route"] for r in rows}


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ws = Path(sys.argv[1])
    pinned = json.loads((EVAL_DIR / "evals.json").read_text(encoding="utf-8"))["reproduce"][
        "iterations"
    ]
    if ws.name not in pinned:
        sys.exit(f"{ws.name} has no entry under reproduce.iterations in evals.json")
    max_id = pinned[ws.name]["max_id"]
    expected = [
        e
        for e in json.loads((EVAL_DIR / "phrases-expected.json").read_text(encoding="utf-8"))
        if e["id"] <= max_id
    ]
    ids = {e["id"] for e in expected}
    routes = {arm: load_routes(ws / name, ids) for arm, name in ARMS.items()}
    skills = sorted({e["source_skill"] for e in expected})
    stale = sorted(
        d.name
        for d in ws.glob("eval-*")
        if not d.name.removeprefix("eval-").isdigit()
        or int(d.name.removeprefix("eval-")) > len(skills)
    )
    if stale:
        sys.exit(f"remove stale eval directories first, or aggregation will count them: {stale}")
    for n, skill in enumerate(skills, 1):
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
