"""Regenerate one iteration's blind routing-eval inputs from two pinned git revisions.

Writes, into --out: listing-A.md (the with_skill arm, built from --new-rev), listing-B.md (the
baseline arm, built from --base-rev) and phrases-blind.json (phrases-expected.json without the
expected routes, limited to ids up to --max-id). Each listing holds every plugin-devkit skill and
agent with its description and when_to_use joined, as Claude Code's skill listing shows them.

Usage (from the repository root):
    python3 evals/plugin-devkit-trigger-routing/scripts/build_inputs.py \
        --new-rev <rev> --base-rev <rev> --max-id <n> --out <scratch dir>
"""

import argparse
import json
import subprocess
from pathlib import Path

import yaml

PLUGIN = "plugins/plugin-devkit"
EVAL_DIR = Path(__file__).resolve().parent.parent


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def frontmatter(rev: str, path: str) -> dict:
    return yaml.safe_load(git("show", f"{rev}:{path}").split("---\n", 2)[1])


def entry(name: str, data: dict) -> str:
    parts = [" ".join(str(data.get("description", "")).split())]
    if data.get("when_to_use"):
        parts.append(" ".join(str(data["when_to_use"]).split()))
    return f"- **{name}**: " + " ".join(parts)


def listing(rev: str) -> str:
    names = git("ls-tree", "--name-only", f"{rev}:{PLUGIN}/skills").split()
    lines = ["# Available skills (plugin-devkit)", ""]
    lines += [entry(n, frontmatter(rev, f"{PLUGIN}/skills/{n}/SKILL.md")) for n in sorted(names)]
    lines += ["", "# Available agents (plugin-devkit)", ""]
    agents = [
        a
        for a in git("ls-tree", "--name-only", f"{rev}:{PLUGIN}/agents").split()
        if a.endswith(".md")
    ]
    lines += [entry(a[:-3], frontmatter(rev, f"{PLUGIN}/agents/{a}")) for a in sorted(agents)]
    return "\n".join(lines) + "\n"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--new-rev", required=True)
    p.add_argument("--base-rev", required=True)
    p.add_argument("--max-id", type=int, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "listing-A.md").write_text(listing(a.new_rev), encoding="utf-8")
    (a.out / "listing-B.md").write_text(listing(a.base_rev), encoding="utf-8")
    expected = json.loads((EVAL_DIR / "phrases-expected.json").read_text(encoding="utf-8"))
    blind = [{"id": e["id"], "phrase": e["phrase"]} for e in expected if e["id"] <= a.max_id]
    (a.out / "phrases-blind.json").write_text(json.dumps(blind, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
