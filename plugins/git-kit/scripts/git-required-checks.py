#!/usr/bin/env python3
"""Classify a head commit's required checks, per real source (merge-pr step 2, issue #858).

    git-required-checks.py <owner/repo> <base-branch> <head-sha>

The required list is the union of classic branch protection and every ruleset on the base branch,
each context with the app that must report it, when one is named. Every entry of a required context
on the head is then attributed to a source that the server sets, never to a display name or to
`detailsUrl` (whoever creates a check run chooses that one):

- a GitHub Actions check run whose id is the id of a job of a workflow run on this head: the
  workflow id plus the event. Runs come from the head's run list, which can leave a head's runs out
  for a long time, as can a list by check suite id (issue #989). A suite the list has no run for is
  matched through the run that a check run of any of its jobs, required or not, names in
  `detailsUrl`; that run counts only when its server-set head SHA and check suite are the check
  run's. Jobs are read for all attempts.
- a GitHub Actions check run that is no run's job (created through the API with a workflow's
  token): its own source, so it never replaces another entry and no other entry replaces it.
- a check run of another app: that app. Only its newest entry (by server-set id) counts, even for
  "not finished": Codacy, for one, never completes the entry its next one replaces (seen live).
  `filter=latest` would drop that entry too, but also a real job hidden by a newer token-created
  run in its suite. When the newest entry is skipped, the app's newest finished entry that was not
  skipped counts instead, if there is one. An unfinished entry older than that skip never counts.
- a commit status: its creator. A failure posted with a workflow's token is never replaced.

Within a workflow source a newer run, by run id, replaces an older one (see Limits), so re-running
an old run replaces nothing. Until that run's current attempt has the context's job, the context is
pending while the run is unfinished; a finished run or cancelled attempt without the job makes it
missing. A skipped entry never replaces another result. A context passes only when every source
passes, and a context whose entries were all made with a workflow's token (check run or commit
status) is missing. With a named app only that app's entries count.

Limits: runs of two pull requests with the same head commit are not told apart, as in GitHub's own
per-commit rules. Any workflow's real job with the required name counts, so it can stand in for a
job that never ran. Two same-name jobs in one workflow can pass before the second one is created.
One app's several same-name check runs count as one. An attempt or run replaces the earlier results
of its workflow source only when none of its same-name jobs is skipped and it has at least as many
of them. Until such a one exists (often only with a new commit) an earlier failure counts: for jobs
that exclude each other, a later run with fewer of them, or a job skipped in every later run (fails
closed). A partial re-run lists the jobs it did not re-run again, with new ids (seen live). Only
`required_status_checks` rules are evaluated, not required workflows, code scanning or deployments.
A failing token-created entry is never superseded (fails closed). An unfinished job of any run, even
an older one, keeps the context pending until it ends (fails closed), except a job of an earlier
attempt of its run, which keeps it pending only while no newer attempt of that run replaces it (a
newer run does not): GitHub can leave such a job unfinished after its attempt ended (issue #994).
Once that run's current attempt has finished without replacing it, waiting no longer clears it, so
its reason asks for a full re-run of the workflow or a new commit. A run the run list leaves out
and that has no check run of any job yet (just queued) is not seen, so an earlier run of its
workflow can still count. A run named in `detailsUrl` that GitHub does not find is not used, so
its jobs count as made with a workflow's token; any other failure to read it makes the answer
undetermined, and so does a head whose check runs name more than 100 distinct runs that way (one
request each). `gh` is resolved through PATH.

Prints one JSON object. Exit 0 when every required context passes, 1 when one does not, 2 when the
answer could not be determined (nothing on stdout then). Every request is a GET against github.com
with a fixed argv. Standard library only (`python3 -I`).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from typing import Any
from urllib.parse import quote

GH_TIMEOUT = 120
REPO_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*/(?!\.+\Z)[A-Za-z0-9._-]+")
BRANCH_RE = re.compile(r"(?!.*\.\.)[A-Za-z0-9._/@+=-]+")
SHA_RE = re.compile(r"[0-9a-f]{40}")
APP_LOGIN_RE = re.compile(r"([A-Za-z0-9-]+)\[bot\]")
ACTIONS_SLUG = "github-actions"
MAX_SUITES = 1000  # GitHub lists check runs of at most this many suites per commit
MAX_RUN_LOOKUPS = 100  # runs named in a details URL that are read, at most
PASSING_CONCLUSIONS = {"success", "neutral", "skipped"}
STUCK = (
    "a job of an earlier attempt is unfinished and its run's finished current attempt did not "
    "replace it; waiting will not clear it, needs a full re-run or a new commit"
)

CHECK_RUNS = (
    ".check_runs[] | {id, name, status, conclusion, "
    "app_id: .app.id, app_slug: .app.slug, suite: .check_suite.id, url: .details_url}"
)
STATUSES = (
    ".[] | {id, context, state, created_at, creator_id: .creator.id, "
    "creator_login: .creator.login, creator_type: .creator.type}"
)
RUN = "{id, workflow_id, event, status, conclusion, run_attempt, suite: .check_suite_id, head_sha}"
RUNS = ".workflow_runs[] | " + RUN
JOB_URL_RE = re.compile(r"https://github\.com/([^/]+/[^/]+)/actions/runs/([0-9]+)/job/([0-9]+)")
JOBS = ".jobs[] | {id, run_id, run_attempt}"
RULES = (
    '.[] | select(.type == "required_status_checks") | '
    ".parameters.required_status_checks[] | {context, app_id: .integration_id}"
)


class Undetermined(Exception):
    pass


def _gh(args: list[str]) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["gh", "api", "--hostname", "github.com", "-X", "GET", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=GH_TIMEOUT,
            check=False,
        )
    except (OSError, subprocess.SubprocessError, UnicodeDecodeError) as exc:
        raise Undetermined(f"gh could not be run: {type(exc).__name__}") from exc


def get_lines(path: str, projection: str, paginate: bool = True) -> list[Any]:
    """Every page of `path` (or only the first), one projected JSON object per line."""
    done = _gh([path, *(["--paginate"] if paginate else []), "--jq", projection])
    if done.returncode != 0:
        raise Undetermined(f"request failed: {path}")
    try:
        return [json.loads(line) for line in done.stdout.split("\n") if line.strip()]
    except ValueError as exc:
        raise Undetermined(f"unreadable response: {path}") from exc


def protection_checks(repo: str, branch: str) -> list[dict[str, Any]]:
    done = _gh([f"repos/{repo}/branches/{branch}/protection"])
    try:
        data = json.loads(done.stdout)
    except ValueError as exc:
        raise Undetermined("unreadable branch protection response") from exc
    if not isinstance(data, dict):
        raise Undetermined("unreadable branch protection response")
    if done.returncode != 0:
        if data.get("message") == "Branch not protected" and str(data.get("status")) == "404":
            return []
        raise Undetermined("branch protection could not be read")
    required = data.get("required_status_checks") or {}
    checks = [
        {"context": c["context"], "app_id": c.get("app_id")} for c in required.get("checks") or []
    ]
    named = {c["context"] for c in checks}
    checks += [
        {"context": c, "app_id": None} for c in required.get("contexts") or [] if c not in named
    ]
    return checks


def required_contexts(repo: str, branch: str) -> dict[str, set[int | None]]:
    """Context name -> the apps that must report it; None stands for \"any app\"."""
    quoted = quote(branch, safe="")
    entries = protection_checks(repo, quoted)
    entries += get_lines(f"repos/{repo}/rules/branches/{quoted}?per_page=100", RULES)
    required: dict[str, set[int | None]] = {}
    for entry in entries:
        apps = required.setdefault(entry["context"], set())
        # No app named is null, or -1 ("any app") in classic protection.
        app = entry["app_id"]
        apps.add(app if app is not None and app > 0 else None)
    if not required:
        raise Undetermined("no required check could be found")
    return required


def named_run(repo: str, run_id: int) -> dict[str, Any] | None:
    """One workflow run by id, or None when GitHub reports it not found."""
    path = f"repos/{repo}/actions/runs/{run_id}"
    done = _gh([path, "--jq", RUN])
    if done.returncode != 0:
        try:
            data = json.loads(done.stdout)
        except ValueError:
            data = None
        if isinstance(data, dict) and str(data.get("status")) == "404":
            return None
        raise Undetermined(f"request failed: {path}")
    try:
        rows = [json.loads(line) for line in done.stdout.split("\n") if line.strip()]
    except ValueError as exc:
        raise Undetermined(f"unreadable response: {path}") from exc
    if len(rows) != 1:
        raise Undetermined(f"unreadable response: {path}")
    return rows[0]


def head_runs(repo: str, sha: str, checks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The head's workflow runs: the run list, plus the runs of suites it left out (#989)."""
    path = f"repos/{repo}/actions/runs?head_sha={sha}&per_page=100"
    runs = [r for r in get_lines(path, RUNS) if r["head_sha"] == sha]
    found = {r["suite"] for r in runs}
    named: dict[int, dict[str, Any] | None] = {}
    for check in checks:
        # Whoever creates a check run chooses its details URL, so the run it names counts only
        # when the server-set head SHA and check suite match the check run's own. The job id and
        # repository in the URL only skip URLs that name some other job; they are no trust check.
        match = JOB_URL_RE.fullmatch(check["url"] or "")
        if check["suite"] is None or check["suite"] in found or not match:
            continue
        owner_repo = match.group(1)
        if int(match.group(3)) != check["id"] or not REPO_RE.fullmatch(owner_repo):
            continue
        if owner_repo.lower() != repo.lower():
            continue
        run_id = int(match.group(2))
        if run_id not in named:
            if len(named) >= MAX_RUN_LOOKUPS:
                raise Undetermined("too many runs named in check runs' details URLs")
            named[run_id] = named_run(repo, run_id)
        run = named[run_id]
        if run and run["head_sha"] == sha and run["suite"] == check["suite"]:
            runs.append(run)
            found.add(run["suite"])
    return runs


def job_sources(
    repo: str, runs: list[dict[str, Any]], suites: set[int]
) -> dict[int, tuple[Any, ...]]:
    """Check run id -> (workflow id, event, run id, attempt), for real jobs on this head."""
    sources: dict[int, tuple[Any, ...]] = {}
    for run in runs:
        if run["suite"] not in suites:
            continue
        path = f"repos/{repo}/actions/runs/{run['id']}/jobs?filter=all&per_page=100"
        for job in get_lines(path, JOBS):
            sources[job["id"]] = (run["workflow_id"], run["event"], run["id"], job["run_attempt"])
    return sources


def check_run_state(run: dict[str, Any]) -> str:
    if run["status"] != "completed":
        return "pending"
    if run["conclusion"] == "skipped":
        return "skipped"
    return "passing" if run["conclusion"] in PASSING_CONCLUSIONS else "failing"


def status_state(status: dict[str, Any]) -> str:
    if status["state"] == "success":
        return "passing"
    return "pending" if status["state"] == "pending" else "failing"


def app_result(runs: list[dict[str, Any]]) -> int:
    """Id of the one check run that counts among an app's runs of one context."""
    newest = max(runs, key=lambda r: r["id"])
    if check_run_state(newest) == "skipped":
        ran = [r for r in runs if check_run_state(r) in ("passing", "failing")]
        newest = max(ran, key=lambda r: r["id"], default=newest)
    return newest["id"]


def check_run_entries(runs: list[dict[str, Any]], jobs: dict[int, tuple[Any, ...]]):
    by_app: dict[Any, list[dict[str, Any]]] = {}
    for run in runs:
        if run["app_id"] is None:
            raise Undetermined("a check run names no app")
        by_app.setdefault(run["app_id"], []).append(run)
    for run in runs:
        ident = run["id"]
        entry = {"app": run["app_id"], "state": check_run_state(run), "kind": "other"}
        if run["app_slug"] != ACTIONS_SLUG:
            if app_result(by_app[run["app_id"]]) != ident:
                continue
            entry["source"] = ("app", run["app_id"])
        elif ident in jobs:
            workflow, event, run_id, attempt = jobs[ident]
            entry.update(
                source=("workflow", workflow, event), kind="job", run=run_id, attempt=attempt
            )
        else:
            entry.update(source=("not-a-job", ident), kind="token")
        yield entry


def status_entries(statuses: list[dict[str, Any]], app_of_creator):
    newest: dict[Any, tuple[str, int]] = {}
    for status in statuses:
        order = (status["created_at"], status["id"])
        newest[status["creator_id"]] = max(newest.get(status["creator_id"], order), order)
    for status in statuses:
        ident, key, state = status["id"], status["creator_id"], status_state(status)
        token = status["creator_login"] == f"{ACTIONS_SLUG}[bot]"
        if newest[key][1] != ident and not (token and state == "failing"):
            continue
        yield {
            "source": ("status", key, ident),
            "app": app_of_creator(status),
            "state": state,
            "kind": "token" if token else "other",
        }


def counted_entries(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The entries of one workflow source not replaced by a newer attempt or run."""
    groups: dict[tuple[int, int], list[dict[str, Any]]] = {}
    for item in items:
        groups.setdefault((item["run"], item["attempt"]), []).append(item)
    # Attempts replace each other within their run first, so an older run with more same-name jobs
    # cannot bring back an attempt its own run already replaced (review of #996). A replaced attempt
    # is never larger than the one that replaced it, so dropping it changes no other comparison.
    kept: set[tuple[int, int]] = set()
    for run_id in {run_id for run_id, _ in groups}:
        attempts = sorted((key for key in groups if key[0] == run_id), reverse=True)
        kept.update((e["run"], e["attempt"]) for e in newest_groups([groups[k] for k in attempts]))
    return newest_groups([groups[key] for key in sorted(kept, reverse=True)])


def newest_groups(newest_first: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    """Groups from the newest on, until one no older group outnumbers and none is skipped."""
    counted: list[dict[str, Any]] = []
    for index, group in enumerate(newest_first):
        counted += group
        larger_before = any(len(older) > len(group) for older in newest_first[index + 1 :])
        if not larger_before and all(e["state"] != "skipped" for e in group):
            break
    return counted


def job_group_state(items: list[dict[str, Any]], runs: list[dict[str, Any]]) -> str:
    """State of one workflow source from its entries and every run of it on the head."""
    _, workflow, event = items[0]["source"]
    newest = max(
        (r for r in runs if (r["workflow_id"], r["event"]) == (workflow, event)),
        key=lambda r: r["id"],
    )
    latest = [e for e in items if e["run"] == newest["id"]]
    if not any(e["attempt"] == newest["run_attempt"] for e in latest):
        if newest["status"] != "completed":
            return "pending"
        # Only a successful attempt can be one that kept an earlier attempt's job.
        if not latest or newest["conclusion"] != "success":
            return "missing"
    counted = counted_entries(items)
    if any(e["state"] == "pending" for e in counted):
        return "stuck"  # only a replaced earlier attempt's job gets here (classify)
    return "failing" if any(e["state"] == "failing" for e in counted) else "passing"


def replaced_in_run(entry: dict[str, Any], entries: list[dict[str, Any]]) -> bool:
    """Whether a newer attempt of the job's own run replaces it (issue #994)."""
    same = [
        e
        for e in entries
        if e["kind"] == "job" and e["source"] == entry["source"] and e["run"] == entry["run"]
    ]
    return all(e is not entry for e in counted_entries(same))


def classify(
    entries: list[dict[str, Any]], apps: set[int | None], runs: list[dict[str, Any]]
) -> tuple[str, str]:
    """State and reason of one required context; `apps` are the apps that must report it."""
    worst, why = "passing", ""
    current = {r["id"]: r["run_attempt"] for r in runs}
    finished = {r["id"] for r in runs if r["status"] == "completed"}
    # A fixed order, so the reason does not depend on how the set iterates (review of #996).
    for app in sorted(apps, key=lambda a: (a is not None, a or 0)):
        counted = [e for e in entries if app is None or e["app"] == app]
        if not counted:
            return "missing", "no entry" if not entries else f"no entry from the required app {app}"
        if all(e["kind"] == "token" for e in counted):
            return "missing", "only entries made with a workflow token, no job"
        # GitHub can leave a job of an earlier attempt unfinished after a re-run (issue #994). It
        # blocks only while no newer attempt of its own run replaces it; once that run's current
        # attempt has finished without replacing it, waiting no longer clears it (STUCK).
        pending = [e for e in counted if e["state"] == "pending"]
        stale = [
            e for e in pending if e["kind"] == "job" and e["attempt"] < current.get(e["run"], 0)
        ]
        blocking = [e for e in pending if e not in stale or not replaced_in_run(e, counted)]
        if blocking:
            worst = "pending"
            if all(e in stale and e["run"] in finished for e in blocking):
                why = STUCK
            elif not why.startswith(STUCK):
                why = "an entry is not finished"
            continue
        groups: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
        for item in counted:
            groups.setdefault(item["source"], []).append(item)
        for source, items in groups.items():
            if items[0]["kind"] == "job":
                state = job_group_state(items, runs)
            else:
                state = "failing" if any(e["state"] == "failing" for e in items) else "passing"
            name = "/".join(str(part) for part in source)
            if state in ("failing", "missing"):
                return state, f"source {name}"
            if state == "stuck":
                worst, why = "pending", f"{STUCK}, source {name}"
            elif state == "pending" and not why.startswith(STUCK):
                worst, why = "pending", f"an unfinished run of source {name}"
    return worst, why


def evaluate(repo: str, branch: str, sha: str) -> dict[str, Any]:
    required = required_contexts(repo, branch)
    suites_path = f"repos/{repo}/commits/{sha}/check-suites?per_page=1"
    total = get_lines(suites_path, "{n: .total_count}", paginate=False)
    if len(total) != 1 or total[0]["n"] >= MAX_SUITES:
        raise Undetermined("too many check suites on this commit to see every check run")
    every_check = get_lines(
        f"repos/{repo}/commits/{sha}/check-runs?filter=all&per_page=100", CHECK_RUNS
    )
    checks = [r for r in every_check if r["name"] in required]
    statuses = [
        s
        for s in get_lines(f"repos/{repo}/commits/{sha}/statuses?per_page=100", STATUSES)
        if s["context"] in required
    ]
    suites = {r["suite"] for r in checks if r["app_slug"] == ACTIONS_SLUG}
    # Any job of an omitted run finds it, so a newer unfinished run is seen before its
    # required job exists and keeps the context pending.
    actions_checks = [r for r in every_check if r["app_slug"] == ACTIONS_SLUG]
    runs = head_runs(repo, sha, actions_checks) if suites else []
    jobs = job_sources(repo, runs, suites)

    app_ids: dict[str, int | None] = {}

    def app_of_creator(status: dict[str, Any]) -> int | None:
        # A commit status names no app; an app's statuses are created by its bot account.
        match = APP_LOGIN_RE.fullmatch(status["creator_login"] or "")
        if required[status["context"]] == {None} or status["creator_type"] != "Bot" or not match:
            return None
        slug = match.group(1)
        if slug not in app_ids:
            found = get_lines(f"apps/{slug}", "{id}")
            app_ids[slug] = found[0]["id"] if found else None
        return app_ids[slug]

    contexts = []
    for name, apps in sorted(required.items()):
        entries = list(check_run_entries([r for r in checks if r["name"] == name], jobs))
        entries += status_entries([s for s in statuses if s["context"] == name], app_of_creator)
        state, reason = classify(entries, apps, runs)
        contexts.append({"name": name, "state": state, "reason": reason})
    return {
        "head_sha": sha,
        "all_passing": all(c["state"] == "passing" for c in contexts),
        "contexts": contexts,
    }


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(
            "usage: git-required-checks.py <owner/repo> <base-branch> <head-sha>", file=sys.stderr
        )
        return 2
    repo, branch, sha = argv
    if not REPO_RE.fullmatch(repo) or not BRANCH_RE.fullmatch(branch) or not SHA_RE.fullmatch(sha):
        print("invalid repository, branch or head SHA", file=sys.stderr)
        return 2
    try:
        result = evaluate(repo, branch, sha)
    except Undetermined as exc:
        print(f"cannot determine the required checks: {exc}", file=sys.stderr)
        return 2
    except (KeyError, TypeError, AttributeError) as exc:
        print(f"unexpected response shape: {type(exc).__name__}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1))
    return 0 if result["all_passing"] else 1


if __name__ == "__main__":
    try:
        code = main(sys.argv[1:])
    except Exception as exc:  # noqa: BLE001 - any fault is "cannot tell" (2), never "not passing" (1)
        print(f"check failed: {type(exc).__name__}", file=sys.stderr)
        code = 2
    sys.exit(code)
