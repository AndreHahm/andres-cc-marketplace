#!/usr/bin/env python3
"""Remap build-handoff-writer report SHAs after a rebase/squash merge.

A PR merged via GitHub's rebase-merge or squash-merge rewrites every commit
hash. build-handoff-writer reports under .claude/output/ record the
pre-merge SHAs, which then silently point at commits unreachable from the
default branch. This script replaces each old SHA with its new one, using
GitHub's own record of the merge rather than guessing from content:

- Rebase merge: GitHub replays the PR's N commits in order and the PR's
  mergeCommit is the last of them, so the N first-parent commits ending at
  mergeCommit pair with the PR's commits by position. Every subject must line
  up; otherwise nothing is remapped.
- Squash merge: mergeCommit is the one squash commit, titled "<PR title>
  (#<PR number>)" by GitHub's default, and every old SHA maps to it.

Anything else is reported, never guessed.

This repository's own convention only - a no-op if .claude/output/ doesn't
exist (e.g. run against a repo that doesn't use build-handoff-writer).
"""

from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import typing
from pathlib import Path

SHA_TOKEN_RE = re.compile(r"`([0-9a-f]{7,40})`")
PR_RE = re.compile(r"[1-9][0-9]{0,9}")
BRANCH_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,254}")
OID_RE = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
# Length of a messageHeadline GitHub has cut, "…" included (measured on PRs #1005 and #1029).
TRUNCATED_HEADLINE_LEN = 70


def run(*args: str, cwd: str) -> tuple[int, str, str]:
    # Every caller passes a literal git or gh subcommand, and main() validates the variable parts
    # (PR number, branch name, commit SHAs) first, so none can be read as an option. List form,
    # no shell (docs/ci.md).
    r = subprocess.run(  # nosec B603 B607  # nosemgrep
        list(args),  # nosemgrep
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=cwd,
    )
    return r.returncode, r.stdout, r.stderr


def is_ancestor(sha: str, base_ref: str, repo: str) -> bool:
    rc, _, _ = run("git", "merge-base", "--is-ancestor", sha, base_ref, cwd=repo)
    return rc == 0


def first_parent_run(merge_oid: str, count: int, repo: str) -> list[tuple[str, str]]:
    """The `count` first-parent commits ending at merge_oid, oldest first, as (sha, subject)."""
    rc, out, _ = run(
        "git", "log", "--first-parent", "-n", str(count), "--format=%H%x01%s", merge_oid, cwd=repo
    )
    if rc != 0:
        return []
    pairs = [tuple(line.split("\x01", 1)) for line in out.splitlines() if "\x01" in line]
    return [(sha, subject) for sha, subject in reversed(pairs)]


def pair_commits(
    commits: list[tuple[str, tuple[str, ...]]], merge_oid: str, pr: str, repo: str
) -> tuple[dict[str, str], str]:
    """Pair each PR commit with its replacement; returns (old -> new, merge kind or reason).

    Each PR commit carries the subjects it may match: its raw headline and, when GitHub cut it,
    the rebuilt full subject (an author's own subject can look cut, so the raw one stays valid)."""
    replayed = first_parent_run(merge_oid, len(commits), repo)
    if len(replayed) == len(commits) and all(
        new_subject in old_subjects
        for (_, old_subjects), (_, new_subject) in zip(commits, replayed, strict=True)
    ):
        return {old: new for (old, _), (new, _) in zip(commits, replayed, strict=True)}, "rebase"
    merge_subject = replayed[-1][1] if replayed else ""
    if merge_subject.endswith(f"(#{pr})"):
        return {old: merge_oid for old, _ in commits}, "squash"
    return {}, "the commits ending at the merge commit don't line up with the PR's commits"


def full_subject(commit: dict) -> str:
    """The commit's whole subject line. GitHub cuts a long messageHeadline to 70 characters,
    ending it with "…", and starts messageBody with "…" and the rest of the subject; rejoin the
    two (#1033). A shorter headline that ends in "…" is the author's own subject."""
    headline = commit.get("messageHeadline") or ""
    body = commit.get("messageBody") or ""
    if len(headline) >= TRUNCATED_HEADLINE_LEN and headline.endswith("…") and body.startswith("…"):
        rest = body[1:].splitlines()
        return headline[:-1] + (rest[0] if rest else "")
    return headline


def short_sha(oid: str, length: int, repo: str) -> str:
    rc, out, _ = run("git", "rev-parse", f"--short={length}", oid, cwd=repo)
    return out.strip() if rc == 0 and out.strip() else oid[:length]


def apply_remap_to_file(path: Path, remap: dict[str, str], repo: str) -> bool:
    text = path.read_text(encoding="utf-8", errors="replace")
    if "## Commits" not in text:
        return False

    def repl(m: re.Match[str]) -> str:
        token = m.group(1)
        matches = [new_oid for old_oid, new_oid in remap.items() if old_oid.startswith(token)]
        if len(matches) == 1:
            return f"`{short_sha(matches[0], len(token), repo)}`"
        return m.group(0)

    new_text = SHA_TOKEN_RE.sub(repl, text)
    if new_text == text:
        return False
    path.write_text(new_text, encoding="utf-8")
    return True


def main() -> int:
    # Commit subject lines can contain non-ASCII characters; the default Windows
    # console encoding (cp1252) chokes on them otherwise.
    typing.cast(io.TextIOWrapper, sys.stdout).reconfigure(encoding="utf-8", errors="replace")
    typing.cast(io.TextIOWrapper, sys.stderr).reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pr", required=True, help="Merged PR number")
    ap.add_argument("--repo-root", default=".", help="Repository root (default: cwd)")
    ap.add_argument("--base", default="main", help="Branch the PR merged into")
    args = ap.parse_args()
    if not PR_RE.fullmatch(args.pr):
        print(f"--pr must be a PR number, got {args.pr!r}", file=sys.stderr)
        return 2
    if not BRANCH_RE.fullmatch(args.base) or ".." in args.base:
        print(f"--base must be a plain branch name, got {args.base!r}", file=sys.stderr)
        return 2

    repo = str(Path(args.repo_root).resolve())
    output_dir = Path(repo) / ".claude" / "output"
    if not output_dir.is_dir():
        print("No .claude/output/ directory here; nothing to remap.")
        return 0
    # repo is already resolved, so a symlink at .claude/ or .claude/output/ makes these differ;
    # writing through one would rewrite files outside this repository.
    if output_dir.resolve() != output_dir:
        print(f"{output_dir} is or passes through a symlink; nothing remapped.", file=sys.stderr)
        return 1

    # Refresh the local view of the base branch before trusting it: a stale
    # local ref would not contain the merge commit at all. Operate against the
    # refreshed origin/<base>, never the bare local branch name.
    rc, _, err = run("git", "fetch", "origin", args.base, cwd=repo)
    if rc != 0:
        print(f"Could not fetch origin/{args.base}: {err.strip()}", file=sys.stderr)
        return 1
    base_ref = f"origin/{args.base}"

    rc, out, err = run("gh", "pr", "view", args.pr, "--json", "commits,mergeCommit", cwd=repo)
    if rc != 0:
        print(f"Could not fetch PR #{args.pr} commits: {err.strip()}", file=sys.stderr)
        return 1
    pr_data = json.loads(out)
    commits: list[tuple[str, tuple[str, ...]]] = [
        (c["oid"], (c.get("messageHeadline") or "", full_subject(c)))
        for c in pr_data.get("commits") or []
    ]
    merge_oid = (pr_data.get("mergeCommit") or {}).get("oid")
    oids = [oid for oid, _ in commits] + ([merge_oid] if merge_oid else [])
    if not all(isinstance(oid, str) and OID_RE.fullmatch(oid) for oid in oids):
        print(f"PR #{args.pr}: GitHub returned a commit id that is not a hex SHA", file=sys.stderr)
        return 1
    if not commits:
        print(f"PR #{args.pr} has no recorded commits; nothing to do.")
        return 0

    stale = [(oid, msg) for oid, msg in commits if not is_ancestor(oid, base_ref, repo)]
    if not stale:
        print(
            f"All {len(commits)} commit(s) from PR #{args.pr} are ancestors of {args.base}; "
            "no remap needed."
        )
        return 0

    print(
        f"{len(stale)} of {len(commits)} commit(s) from PR #{args.pr} "
        f"are unreachable from {args.base} (rebase/squash merge) - pairing replacements..."
    )

    if not merge_oid:
        pairs, reason = {}, "GitHub reports no merge commit for this PR"
    elif not is_ancestor(merge_oid, base_ref, repo):
        pairs, reason = {}, f"the PR's merge commit is not on {args.base}"
    else:
        pairs, reason = pair_commits(commits, merge_oid, args.pr, repo)

    remap = {oid: pairs[oid] for oid, _ in stale if oid in pairs}
    unresolved = [(oid, msg) for oid, msg in stale if oid not in pairs]

    changed: list[Path] = []
    if remap:
        for path in sorted(output_dir.rglob("*.md")):
            # Never write through a symlinked report or one reached through a symlinked folder.
            if path.is_symlink() or not path.resolve().is_relative_to(output_dir):
                continue
            if apply_remap_to_file(path, remap, repo):
                changed.append(path.relative_to(repo))

    merge_kind = f" ({reason} merge)" if remap else ""
    print(
        f"\nRemapped {len(remap)} commit SHA(s){merge_kind} across {len(changed)} report file(s):"
    )
    for f in changed:
        print(f"  - {f}")

    if unresolved:
        print(f"\n{len(unresolved)} commit(s) could not be automatically remapped ({reason}):")
        for oid, msg in unresolved:
            print(f"  - {oid[:7]} {msg[-1]!r}")
        print("Any report referencing these SHAs was left untouched - annotate manually if needed.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
