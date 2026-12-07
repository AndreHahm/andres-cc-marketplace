"""Stable command-line interface for scripts.marketplace_ci.

Exit codes: 0 = pass, 1 = policy failure, 2 = invalid invocation/configuration.

Every handler below imports its own dependencies inside its function body,
not at module level (issue #351, direction #3). This is what makes the
review-dispatch-critical subcommands (check-scope-bypass, run-codex-review,
check-bypass, resolve-attested-actor) provably never load sync.py/
validators.py/pr_policy.py (Tier 2) at all: `python -m scripts.marketplace_ci
<subcommand>` only ever executes the one handler function `args.handler`
resolves to, and Python only runs a function's own `import` statements when
that function actually executes. Module-level imports here would defeat
this -- they'd all run unconditionally on every invocation, regardless of
which subcommand was requested. See tests/marketplace_ci/test_import_isolation.py
for the test proving this guarantee actually holds."""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

PR_TEMPLATE_RELATIVE_PATH = Path(".github/pull_request_template.md")

REGISTRY_RELATIVE_PATH = Path(".claude/marketplace-sync.json")


def _split_nul_delimited_paths(raw: bytes) -> list[str]:
    """Split `git diff -z --name-only` output on NUL and decode each path.
    Plain newline-splitting a non-`-z` `git diff --name-only` call is unsafe
    for scope decisions: with git's default `core.quotePath=true`, a path
    containing non-ASCII or control bytes is emitted C-quoted (e.g.
    `"plugins/d\303\253mo/skills/x/SKILL.md"`), which then fails every
    `path.startswith("plugins/")`-style prefix check downstream -- silently
    routing a real component change into light/bypass-eligible mode. `-z`
    disables quoting and NUL-delimits instead, which a security review
    flagged as the fix after this repo's own reviewer-scope bypass made
    that mis-parse's consequence "no review runs at all" instead of just
    "this one reviewer misses a path". `errors="surrogateescape"`: git
    emits raw filesystem bytes, which on Linux need not be valid UTF-8 --
    a strict decode would raise and crash the caller on a byte sequence
    that just needs to survive a prefix check, not round-trip perfectly."""
    return [p for p in raw.decode("utf-8", errors="surrogateescape").split("\0") if p]


def _load_registry(repo: Path):
    from scripts.marketplace_ci.registry import Registry

    return Registry.load(repo / REGISTRY_RELATIVE_PATH)


def _load_previous_registry(repo: Path):
    from scripts.marketplace_ci.registry import Registry

    result = subprocess.run(
        ["git", "show", f"HEAD:{REGISTRY_RELATIVE_PATH.as_posix()}"],
        cwd=repo,
        capture_output=True,
    )
    if result.returncode != 0:
        return None
    return Registry.loads(
        result.stdout.decode("utf-8"), source="HEAD:" + REGISTRY_RELATIVE_PATH.as_posix()
    )


def _report(label: str, actions, repo: Path) -> bool:
    """Print each action using a repo-relative posix path; return True if any
    non-warn action exists."""
    has_problem = False
    for action in actions:
        try:
            shown = action.destination.relative_to(repo).as_posix()
        except ValueError:
            shown = action.destination.as_posix()
        print(f"[{label}] {action.operation}: {shown} - {action.reason}")
        if action.operation != "warn":
            has_problem = True
    return has_problem


def _repo_rules_path(repo: Path) -> Path | None:
    from scripts.marketplace_ci.sync_plan import DEFAULT_REPO_RULES_PATH

    candidate = repo / DEFAULT_REPO_RULES_PATH
    return candidate if candidate.is_dir() else None


def _handle_check_plugin_mirrors(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.registry import RegistryError
    from scripts.marketplace_ci.sync import (
        SyncError,
        plan_external_hook_scripts_mirror,
        plan_hooks_merge,
        plan_settings_hooks_sync,
    )
    from scripts.marketplace_ci.sync_plan import plan_plugin_sync

    repo = Path.cwd()
    try:
        registry = _load_registry(repo)
    except RegistryError as exc:
        print(f"check-plugin-mirrors: {exc}", file=sys.stderr)
        return 2
    plan = plan_plugin_sync(
        repo, registry, previous=None, bootstrap=False, repo_rules_path=_repo_rules_path(repo)
    )
    # Also verify the live .claude/settings.json hooks key and .claude/hooks/_external-scripts/
    # mirror -- without this, a hook-manifest or external-script change could leave the
    # actually-live artifacts stale while this read-only check still reports success, since
    # neither was previously wired into any verification path (found by Codex's cross-model
    # review of this same change, round 5). hooks_plan itself (plan_hooks_merge) is
    # deliberately NOT re-checked here -- that's a pre-existing gap predating this change
    # (.claude/hooks/hooks.json has never had a dedicated check step; only sync-plugin-mirrors/
    # repair-all apply it), out of scope for this fix.
    hooks_plan = plan_hooks_merge(repo, registry)
    try:
        external_scripts_plan = plan_external_hook_scripts_mirror(repo, registry)
        settings_hooks_plan = plan_settings_hooks_sync(repo, hooks_plan)
    except SyncError as exc:
        print(f"check-plugin-mirrors: {exc}", file=sys.stderr)
        return 1
    all_actions = (*plan.actions, *external_scripts_plan.actions, *settings_hooks_plan.actions)
    if not all_actions:
        print("check-plugin-mirrors: OK")
        return 0
    has_problem = _report("mirrors", plan.actions, repo)
    has_problem = (
        _report("external-hook-scripts", external_scripts_plan.actions, repo) or has_problem
    )
    has_problem = _report("settings-hooks", settings_hooks_plan.actions, repo) or has_problem
    if not has_problem:
        print("check-plugin-mirrors: OK (informational warnings only)")
    return 1 if has_problem else 0


def _handle_sync_plugin_mirrors(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.registry import RegistryError
    from scripts.marketplace_ci.sync import (
        SyncError,
        SyncPlan,
        apply_hooks_merge_plan,
        apply_sync_plan,
        plan_external_hook_scripts_mirror,
        plan_hooks_merge,
        plan_settings_hooks_sync,
        stage_generated_destinations,
        stage_hooks_merge_result,
        stage_settings_hooks_result,
    )
    from scripts.marketplace_ci.sync_plan import plan_plugin_sync

    repo = Path.cwd()
    try:
        registry = _load_registry(repo)
    except RegistryError as exc:
        print(f"sync-plugin-mirrors: {exc}", file=sys.stderr)
        return 2
    plan = plan_plugin_sync(
        repo, registry, previous=None, bootstrap=False, repo_rules_path=_repo_rules_path(repo)
    )
    try:
        result = apply_sync_plan(plan)
    except SyncError as exc:
        print(f"sync-plugin-mirrors: {exc}", file=sys.stderr)
        return 1
    hooks_plan = plan_hooks_merge(repo, registry)
    hooks_result = apply_hooks_merge_plan(hooks_plan)
    try:
        external_scripts_plan = plan_external_hook_scripts_mirror(repo, registry)
        external_scripts_result = apply_sync_plan(external_scripts_plan)
        settings_hooks_plan = plan_settings_hooks_sync(repo, hooks_plan)
        settings_hooks_result = apply_sync_plan(SyncPlan(actions=settings_hooks_plan.actions))
    except SyncError as exc:
        print(f"sync-plugin-mirrors: {exc}", file=sys.stderr)
        return 1
    applied_count = (
        len(result.applied)
        + len(hooks_result.applied)
        + len(external_scripts_result.applied)
        + len(settings_hooks_result.applied)
    )
    print(f"sync-plugin-mirrors: applied {applied_count} action(s)")
    if getattr(args, "stage", False):
        try:
            staged = stage_generated_destinations(repo, result.applied)
            staged += stage_hooks_merge_result(repo, hooks_plan)
            staged += stage_generated_destinations(repo, external_scripts_result.applied)
            staged += stage_settings_hooks_result(repo, settings_hooks_plan)
        except SyncError as exc:
            print(f"sync-plugin-mirrors: {exc}", file=sys.stderr)
            return 1
        for path in staged:
            shown = path.resolve().relative_to(repo.resolve()).as_posix()
            print(f"sync-plugin-mirrors: staged {shown}")
    return 0


def _handle_check_token_shapes(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.sync_plan import SyncError
    from scripts.marketplace_ci.token_shapes import plan_token_shapes_sync

    repo = Path.cwd()
    try:
        plan = plan_token_shapes_sync(repo)
    except SyncError as exc:
        print(f"check-token-shapes: {exc}", file=sys.stderr)
        return 2
    if not plan.actions:
        print("check-token-shapes: OK")
        return 0
    _report("token-shapes", plan.actions, repo)
    print("check-token-shapes: consumer copies differ; run sync-token-shapes")
    return 1


def _handle_sync_token_shapes(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.sync import apply_sync_plan
    from scripts.marketplace_ci.sync_plan import SyncError
    from scripts.marketplace_ci.token_shapes import plan_token_shapes_sync

    repo = Path.cwd()
    try:
        result = apply_sync_plan(plan_token_shapes_sync(repo))
    except SyncError as exc:
        print(f"sync-token-shapes: {exc}", file=sys.stderr)
        return 2
    print(f"sync-token-shapes: applied {len(result.applied)} action(s)")
    if result.applied:
        # The .claude/ copies are generated mirrors of the plugin copies; check-plugin-mirrors
        # (part of check-all) fails until they follow.
        print("sync-token-shapes: now run sync-plugin-mirrors so the .claude/ mirrors follow")
    return 0


def _handle_check_codex_exports(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.conversion import find_legacy_command_exports, plan_exports
    from scripts.marketplace_ci.registry import RegistryError

    repo = Path.cwd()
    legacy = find_legacy_command_exports(repo)
    if legacy:
        for path in legacy:
            print(f"check-codex-exports: blocking legacy command export: {path}")
        return 1
    try:
        registry = _load_registry(repo)
    except RegistryError as exc:
        print(f"check-codex-exports: {exc}", file=sys.stderr)
        return 2
    plan = plan_exports(repo, registry, previous=None)
    if not plan.actions:
        print("check-codex-exports: OK")
        return 0
    has_problem = _report("exports", plan.actions, repo)
    if not has_problem:
        print("check-codex-exports: OK (informational warnings only)")
    return 1 if has_problem else 0


def _handle_convert_codex_exports(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.conversion import plan_exports
    from scripts.marketplace_ci.registry import RegistryError
    from scripts.marketplace_ci.sync import SyncError, apply_sync_plan, stage_generated_destinations

    repo = Path.cwd()
    try:
        registry = _load_registry(repo)
    except RegistryError as exc:
        print(f"convert-codex-exports: {exc}", file=sys.stderr)
        return 2
    plan = plan_exports(repo, registry, previous=None)
    try:
        result = apply_sync_plan(plan)
    except SyncError as exc:
        print(f"convert-codex-exports: {exc}", file=sys.stderr)
        return 1
    print(f"convert-codex-exports: applied {len(result.applied)} action(s)")
    if getattr(args, "stage", False):
        try:
            staged = stage_generated_destinations(repo, result.applied)
        except SyncError as exc:
            print(f"convert-codex-exports: {exc}", file=sys.stderr)
            return 1
        for path in staged:
            shown = path.resolve().relative_to(repo.resolve()).as_posix()
            print(f"convert-codex-exports: staged {shown}")
    return 0


def _handle_check_prefixes(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.prefix_check import find_prefix_violations

    repo = Path.cwd()
    violations = find_prefix_violations(repo)
    if not violations:
        print("check-prefixes: OK")
        return 0
    for violation in violations:
        try:
            shown = violation.path.relative_to(repo).as_posix()
        except ValueError:
            shown = violation.path.as_posix()
        print(f"[prefixes] {violation.plugin}: {shown} - {violation.reason}")
    return 1


def _handle_check_git_output_grants(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.git_output_grants import find_violations

    violations = find_violations(Path.cwd())
    if not violations:
        print("check-git-output-grants: OK")
        return 0
    for violation in violations:
        print(f"[git-output-grants] {violation.key} - {violation.reason}")
    return 1


def _handle_check_prefix_permanence(args: argparse.Namespace) -> int:
    """PR-review-time enforcement that a plugin's registered component-file
    prefix (plugin-rulebook R33) is actually permanent -- compares
    marketplace-inventory.json's plugins[].prefix between --base-sha and
    the current working tree, failing if any record that had a non-null
    prefix at base is now missing, or has a different prefix, at head.
    reconcile.apply_update's own write-once guard only protects the CLI
    tool's own update path; this is the layer that also catches a
    hand-edited inventory file or a delete-and-rebootstrap committed
    directly in a PR (security-reviewer finding, M2). Not part of
    check-all: unlike every other check-all constituent, this one needs a
    base ref to compare against, which check-all's own callers (local dev,
    the `commit` skill) don't have -- kept as its own subcommand, the same
    pattern check-scope-bypass/run-codex-review already use for a
    --base-sha-dependent check."""
    from scripts.marketplace_ci.prefix_check import find_prefix_permanence_violations

    repo = Path.cwd()
    base_sha = args.base_sha

    resolved = subprocess.run(
        ["git", "rev-parse", "--verify", f"{base_sha}^{{commit}}"], cwd=repo, capture_output=True
    )
    if resolved.returncode != 0:
        print(f"check-prefix-permanence: cannot resolve base SHA {base_sha!r}", file=sys.stderr)
        return 2

    # Load the BASE inventory first, before deciding anything about head --
    # a PR that deletes marketplace-inventory.json entirely must still be
    # compared against base, not treated as an early "nothing to check"
    # pass. Found by a live Codex cross-model-review pass (F2): the
    # original version short-circuited to OK on a missing head file before
    # ever loading base, which let a whole-file deletion silently bypass
    # this check -- exactly the "delete and re-bootstrap" bypass this
    # subcommand exists to catch, just via outright deletion instead.
    show = subprocess.run(
        ["git", "show", f"{base_sha}:.claude-plugin/marketplace-inventory.json"],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    if show.returncode != 0:
        if "does not exist" in show.stderr or "exists on disk, but not in" in show.stderr:
            # Genuinely absent at base (this PR introduces
            # marketplace-inventory.json for the first time) -- nothing to
            # compare against, not a failure.
            print(
                "check-prefix-permanence: OK (no marketplace-inventory.json at base "
                f"{base_sha!r} -- nothing to compare)"
            )
            return 0
        # Any other `git show` failure (corrupt object, unreadable repo,
        # etc) is a real infrastructure problem -- same exit-2 distinction
        # check-scope-bypass/run-codex-review's own git-command failure
        # paths already use, never silently treated as a clean pass.
        print(
            f"check-prefix-permanence: git show {base_sha!r} failed: {show.stderr}", file=sys.stderr
        )
        return 2

    try:
        base_inventory = json.loads(show.stdout)
    except json.JSONDecodeError as exc:
        print(f"check-prefix-permanence: base inventory is not valid JSON: {exc}", file=sys.stderr)
        return 2

    head_path = repo / ".claude-plugin" / "marketplace-inventory.json"
    if not head_path.is_file():
        # Absent at head but present (and just successfully loaded) at
        # base -- treat as an empty inventory rather than short-circuiting
        # to OK. find_prefix_permanence_violations then correctly reports
        # every base-registered prefix as "record no longer exists", the
        # same violation a partial deletion would produce.
        head_inventory: dict = {"plugins": []}
    else:
        try:
            head_inventory = json.loads(head_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(
                f"check-prefix-permanence: head inventory is not valid JSON: {exc}", file=sys.stderr
            )
            return 2

    violations = find_prefix_permanence_violations(base_inventory, head_inventory, repo=repo)
    if not violations:
        print("check-prefix-permanence: OK")
        return 0
    for violation in violations:
        print(
            f"[prefix-permanence] {violation.plugin_id} "
            f"({violation.plugin_name!r}): {violation.reason}"
        )
    return 1


def _handle_check_all(args: argparse.Namespace) -> int:
    repo = Path.cwd()

    if getattr(args, "staged", False):
        from scripts.marketplace_ci.validators import check_staged_parity

        # Fast pre-commit stage: compare the Git index only, never the
        # working tree — see check_staged_parity's own docstring for why.
        result = check_staged_parity(repo)
        for message in result.messages:
            print(f"[staged-parity] {message}")
        if result.exit_code == 0:
            print("check-all --staged: OK")
        if getattr(args, "json_output", None):
            payload = {"staged_parity": result.exit_code, "exit_code": result.exit_code}
            Path(args.json_output).write_text(
                json.dumps(payload, indent=2) + "\n", encoding="utf-8"
            )
        return result.exit_code

    # Full pre-push stage: by the time a push happens, the working tree is
    # assumed to already match the given committed ref (pre-push runs after
    # the commit(s) it's about to push, not mid-edit) — so this reuses the
    # same filesystem-based checks --committed's caller would otherwise get
    # from a plain `check-all`, without a separate checkout of that ref.
    committed_ref = getattr(args, "committed", None)
    if committed_ref:
        resolved = subprocess.run(
            ["git", "rev-parse", "--verify", committed_ref], cwd=repo, capture_output=True
        )
        if resolved.returncode != 0:
            print(f"check-all --committed: cannot resolve ref {committed_ref!r}", file=sys.stderr)
            return 2

    mirrors_rc = _handle_check_plugin_mirrors(args)
    exports_rc = _handle_check_codex_exports(args)
    prefixes_rc = _handle_check_prefixes(args)
    token_shapes_rc = _handle_check_token_shapes(args)
    git_grants_rc = _handle_check_git_output_grants(args)
    rcs = (mirrors_rc, exports_rc, prefixes_rc, token_shapes_rc, git_grants_rc)
    rc = 2 if 2 in rcs else (1 if any(rcs) else 0)

    if getattr(args, "json_output", None):
        payload = {
            "check_plugin_mirrors": mirrors_rc,
            "check_codex_exports": exports_rc,
            "check_prefixes": prefixes_rc,
            "check_token_shapes": token_shapes_rc,
            "check_git_output_grants": git_grants_rc,
            "exit_code": rc,
        }
        Path(args.json_output).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    return rc


def _handle_repair_all(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.conversion import plan_exports
    from scripts.marketplace_ci.registry import RegistryError
    from scripts.marketplace_ci.sync import (
        SyncError,
        SyncPlan,
        apply_hooks_merge_plan,
        apply_sync_plan,
        plan_external_hook_scripts_mirror,
        plan_hooks_merge,
        plan_settings_hooks_sync,
    )
    from scripts.marketplace_ci.sync_plan import plan_plugin_sync

    repo = Path.cwd()
    try:
        registry = _load_registry(repo)
    except RegistryError as exc:
        print(f"repair-all: {exc}", file=sys.stderr)
        return 2

    previous = _load_previous_registry(repo) if args.bootstrap else None
    rules_path = _repo_rules_path(repo)

    mirror_plan = plan_plugin_sync(
        repo, registry, previous=previous, bootstrap=args.bootstrap, repo_rules_path=rules_path
    )
    export_plan = plan_exports(repo, registry, previous=previous, bootstrap=args.bootstrap)
    hooks_plan = plan_hooks_merge(repo, registry)
    try:
        external_scripts_plan = plan_external_hook_scripts_mirror(repo, registry)
        settings_hooks_plan = plan_settings_hooks_sync(repo, hooks_plan)
    except SyncError as exc:
        print(f"repair-all: {exc}", file=sys.stderr)
        return 1

    all_actions = (
        *mirror_plan.actions,
        *export_plan.actions,
        *hooks_plan.actions,
        *external_scripts_plan.actions,
        *settings_hooks_plan.actions,
    )
    if not all_actions:
        print("repair-all: nothing to do")
        return 0

    _report("mirrors", mirror_plan.actions, repo)
    _report("exports", export_plan.actions, repo)
    _report("hooks", hooks_plan.actions, repo)
    _report("external-hook-scripts", external_scripts_plan.actions, repo)
    _report("settings-hooks", settings_hooks_plan.actions, repo)

    if args.bootstrap and not args.apply:
        print("repair-all: bootstrap plan printed above; re-run with --apply to execute")
        return 0

    try:
        mirror_result = apply_sync_plan(mirror_plan)
        export_result = apply_sync_plan(export_plan)
        hooks_result = apply_hooks_merge_plan(hooks_plan)
        external_scripts_result = apply_sync_plan(external_scripts_plan)
        settings_hooks_result = apply_sync_plan(SyncPlan(actions=settings_hooks_plan.actions))
    except SyncError as exc:
        print(f"repair-all: {exc}", file=sys.stderr)
        return 1

    applied_count = (
        len(mirror_result.applied)
        + len(export_result.applied)
        + len(hooks_result.applied)
        + len(external_scripts_result.applied)
        + len(settings_hooks_result.applied)
    )
    print(f"repair-all: applied {applied_count} action(s)")
    return 0


def _handle_check_pr(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.pr_policy import (
        TRUSTED_BOT_LOGINS,
        RealGitHubApi,
        actions_pin_bump_verified,
        codex_review_skip_allowed,
        commits_verified_from_trusted_bot,
        evaluate_pr_policy,
        python_quality_skip_allowed,
    )

    repo = Path.cwd()
    event_path = Path(args.event)
    try:
        event = json.loads(event_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"check-pr: cannot read event file {event_path}: {exc}", file=sys.stderr)
        return 2

    try:
        pr = event["pull_request"]
        title = pr["title"]
        body = pr.get("body") or ""
        user = pr["user"]["login"]
        base_repo = pr["base"]["repo"]
        owner = base_repo["owner"]["login"]
        full_name = base_repo["full_name"]
        base_sha = pr["base"]["sha"]
        head_sha = pr["head"]["sha"]
    except (KeyError, TypeError) as exc:
        print(f"check-pr: event file missing expected field: {exc}", file=sys.stderr)
        return 2

    template_path = repo / PR_TEMPLATE_RELATIVE_PATH
    template = template_path.read_text(encoding="utf-8") if template_path.is_file() else ""

    diff = subprocess.run(
        ["git", "diff", "-z", "--name-only", "--no-renames", f"{base_sha}...{head_sha}"],
        cwd=repo,
        capture_output=True,
    )
    if diff.returncode != 0:
        # A failed diff must never silently substitute an empty path list:
        # check_merge_rights (pr_policy.py) treats "no CODEOWNERS match" as
        # a fall-through to the more permissive collaborator-permission
        # branch -- an empty changed_paths list gets exactly that fallback
        # for free, the same fail-open shape a security review flagged for
        # the C-quoted-path parsing bug this function's own -z fix closes.
        print(f"check-pr: git diff {base_sha!r}...{head_sha!r} failed", file=sys.stderr)
        return 2
    changed_paths = _split_nul_delimited_paths(diff.stdout)

    api = RealGitHubApi(owner=owner, user=user, full_name=full_name, repo=repo)
    bot_commits_verified = user.lower() in TRUSTED_BOT_LOGINS and commits_verified_from_trusted_bot(
        full_name, pr.get("number"), head_sha, pr.get("commits")
    )
    # Read only for a verified bot PR: it makes git and GitHub API calls.
    actions_pins_verified = bot_commits_verified and actions_pin_bump_verified(
        repo, base_sha, head_sha, changed_paths
    )
    result = evaluate_pr_policy(
        api,
        title=title,
        body=body,
        template=template,
        changed_paths=changed_paths,
        bot_commits_verified=bot_commits_verified,
        actions_pins_verified=actions_pins_verified,
    )

    for label, check in (("title", result.title), ("template", result.template)):
        status = "PASS" if check.passed else "FAIL"
        suffix = f" - {check.reason}" if check.reason else ""
        print(f"check-pr [{label}]: {status}{suffix}")
    for label, rights in (
        ("pr-privilege", result.pr_privilege),
        ("merge-privilege", result.merge_privilege),
    ):
        status = "PASS" if rights.allowed else "FAIL"
        suffix = f" - {rights.reason}" if rights.reason else ""
        print(f"check-pr [{label}]: {status}{suffix}")

    if args.python_quality_skip_output:
        # Written only on a passing policy result, so a failed Hygiene job never
        # carries a "skip" value; the workflow also trusts it only when Hygiene
        # succeeded.
        skip = result.passed and python_quality_skip_allowed(
            user, changed_paths, bot_commits_verified=bot_commits_verified
        )
        print(f"check-pr [python-quality-skip]: {'YES' if skip else 'NO'}")
        with open(args.python_quality_skip_output, "a", encoding="utf-8") as out:
            out.write(f"skip_python_quality={'true' if skip else 'false'}\n")

    if args.codex_review_skip_output:
        # Same rule as the python-quality skip above: written only on a passing
        # policy result, and trusted by publish only when Hygiene succeeded.
        skip = result.passed and codex_review_skip_allowed(
            user,
            changed_paths,
            bot_commits_verified=bot_commits_verified,
            actions_pins_verified=actions_pins_verified,
        )
        print(f"check-pr [codex-review-skip]: {'YES' if skip else 'NO'}")
        with open(args.codex_review_skip_output, "a", encoding="utf-8") as out:
            out.write(f"skip_codex_review={'true' if skip else 'false'}\n")

    return 0 if result.passed else 1


def _handle_handle_post_edit(args: argparse.Namespace) -> int:
    """Reads Claude Code's PostToolUse hook JSON from stdin, returns Claude
    hook JSON on stdout. Never raises and never exits non-zero — a sync
    failure is reported via `systemMessage`, matching this hook's own
    `onFailure: continue` posture (report and fall back to pre-commit, never block
    the turn)."""
    from scripts.marketplace_ci.registry import RegistryError
    from scripts.marketplace_ci.sync import SyncError
    from scripts.marketplace_ci.validators import run_post_edit

    repo = Path.cwd()
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        print("{}")
        return 0

    file_path = (payload.get("tool_input") or {}).get("file_path")
    if not file_path:
        print("{}")
        return 0

    try:
        rel_path = Path(file_path).resolve().relative_to(repo.resolve()).as_posix()
    except ValueError:
        print("{}")  # edit outside this repo; not our concern
        return 0

    try:
        result = run_post_edit(repo, rel_path)
    except (RegistryError, SyncError) as exc:
        print(json.dumps({"systemMessage": f"marketplace-ci post-edit sync failed: {exc}"}))
        return 0

    if result.changed:
        print(json.dumps({"systemMessage": f"marketplace-ci: synced {', '.join(result.changed)}"}))
    else:
        print("{}")
    return 0


def _handle_run_delta_structural_checks(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.git_state import ChangedPath
    from scripts.marketplace_ci.review import run_delta_structural_checks

    repo = Path.cwd()
    changed = tuple(ChangedPath(status="M", old_path=p, new_path=p) for p in args.changed)
    findings = run_delta_structural_checks(repo, changed)
    if not findings:
        print("run-delta-structural-checks: OK")
        return 0
    for finding in findings:
        print(f"[structural] {finding.operation}: {finding.path} - {finding.reason}")
    return 1


def _handle_prepare_reviewer_instruction(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.review import prepare_reviewer_instruction

    repo = Path.cwd()
    try:
        prepare_reviewer_instruction(
            args.agent, base_sha=args.base_sha, out=Path(args.out), repo=repo
        )
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    print(f"prepare-reviewer-instruction: wrote {args.out}")
    return 0


def _handle_prepare_review(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.git_state import ChangedPath
    from scripts.marketplace_ci.review import derive_review_scope

    changed = tuple(ChangedPath(status="M", old_path=p, new_path=p) for p in args.changed)
    # No cross-component dependency graph exists yet in this plan; an empty
    # index is an honest default, not a silent omission — see review.py's
    # derive_review_scope docstring and design v4's own scoping notes.
    scope = derive_review_scope(changed, {})
    payload = {
        "mode": scope.mode,
        "structural_check": scope.structural_check,
        "validate": list(scope.validate),
        "audit": list(scope.audit),
        "paths": list(scope.paths),
    }
    output = json.dumps(payload, indent=2)
    if args.json_output:
        Path(args.json_output).write_text(output + "\n", encoding="utf-8")
    print(output)
    return 0


def _handle_check_review_output(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.review import ReviewOutputError, validate_review_output

    path = Path(args.file)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"check-review-output: cannot read {path}: {exc}", file=sys.stderr)
        return 2
    try:
        result = validate_review_output(data)
    except ReviewOutputError as exc:
        print(f"check-review-output: {exc}", file=sys.stderr)
        return 1
    print(
        f"check-review-output: OK ({len(result.findings)} finding(s), blocking={result.blocking})"
    )
    return 0


def _handle_check_bypass(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.review import check_bypass, parse_attestation_marker

    event_path = Path(args.event)
    try:
        data = json.loads(event_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"check-bypass: cannot read event file {event_path}: {exc}", file=sys.stderr)
        return 2

    try:
        label_event = {"actor": data["actor"], "sha": data["head_sha"]}
    except KeyError as exc:
        print(f"check-bypass: event file missing expected field: {exc}", file=sys.stderr)
        return 2

    raw_comments = data.get("comments", [])
    permission = data.get("permission")
    parsed_comments = [
        marker for body in raw_comments if (marker := parse_attestation_marker(body)) is not None
    ]
    result = check_bypass(label_event, parsed_comments, permission=permission)
    status = "ALLOWED" if result.allowed else "DENIED"
    suffix = f" - {result.reason}" if result.reason else ""
    print(f"check-bypass: {status}{suffix}")
    return 0 if result.allowed else 1


def _handle_resolve_attested_actor(args: argparse.Namespace) -> int:
    from scripts.marketplace_ci.review import attestation_candidates, resolve_attested_actor

    path = Path(args.comments_with_login)
    try:
        comments = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"resolve-attested-actor: cannot read {path}: {exc}", file=sys.stderr)
        return 2

    if not isinstance(comments, list) or not all(
        isinstance(c, dict) and isinstance(c.get("body", ""), str) for c in comments
    ):
        print(
            f"resolve-attested-actor: {path} must contain a JSON array of {{login, body}} objects",
            file=sys.stderr,
        )
        return 2

    if args.list_candidates:
        # Distinct attesting logins in first-seen order, one per line, so the
        # caller can look up each one's live permission before resolving.
        logins = list(dict.fromkeys(attestation_candidates(comments, args.head_sha)))
        if not logins:
            return 1
        print("\n".join(logins))
        return 0

    permissions = None
    if args.permissions is not None:
        permissions_path = Path(args.permissions)
        try:
            permissions = json.loads(permissions_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            print(f"resolve-attested-actor: cannot read {permissions_path}: {exc}", file=sys.stderr)
            return 2
        if not isinstance(permissions, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in permissions.items()
        ):
            print(
                f"resolve-attested-actor: {permissions_path} must contain a JSON object of "
                "login -> permission strings",
                file=sys.stderr,
            )
            return 2

    actor = resolve_attested_actor(comments, args.head_sha, permissions)
    if actor is None:
        return 1
    print(actor)
    return 0


def _ci_review_delta(
    args: argparse.Namespace, repo: Path, changed, base_sha: str, pr_head: str | None = None
):
    """The part of the PR delta CI sends to the Codex reviewers (issue #639): without
    --ci-delta, all of it but the issue drafts (the local parity review, issue #653). With it,
    the delta minus the CI-excluded paths, narrowed to what changed since --anchor-sha when one
    is given; no anchor means no earlier run reviewed this PR, so the whole (excluded) delta is
    used. `pr_head`, on a merge ref (HEAD^2), with --pr-base-sha: a path that changed since the
    anchor in that frame, where compute-scope's carry releases a file's findings, is kept too,
    so a file a branch update changed only there is reviewed again rather than released
    unreviewed."""
    from scripts.marketplace_ci.review import (
        exclude_from_ci_review,
        exclude_issue_drafts,
        narrow_to_unreviewed,
    )

    if not getattr(args, "ci_delta", False):
        return exclude_issue_drafts(changed)

    keep_tests = getattr(args, "review_exclusions", "codex") == "claude"
    changed = exclude_from_ci_review(repo, changed, base_sha, keep_tests=keep_tests)
    anchor = getattr(args, "anchor_sha", "")
    if anchor:
        kept = narrow_to_unreviewed(repo, changed, base_sha, anchor)
        pr_base = getattr(args, "pr_base_sha", "")
        if pr_head and pr_base:
            in_pr_frame = narrow_to_unreviewed(repo, changed, pr_base, anchor, pr_head)
            kept = (*kept, *(cp for cp in in_pr_frame if cp not in kept))
        changed = kept
    return changed


def _first_run(args: argparse.Namespace) -> bool:
    """Codex R3/R4: a CI run without an anchor is the first run, which alone escalates a
    governance path to the full reviewer set. A failed anchor lookup leaves no anchor and counts
    as a first run too (R5's accepted residual). Outside CI (the local parity review) always."""
    return not (getattr(args, "ci_delta", False) and getattr(args, "anchor_sha", ""))


class _UnreadableError(Exception):
    """A read the publish re-check depends on failed (R19: fail closed, `--strict`)."""


def _not_found(result: subprocess.CompletedProcess) -> bool:
    """`gh api` answered 404 (verified: exit 1, stderr ending `(HTTP 404)`): the issue or account
    does not exist, which is an answer, not a failed read."""
    return result.returncode != 0 and (result.stderr or "").rstrip().endswith("(HTTP 404)")


def _issue_is_open(repo: str, number: int, gh: str = "gh", strict: bool = False) -> bool:
    """True only for an open issue (not a pull request) of `repo`, read through `gh api`. With
    `strict`, a read that fails raises _UnreadableError instead of counting as not open; an issue
    that does not exist (404) still counts as not open, so its waiver is listed as lapsed."""
    result = subprocess.run(
        [gh, "api", f"repos/{repo}/issues/{number}", "--jq", "[.state, (.pull_request != null)]"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        if strict and not _not_found(result):
            raise _UnreadableError(f"cannot read issue #{number}")
        return False
    try:
        state, is_pr = json.loads(result.stdout)
    except (ValueError, TypeError):
        if strict:
            raise _UnreadableError(f"cannot read issue #{number}") from None
        return False
    return state == "open" and is_pr is False


def _waiver_hint(rule: str, path: str, line: int, fingerprint: str | None = None) -> str:
    """The waiver line a summary prints for one blocking finding, with the flagged line's
    fingerprint when it is known (R7). A path with whitespace cannot be named in a waiver line
    (the parser takes the path as one space-free token), so that finding gets a note instead of
    a line that would not match it."""
    if any(ch.isspace() for ch in path):
        return f"{rule} {path}:{line}: cannot be waived, its path contains whitespace"
    mark = f" @{fingerprint}" if fingerprint else ""
    return f"- {rule} {path}:{line}{mark} – accepted|residual|deferred #<issue>|refuted"


def _tracked_issue_records(repo: str, numbers, gh: str = "gh") -> list[dict]:
    """R18: each declared open tracked issue's number, title and summary, read through `gh api`.
    An issue whose text cannot be read is still listed, with an empty title and summary: the
    text only briefs the reviewers, it never decides what blocks."""
    from scripts.marketplace_ci.review import tracked_issue_record

    records = []
    for number in numbers:
        fetched = subprocess.run(
            [gh, "api", f"repos/{repo}/issues/{number}", "--jq", "[.title, .body]"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        title = body = None
        if fetched.returncode == 0:
            try:
                title, body = json.loads(fetched.stdout)
            except (ValueError, TypeError):
                title = body = None
        records.append(tracked_issue_record(number, title, body))
    return records


def _confirmed_waivers(
    repo: str, pr_number: str, gh: str = "gh", strict: bool = False
) -> set[tuple[str, str, str]]:
    """The waiver keys confirmed in the pull request's comments by a user whose role is maintain
    or admin (R7), read through `gh api`. A comment edited after it was posted confirms nothing,
    since a user with write access can edit another user's comment. Anything that cannot be read
    confirms nothing, so a waiver that needs a confirmation keeps blocking (fail closed). With
    `strict` (the publish re-check, R19), a comments or role read that fails raises
    _UnreadableError instead; a role read answering 404 (no such user) still confirms nothing."""
    from scripts.marketplace_ci.review import parse_confirmations

    if not (
        re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo or "")
        and re.fullmatch(r"[1-9][0-9]*", pr_number or "")
    ):
        return set()
    listed = subprocess.run(
        [
            gh,
            "api",
            "--paginate",
            f"repos/{repo}/issues/{pr_number}/comments",
            "--jq",
            '.[] | select(.user.type == "User" and .created_at == .updated_at)'
            " | {login: .user.login, body: .body}",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if listed.returncode != 0:
        if strict:
            raise _UnreadableError("cannot read the pull request's comments")
        return set()
    by_login: dict[str, set[tuple[str, str, str]]] = {}
    for raw in listed.stdout.splitlines():
        try:
            comment = json.loads(raw)
        except ValueError:
            if strict:
                raise _UnreadableError("cannot read the pull request's comments") from None
            return set()
        login, body = comment.get("login"), comment.get("body")
        if not (isinstance(login, str) and re.fullmatch(r"[A-Za-z0-9-]{1,39}", login)):
            continue
        keys = parse_confirmations(body if isinstance(body, str) else "")
        if keys:
            by_login.setdefault(login, set()).update(keys)
    confirmed: set[tuple[str, str, str]] = set()
    for login, keys in by_login.items():
        permission = subprocess.run(
            [gh, "api", f"repos/{repo}/collaborators/{login}/permission", "--jq", ".role_name"],
            capture_output=True,
            text=True,
        )
        # A user that does not exist (404) is not a maintainer, so its comment confirms nothing.
        if permission.returncode != 0 and strict and not _not_found(permission):
            raise _UnreadableError(f"cannot read the role of {login}")
        # `role_name`, not `permission`: the latter reports a maintain user as `write`.
        if permission.returncode == 0 and permission.stdout.strip() in ("maintain", "admin"):
            confirmed |= keys
    return confirmed


def _handle_fetch_accepted_findings(args: argparse.Namespace) -> int:
    """Everything R7's waivers need from GitHub, written as one JSON file so the step that runs
    the reviewers needs no token (R17): the pull request body's `## Accepted Review Findings`
    section only (or `--body-file`, the local list before a pull request exists), the open
    issues its `deferred` lines name, and the waiver keys a maintainer confirmed in a comment.
    Exits 2 when the body cannot be read, and with `--strict` (the publish re-check, R19: fail
    closed) also when an issue state, the comments or a commenter's role cannot be read."""
    from scripts.marketplace_ci.review import _section_text, read_waiver_section

    has_pr = bool(
        re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo or "")
        and re.fullmatch(r"[1-9][0-9]*", args.pr_number or "")
    )
    strict = bool(getattr(args, "strict", False))
    if strict and (args.body_file or not has_pr):
        print("fetch-accepted-findings: --strict needs --repo and --pr-number", file=sys.stderr)
        return 2
    if args.body_file:
        try:
            body = Path(args.body_file).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(f"fetch-accepted-findings: cannot read {args.body_file}: {exc}", file=sys.stderr)
            return 2
        # The local list (R17) is the section's lines alone; read it as that section.
        if _section_text(body) is None:
            body = "## Accepted Review Findings\n" + body
    elif has_pr:
        fetched = subprocess.run(
            [args.gh, "api", f"repos/{args.repo}/pulls/{args.pr_number}", "--jq", '.body // ""'],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if fetched.returncode != 0:
            print("fetch-accepted-findings: cannot read the pull request body", file=sys.stderr)
            return 2
        body = fetched.stdout
    else:
        print(
            "fetch-accepted-findings: give --body-file or --repo and --pr-number", file=sys.stderr
        )
        return 2
    open_issues: list[int] = []

    # Passed only when set, so the run-start read calls the helpers exactly as before.
    strict_kw = {"strict": True} if strict else {}

    def issue_is_open(n: int) -> bool:
        is_open = bool(args.repo) and _issue_is_open(args.repo, n, args.gh, **strict_kw)
        if is_open:
            open_issues.append(n)
        return is_open

    try:
        tracked = read_waiver_section(body, issue_is_open).tracked
        confirmed = (
            sorted(_confirmed_waivers(args.repo, args.pr_number, args.gh, **strict_kw))
            if has_pr
            else []
        )
    except _UnreadableError as exc:
        print(f"fetch-accepted-findings: {exc}", file=sys.stderr)
        return 2
    # Keep only the section, not the whole body: the file is uploaded as an artifact, which would
    # keep text a later edit removes from the body. Every reader re-extracts the same section.
    section = _section_text(body)
    payload = {
        "body": "" if section is None else "## Accepted Review Findings" + section,
        "open_issues": sorted(set(open_issues)),
        "confirmed": [list(key) for key in confirmed],
        "tracked_issues": _tracked_issue_records(args.repo, tracked, args.gh),
    }
    Path(args.output).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return 0


def _load_accepted_findings(path: str):
    """The body, open-issue check and confirmed keys `fetch-accepted-findings` wrote. Raises
    ValueError on anything malformed, which the caller turns into a failed run."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not a fetch-accepted-findings result")
    body, issues, confirmed = data.get("body"), data.get("open_issues"), data.get("confirmed")
    if not (
        isinstance(body, str)
        and isinstance(issues, list)
        and all(isinstance(n, int) and not isinstance(n, bool) for n in issues)
        and isinstance(confirmed, list)
        and all(
            isinstance(key, list) and len(key) == 3 and all(isinstance(k, str) for k in key)
            for key in confirmed
        )
    ):
        raise ValueError(f"{path} is not a fetch-accepted-findings result")
    return body, set(issues), {tuple(key) for key in confirmed}


def _handle_recheck_waivers(args: argparse.Namespace) -> int:
    """R19: re-check every waiver the given result files applied, and every waiver a result says
    it briefed to its reviewers, against `--accepted-findings`, read when the result is
    published. Prints one line per waiver that no longer holds. Exits 0 when all hold, 1 when one
    does not, 2 when an input cannot be read (the caller blocks)."""
    from scripts.marketplace_ci.review import (
        read_waiver_section,
        recheck_applied_waivers,
        recheck_briefed_waivers,
    )

    try:
        body, open_issues, confirmed = _load_accepted_findings(args.accepted_findings)
    except (OSError, ValueError) as exc:
        print(f"recheck-waivers: cannot read the accepted findings: {exc}", file=sys.stderr)
        return 2
    section = read_waiver_section(body, open_issues.__contains__)
    notes: list[str] = []
    for path in args.result:
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"recheck-waivers: cannot read {path}: {exc}", file=sys.stderr)
            return 2
        # A codex-review result holds its findings in `findings`; the carried list is bare. Only a
        # `could_not_run` result may lack them (it fails the policy result on its own).
        briefed: object = []
        if isinstance(data, dict):
            entries = data.get("findings")
            if entries is None and data.get("status") == "could_not_run":
                entries = []
            briefed = data.get("briefed_waivers", [])
        else:
            entries = data
        if not isinstance(entries, list) or not isinstance(briefed, list):
            print(f"recheck-waivers: {path} has no list of findings", file=sys.stderr)
            return 2
        notes.extend(recheck_applied_waivers(entries, section, confirmed.__contains__))
        notes.extend(recheck_briefed_waivers(briefed, section))
    for note in dict.fromkeys(notes):
        print(f"lapsed: {note}")
    return 1 if notes else 0


def _handle_narrow_accepted_findings(args: argparse.Namespace) -> int:
    """R19 for the Claude delta review: write the accepted findings that both `--start` and
    `--fresh` (both `fetch-accepted-findings` output) hold. Exits 2 when either cannot be read."""
    from scripts.marketplace_ci.review import narrow_accepted_findings

    payloads = []
    for path in (args.start, args.fresh):
        try:
            _load_accepted_findings(path)
            _load_tracked_issues(path)
            payloads.append(json.loads(Path(path).read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            print(f"narrow-accepted-findings: cannot read {path}: {exc}", file=sys.stderr)
            return 2
    narrowed = narrow_accepted_findings(payloads[0], payloads[1])
    Path(args.output).write_text(json.dumps(narrowed, indent=2) + "\n", encoding="utf-8")
    return 0


def _load_tracked_issues(path: str) -> list[dict]:
    """The tracked issues' records `fetch-accepted-findings` wrote (R18); none in a file written
    before them. Raises ValueError on a malformed list."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    records = data.get("tracked_issues", []) if isinstance(data, dict) else None
    if not (
        isinstance(records, list)
        and all(
            isinstance(r, dict)
            and isinstance(r.get("number"), int)
            and not isinstance(r.get("number"), bool)
            and isinstance(r.get("title"), str)
            and isinstance(r.get("summary"), str)
            for r in records
        )
    ):
        raise ValueError(f"{path} has no usable tracked issues")
    return records


def _handle_list_prior_findings(args: argparse.Namespace) -> int:
    """R20: the anchor run's own findings, cleaned, as the JSON list `run-codex-review
    --prior-findings` briefs its reviewers with. Exits 2 without writing when the anchor result
    cannot be read; the caller then goes without the briefing."""
    from scripts.marketplace_ci.review import prior_findings

    try:
        records = prior_findings(json.loads(Path(args.anchor_result).read_text(encoding="utf-8")))
        Path(args.json_output).write_text(json.dumps(records) + "\n", encoding="utf-8")
    except (OSError, ValueError, RecursionError) as exc:
        print(f"list-prior-findings: {type(exc).__name__}", file=sys.stderr)
        return 2
    print(f"prior-round findings: {len(records)}")
    return 0


def _load_prior_findings(path: str) -> list:
    """The records `list-prior-findings` wrote, or none, with a note, when there is no readable
    list: the briefing only adds context, so a review without it is the review without R20. The
    file is removed once read; a briefed reviewer's instruction file still holds its part (R20)."""
    try:
        text = Path(path).read_text(encoding="utf-8")
        Path(path).unlink()
        records = json.loads(text)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"run-codex-review: no prior-round briefing ({type(exc).__name__})", file=sys.stderr)
        return []
    if not isinstance(records, list):
        print("run-codex-review: no prior-round briefing (not a list)", file=sys.stderr)
        return []
    print(f"run-codex-review: prior-round findings read: {len(records)}", file=sys.stderr)
    return records


def _waiver_report(malformed, notes) -> list[str]:
    """Summary lines for waiver lines that were not applied and waivers that matched a finding
    but could not apply (R7: reported, never silently ignored)."""
    lines = [f"not applied: {text} ({why})" for text, why in malformed]
    lines.extend(notes)
    return lines


def _append_step_summary(title: str, lines: Sequence[str]) -> None:
    """Add a fenced block to the GitHub job summary, when there is one."""
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary or not lines:
        return
    text = "\n".join(lines)
    # A fence longer than any backtick run in the lines (PR-author text), so none can close it.
    fence = "`" * max([3, *(len(run) + 1 for run in re.findall(r"`+", text))])
    with open(summary, "a", encoding="utf-8") as handle:
        handle.write(f"### {title}\n{fence}\n{text}\n{fence}\n")


def _handle_carry_findings(args: argparse.Namespace) -> int:
    """The anchor run's blocking findings that still block (issue #639, R7), written as JSON
    `{"count": N, "carried": [...]}`. Each carried finding is printed with the waiver line that
    would accept it. Exits 0 on a decision, 2 when the inputs cannot be read (the caller must
    treat that as blocking)."""
    from scripts.marketplace_ci.review import (
        CarryError,
        briefable_tracked,
        carry_findings,
        read_waiver_section,
    )

    carried: list[dict] = []
    waived: list[dict] = []
    report: list[str] = []
    if args.anchor_sha:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo):
            print(f"carry-findings: bad --repo {args.repo!r}", file=sys.stderr)
            return 2
        try:
            anchor_result = json.loads(Path(args.anchor_result).read_text(encoding="utf-8"))
            body = Path(args.pr_body_file).read_text(encoding="utf-8")
        except (OSError, ValueError) as exc:
            print(f"carry-findings: cannot read inputs: {exc}", file=sys.stderr)
            return 2

        looked_up: dict[int, bool] = {}

        def issue_is_open(n: int) -> bool:
            # The section is parsed twice (carry and report); look each issue up once.
            if n not in looked_up:
                looked_up[n] = _issue_is_open(args.repo, n)
            return looked_up[n]

        confirmations: set[tuple[str, str, str]] | None = None

        def confirmed(key: tuple[str, str, str]) -> bool:
            nonlocal confirmations
            if confirmations is None:
                confirmations = _confirmed_waivers(args.repo, args.pr_number)
            return key in confirmations

        # R18: as on the fresh path, a tracked issue applies only while its text can be read.
        declared = read_waiver_section(body, issue_is_open).tracked
        readable = (
            briefable_tracked(_tracked_issue_records(args.repo, declared)) if declared else ()
        )
        try:
            outcome = carry_findings(
                Path.cwd(),
                args.base_sha,
                args.anchor_sha,
                anchor_result,
                body,
                issue_is_open,
                confirmed,
                readable,
            )
        except CarryError as exc:
            print(f"carry-findings: {exc}", file=sys.stderr)
            return 2
        carried, waived = list(outcome.blocking), list(outcome.waived)
        report = _waiver_report(read_waiver_section(body, issue_is_open).malformed, outcome.notes)
    # Waived carried findings travel with the blocking ones, so the merge records them as waived
    # and they block again once their waiver line is removed; `count` is the blocking ones.
    payload = {"count": len(carried), "carried": [*carried, *waived]}
    Path(args.json_output).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    for f in carried:
        print(_waiver_hint(f["rule"], f["path"], f["line"], f.get("fingerprint")))
    for line in report:
        print(line)
    print(f"carried blocking findings: {len(carried)}; waived: {len(waived)}")
    return 0


def _handle_merge_carried_findings(args: argparse.Namespace) -> int:
    """Add compute-scope's carried findings (R7) to this run's `codex-review-result` as blocking
    findings, so they still carry when a later run takes this run as its anchor. Exits 0 when
    nothing was added, 1 when the result now blocks, and 2 when the merge cannot be done: the
    result is then rewritten as `could_not_run`, which no later run takes as its anchor. Both
    results name this run's PR head and attempt, which the anchor lookup matches against the run."""
    from scripts.marketplace_ci.review import CarryError, merge_carried_findings

    out = Path(args.result)
    stamp: dict = {}
    if re.fullmatch(r"[0-9a-f]{40}", args.head_sha) and re.fullmatch(
        r"[1-9][0-9]*", args.run_attempt
    ):
        stamp = {"head_sha": args.head_sha, "run_attempt": int(args.run_attempt)}
    try:
        if not stamp:
            raise CarryError("no usable --head-sha or --run-attempt")
        result = json.loads(out.read_text(encoding="utf-8"))
        carried = json.loads(Path(args.carried).read_text(encoding="utf-8") or "null")
        merged = merge_carried_findings(result, carried, args.carried_count)
    except (OSError, ValueError, CarryError) as exc:
        print(f"merge-carried-findings: {exc}", file=sys.stderr)
        failure = {
            "status": "could_not_run",
            "blocking": True,
            "error": "the carried findings could not be added to this result",
            **stamp,
        }
        out.write_text(json.dumps(failure, indent=2) + "\n", encoding="utf-8")
        return 2
    merged.update(stamp)
    out.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    print(f"carried findings added to the review result: {merged['carried_findings']}")
    return 1 if merged["carried_findings"] else 0


def _handle_check_scope_bypass(args: argparse.Namespace) -> int:
    """Automatic, scope-derived counterpart to check-bypass's manual
    SHA-bound attestation: computes whether the diff since --base-sha has
    nothing for any Codex reviewer to look at (is_bypass_eligible), then
    requires --before/--after (only present on a `synchronize` event) to
    positively confirm this push didn't absorb new commits from the base
    branch before ever reporting eligible=True. Both missing -- any event
    other than `synchronize` (opened/reopened/edited/labeled), none of
    which reliably prove no rebase happened since the PR's last synchronize
    -- fails closed to eligible=False, the same as a detected rebase. A
    security review found the earlier "only check if both happen to be
    given" version silently skippable: editing the PR title after a rebase
    push re-ran this check with no before/after and reported eligible=True
    again, defeating the rebase carve-out entirely. Exits 0 on a computed
    decision (bypass_eligible in the JSON payload either way), 2 only on an
    infrastructure failure the caller must treat as not-eligible.

    With --ci-delta (CI, issue #639) the scope is the CI-narrowed delta and the
    before/after rebase check is dropped: by the maintainer's decision, commits a
    rebase absorbs from the base are out of scope, and narrow_to_unreviewed already
    compares the PR's own changes, not the base's."""
    from scripts.marketplace_ci.review import (
        PrDeltaError,
        compute_pr_delta,
        derive_review_scope,
        is_bypass_eligible,
        rebase_onto_base_absorbed,
    )

    repo = Path.cwd()
    base_sha = args.base_sha

    resolved = subprocess.run(
        ["git", "rev-parse", "--verify", f"{base_sha}^{{commit}}"], cwd=repo, capture_output=True
    )
    if resolved.returncode != 0:
        print(f"check-scope-bypass: cannot resolve base SHA {base_sha!r}", file=sys.stderr)
        return 2

    try:
        changed = compute_pr_delta(repo, base_sha)
    except PrDeltaError as exc:
        print(f"check-scope-bypass: {exc}", file=sys.stderr)
        return 2

    review_delta = _ci_review_delta(args, repo, changed, base_sha)
    if args.emit_review_paths:
        _emit_review_paths(args, repo, review_delta)
    if args.review_exclusions == "claude":
        # The Claude review needs only the paths: bypass eligibility (and the deterministic checks
        # it can run over the whole PR delta) is a Codex decision, so it is not computed here.
        return 0
    scope = derive_review_scope(review_delta, {}, first_run=_first_run(args))
    eligible = is_bypass_eligible(scope)
    reason = f"mode={scope.mode}, validate={len(scope.validate)}, audit={len(scope.audit)}"

    if eligible and not args.ci_delta:
        if not (args.before and args.after):
            eligible = False
            reason = (
                "no before/after SHA available to confirm this push is rebase-free "
                "(only present on a synchronize event) -- failing closed"
            )
        elif rebase_onto_base_absorbed(
            base_sha=base_sha, before=args.before, after=args.after, repo=repo
        ):
            eligible = False
            reason = (
                "rebase onto base branch absorbed new commits this push, or before/after "
                "could not be resolved -- full review required either way"
            )

    if eligible and args.ci_delta:
        # R13: only the reviewer dispatch is narrowed. Skipping codex-review would also skip the
        # deterministic checks, so the skip holds only while they find nothing blocking.
        try:
            blocked = _deterministic_checks_block(repo, base_sha)
        except Exception as exc:  # fail closed: a check that crashed is not a clean pass
            eligible = False
            reason = f"the deterministic checks could not run ({exc!r}) -- failing closed"
        else:
            if blocked:
                eligible = False
                reason = (
                    f"the deterministic checks block on the whole PR delta ({blocked}) -- "
                    "codex-review must run them"
                )

    payload = {"bypass_eligible": eligible, "mode": scope.mode, "reason": reason}
    output_text = json.dumps(payload, indent=2)
    if args.json_output:
        Path(args.json_output).write_text(output_text + "\n", encoding="utf-8")
    print(output_text)
    return 0


def _emit_review_paths(args: argparse.Namespace, repo: Path, review_delta) -> None:
    """The reviewed delta as JSON for the Claude review (its R3, R4, R5): each entry's status,
    path and whether it is gate-critical (plus old_path for a rename), and how the anchor was
    treated: "none" (the whole delta), "narrowed" (only what changed since the anchor) or
    "unresolved" (the anchor cannot be fetched here: nothing)."""
    from scripts.marketplace_ci.review import anchor_resolved, is_gate_critical

    anchor = args.anchor_sha if args.ci_delta else ""
    entries = []
    for cp in review_delta:
        sides = [p for p in (cp.old_path, cp.new_path) if p is not None]
        entry = {
            "status": cp.status,
            "path": cp.new_path or cp.old_path,
            "gate_critical": any(is_gate_critical(p) for p in sides),
        }
        if cp.status == "R":
            entry["old_path"] = cp.old_path
        entries.append(entry)
    payload = {
        "anchor_sha": anchor,
        "anchor_status": (
            ("narrowed" if anchor_resolved(repo, anchor) else "unresolved") if anchor else "none"
        ),
        "paths": sorted(entries, key=lambda e: e["path"]),
    }
    Path(args.emit_review_paths).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _handle_claude_review_settings(args: argparse.Namespace) -> int:
    """Claude review R8 and R10, from the repository variables in the environment. Appends
    switched_off, model and pass_minutes to --github-output; exits 2 on an invalid value."""
    from scripts.marketplace_ci.claude_review import SettingsError, review_settings

    try:
        settings = review_settings(
            os.environ.get("CLAUDE_CI_REVIEW_BYPASS", ""),
            os.environ.get("CLAUDE_KIT_REVIEW_MODEL", ""),
            os.environ.get("CLAUDE_KIT_REVIEW_TIMEOUT_MS", ""),
        )
    except SettingsError as exc:
        print(f"::error::{exc}")
        return 2
    if settings.switched_off:
        print("::notice::the Claude delta review is switched off (CLAUDE_CI_REVIEW_BYPASS=1)")
    with open(args.github_output, "a", encoding="utf-8") as out:
        out.write(f"switched_off={'true' if settings.switched_off else 'false'}\n")
        out.write(f"model={settings.model}\n")
        out.write(f"pass_minutes={settings.pass_minutes}\n")
    return 0


def _handle_claude_review_prompts(args: argparse.Namespace) -> int:
    """Claude review R5: the general prompt when the general pass has paths to review, and the
    security prompt when the security pass's delta (--security-scope, R3's own anchor; --scope
    when omitted) has a gate-critical path, from the base SHA's template, REVIEW.md and
    security-reviewer instructions. Appends general= and security=true|false to
    --github-output."""
    from scripts.marketplace_ci.claude_review import (
        build_prompt,
        needs_security_pass,
        prompt_values,
    )

    scope = json.loads(Path(args.scope).read_text(encoding="utf-8"))
    template = Path(args.template).read_text(encoding="utf-8")
    review_md = Path(args.review_md).read_text(encoding="utf-8")
    security_md = Path(args.security_md).read_text(encoding="utf-8")
    security_scope = (
        json.loads(Path(args.security_scope).read_text(encoding="utf-8"))
        if args.security_scope is not None
        else scope
    )
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    needed = {"general": bool(scope["paths"]), "security": needs_security_pass(security_scope)}
    scopes = {"general": scope, "security": security_scope}
    accepted = ""
    if args.accepted_findings:
        from scripts.marketplace_ci.review import (
            locate_fingerprint,
            read_waiver_section,
            render_accepted_findings_briefing,
            render_tracked_issues_briefing,
        )

        body, open_issues, _ = _load_accepted_findings(args.accepted_findings)
        waivers = read_waiver_section(body, open_issues.__contains__).waivers
        # Issue #814: a waiver is briefed only while its flagged line is still at the head.
        head_prints: dict[str, list[str] | None] = {}
        accepted = render_accepted_findings_briefing(
            waivers,
            lambda path, fp, near: locate_fingerprint(
                Path.cwd(), args.head_sha, path, fp, near, head_prints
            ),
        )
        # R18: the declared open tracked issues, in the same slot.
        tracked = render_tracked_issues_briefing(_load_tracked_issues(args.accepted_findings))
        accepted = "\n\n".join(p for p in (accepted, tracked) if p)
    for name in ("general", "security"):
        if needed[name]:
            # The security pass is never told what was accepted (R7: its findings need a
            # maintainer's confirmation to be waived).
            values = prompt_values(
                scopes[name],
                review_md,
                security_md,
                name,
                args.base_sha,
                args.head_sha,
                accepted if name == "general" else "",
            )
            (out_dir / f"{name}.md").write_text(build_prompt(template, values), encoding="utf-8")
    with open(args.github_output, "a", encoding="utf-8") as out:
        for name in ("general", "security"):
            out.write(f"{name}={'true' if needed[name] else 'false'}\n")
    return 0


def _handle_claude_review_patch(args: argparse.Namespace) -> int:
    """Claude review R5: the pull request's own patch for the reviewed paths, which the review job
    places in the checkout for Claude to read. Exits 2 when git cannot build it."""
    from scripts.marketplace_ci.claude_review import review_patch

    scope = json.loads(Path(args.scope).read_text(encoding="utf-8"))
    try:
        patch = review_patch(Path.cwd(), scope, args.base_sha, args.head_sha)
    except (subprocess.CalledProcessError, OSError) as exc:
        print(f"::error::could not build the review patch: {exc}")
        return 2
    Path(args.out).write_text(patch, encoding="utf-8")
    return 0


def _handle_publish_claude_review(args: argparse.Namespace) -> int:
    """Claude review R6 and R7: decides the run's result from the scope and the review job's
    recorded passes, posts it (inline Critical/Major findings, one updated summary comment),
    and writes the result file. Exits 1 when the check fails: a Critical or Major finding, or
    a review that could not run."""
    from scripts.marketplace_ci.claude_review import (
        _gh_raw,
        apply_waivers,
        decide,
        head_line_reader,
        publish,
    )

    def load(path: str | None):
        if not path or not Path(path).is_file():
            return None
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return data if isinstance(data, dict) else None

    def valid_scope(scope):
        # A scope whose paths are not a list of entries with a string path is no scope, so the
        # run writes a could_not_run result instead of failing before it.
        paths = scope.get("paths") if scope is not None else None
        if not isinstance(paths, list) or not all(
            isinstance(e, dict) and isinstance(e.get("path"), str) for e in paths
        ):
            return None
        return scope

    scope = valid_scope(load(args.scope))
    # R3: the security pass's own scope; the general one only when the flag is omitted. A given
    # but missing or invalid file (an empty value included) is None, so the run could not run
    # and anchors no pass.
    security_scope = (
        valid_scope(load(args.security_scope)) if args.security_scope is not None else scope
    )
    result = decide(
        switched_off=args.switched_off == "true",
        scope=scope,
        security_scope=security_scope,
        raw=load(args.raw),
        review_job=args.review_job,
        model=args.model,
        head_sha=args.head_sha,
        run_attempt=args.run_attempt,
    )
    if args.accepted_findings and result["findings"]:
        from scripts.marketplace_ci.review import read_waiver_section

        try:
            body, open_issues, confirmed = _load_accepted_findings(args.accepted_findings)
            records = _load_tracked_issues(args.accepted_findings)
        except (OSError, ValueError) as exc:
            print(f"::warning::the accepted review findings could not be read: {exc}")
        else:
            from scripts.marketplace_ci.review import briefable_tracked

            section = read_waiver_section(body, open_issues.__contains__)
            readable = set(briefable_tracked(records))
            tracked = tuple(n for n in section.tracked if n in readable)
            reader = head_line_reader(
                args.repo, args.head_sha, lambda a, _p=None: _gh_raw(a), args.base_sha
            )
            notes = apply_waivers(result, section.waivers, confirmed, reader, tracked)
            for line in _waiver_report(section.malformed, notes):
                print(f"::warning::{line}")
    if result["status"] != "skipped":
        for warning in publish(result, repo=args.repo, pr_number=args.pr_number):
            print(f"::warning::{warning}")
    Path(args.result_out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"status={result['status']} verdict={result['verdict']} {result['reason']}".rstrip())
    if result["status"] == "could_not_run":
        print(f"::error::the Claude review could not run: {result['reason']}")
        return 1
    if result["status"] == "findings":
        print("::error::the Claude review found a Critical or Major issue (advisory)")
        return 1
    return 0


def _handle_headless_review_pass(args: argparse.Namespace) -> int:
    """The test headless review: one pass of one route (sdk or api) over the PR checkout,
    written to --out as its record. Always exits 0 once the record is written; a failed pass
    is a record, not an exit code."""
    from scripts.marketplace_ci.headless_review import run_pass

    prompt = Path(args.prompt).read_text(encoding="utf-8")
    record = run_pass(
        args.route, args.review_pass, prompt=prompt, model=args.model, checkout=Path(args.checkout)
    )
    Path(args.out).write_text(json.dumps(record) + "\n", encoding="utf-8")
    status = (record.get("result") or {}).get("api_error_status")
    print(f"{args.route} {args.review_pass}: outcome={record['outcome']} api_error_status={status}")
    return 0


def _handle_headless_review_summary(args: argparse.Namespace) -> int:
    """The test headless review's comparison table, from each route's collected records, for
    the job summary. Posts nothing."""
    from scripts.marketplace_ci.headless_review import ROUTES, summarize

    raws = {}
    for route in ROUTES:
        path = Path(args.raw_dir) / f"headless-review-raw-{route}" / "headless-review-raw.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            raws[route] = data
    try:
        scope = json.loads(Path(args.scope).read_text(encoding="utf-8"))
        reviewed = frozenset(e["path"] for e in scope["paths"])
    except (OSError, ValueError, KeyError, TypeError):
        reviewed = frozenset()
    with open(args.out, "a", encoding="utf-8") as out:
        out.write(summarize(raws, reviewed, args.model))
    return 0


def _handle_find_review_anchor(args: argparse.Namespace) -> int:
    """The last reviewed head of a pull request for one review workflow (issue #639, Codex R5
    and R11; Claude review R3). Appends `sha=<anchor>` (empty for none) to --github-output and
    copies the anchor's result file to --result-out. Exits 0 whenever it decided, anchor or not."""
    import shutil

    from scripts.marketplace_ci.review import ANCHOR_PROFILES, find_review_anchor

    if args.review_pass and args.profile != "claude":
        print("::error::--pass is only valid with --profile claude")
        return 2
    temp_dir = Path(args.temp_dir)
    temp_dir.mkdir(parents=True, exist_ok=True)
    anchor, result = find_review_anchor(
        ANCHOR_PROFILES[args.profile],
        repo=args.repo,
        run_id=args.run_id,
        pr_number=args.pr_number,
        head_ref=args.head_ref,
        event_action=args.event_action,
        is_draft=args.is_draft == "true",
        temp_dir=temp_dir,
        review_pass=args.review_pass or None,
    )
    if anchor and result is not None and args.result_out:
        shutil.copyfile(result, args.result_out)
    print(f"anchor: {anchor or 'none (whole PR is reviewed)'}")
    with open(args.github_output, "a", encoding="utf-8") as out:
        out.write(f"sha={anchor}\n")
    return 0


def _deterministic_checks_block(repo: Path, base_sha: str) -> int:
    """How many findings of the structural checks and script verifiers, run over the whole PR
    delta the way run-codex-review runs them, the diff-scoped gate blocks on. Raises when a
    check cannot run."""
    from scripts.marketplace_ci import review_contract, review_verifiers
    from scripts.marketplace_ci.review import (
        ReviewResult,
        _changed_path_set,
        aggregate_findings,
        collapse_identical_mirrors,
        compute_pr_delta,
        run_delta_structural_checks,
    )

    exceptions = review_contract.load_exceptions(review_contract.EXCEPTIONS_PATH)
    changed = collapse_identical_mirrors(repo, compute_pr_delta(repo, base_sha), base_sha)
    structural = run_delta_structural_checks(repo, changed)
    outcomes = review_verifiers.run_verifiers(repo, changed, base_sha, structural=structural)
    coverage = review_verifiers.script_coverage(repo, outcomes)
    findings = aggregate_findings(
        [ReviewResult(reviewer=o.name, verdict="script", findings=o.findings) for o in outcomes],
        coverage,
    )
    blocking, _, _ = _diff_scope(
        findings, repo, base_sha, _changed_path_set(changed), None, exceptions, coverage
    )
    return len(blocking)


def _handle_check_trust_boundary(args: argparse.Namespace) -> int:
    """Local, informational-only preview of the codex-review job's
    hard-refuse trust-boundary gate (marketplace-ci.yml, issue #351) --
    warns if this branch's diff since --target touches a Tier-1
    (review-dispatch-critical) file, so a push doesn't land in CI as a
    surprise. Never fails: this is a developer convenience, not a policy
    gate -- the real gate in CI is still what decides.

    Diffs against `PRE_COMMIT_TO_REF` when set -- the actual object a
    pre-push hook invocation is pushing, per pre-commit's own pre-push
    stage (it parses git's `<local ref> <local oid> <remote ref>
    <remote oid>` pre-push contract and exposes the local oid this way) --
    falling back to `HEAD` otherwise (e.g. a manual `check-trust-boundary`
    run, or `pre-commit run` with no real push event). `HEAD` alone is
    wrong whenever the pushed ref isn't what's currently checked out (e.g.
    `git push origin other-branch` while on a different branch) -- Codex's
    automated PR review caught this, PR #372, 2026-09-22, confirmed via a
    live repro against pre-commit's real pre-push hook."""
    from scripts.marketplace_ci.trust_boundary import find_tier1_touches

    repo = Path.cwd()
    to_ref = os.environ.get("PRE_COMMIT_TO_REF") or "HEAD"
    base_ref = subprocess.run(
        ["git", "merge-base", args.target, to_ref], cwd=repo, capture_output=True, text=True
    )
    if base_ref.returncode != 0:
        print(
            f"check-trust-boundary: could not resolve merge-base with {args.target!r} "
            f"(is it fetched locally?) -- skipping local preview",
            file=sys.stderr,
        )
        return 0

    try:
        touched = find_tier1_touches(base_ref.stdout.strip(), repo, to_ref=to_ref)
    except subprocess.CalledProcessError:
        print(
            "check-trust-boundary: could not compute the Tier-1 diff -- skipping local preview",
            file=sys.stderr,
        )
        return 0

    if touched:
        print(
            "check-trust-boundary: this push touches review-dispatch-critical file(s) "
            f"({', '.join(sorted(touched))}) -- codex-review's trust-boundary gate will "
            "refuse automated dispatch in CI and require a manual bypass attestation, "
            "unless this content is already identical to the target branch (e.g. a stale "
            "local base -- try syncing this branch first). See docs/ci.md.",
            file=sys.stderr,
        )
    return 0


def _apply_waivers(
    findings, blocking_set, waivers, repo: Path, confirmed_keys, tracked=(), base_sha=None
):
    """R7 for this run's own findings: every finding's flagged-line fingerprint at HEAD (at
    `base_sha` for a file the pull request deletes, issue #835), the
    blocking findings a waiver applies to (finding -> the waiver line), a note per blocking
    finding whose matching waiver still needs a maintainer's confirmation, and the waiver lines
    whose fingerprint matches no flagged line, as (line, why). A blocking finding marked with one
    of `tracked`'s issues (R18) is waived with the line `tracked #<issue>`."""
    from scripts.marketplace_ci.review import (
        find_tracked,
        find_waiver,
        finding_fingerprint,
        finding_waiver_key,
        stale_waiver_notes,
        tracked_waiver_text,
    )

    fingerprints = {}
    for f in findings:
        if isinstance(f.path, str) and f.path:
            fingerprints[f] = finding_fingerprint(repo, "HEAD", base_sha, f.path, f.line)
    applied: dict = {}
    notes: list[str] = []
    if not waivers and not any(f.tracked_issue is not None for f in findings):
        return fingerprints, applied, notes, []
    used = []
    unwaived = []
    for f in findings:
        if f not in blocking_set or f not in fingerprints:
            continue
        rule, path, line = finding_waiver_key(f.rule, f.path, f.line)
        waiver, why_not = find_waiver(
            waivers,
            rule=rule,
            path=path,
            line=line,
            fingerprint=fingerprints[f],
            reviewers=[f.reviewer, *f.reporters],
            confirmed=confirmed_keys.__contains__,
        )
        if waiver is not None:
            applied[f] = waiver.text
            used.append(waiver)
            continue
        issue, why_not_tracked = find_tracked(
            tracked,
            f.tracked_issue,
            path=path,
            reviewers=[f.reviewer, *f.reporters],
            confirmed=confirmed_keys.__contains__,
        )
        if issue is not None:
            applied[f] = tracked_waiver_text(issue)
            continue
        unwaived.append((rule, path, line, fingerprints[f]))
        if why_not is not None:
            notes.append(f"{rule} {path}:{line}: the waiver {why_not}")
        if why_not_tracked is not None:
            notes.append(f"{rule} {path}:{line}: the finding {why_not_tracked}")
    return fingerprints, applied, notes, stale_waiver_notes(waivers, used, unwaived)


def _finding_to_dict(
    finding,
    in_diff: bool | None = None,
    blocking: bool | None = None,
    decision=None,
    *,
    fingerprint: str | None = None,
    waiver: str | None = None,
) -> dict:
    from scripts.marketplace_ci.review import tracked_waiver_text

    entry = decision.exception if decision is not None else None
    # A waiver line is recorded cut to 300 characters for display, and whole for the publish
    # re-check (R19); a tracked issue's `tracked #<issue>` has no line.
    tracked = waiver is not None and waiver == tracked_waiver_text(finding.tracked_issue)
    return {
        "reviewer": finding.reviewer,
        "severity": finding.severity,
        "rule": finding.rule,
        "path": finding.path,
        "line": finding.line,
        "evidence": finding.evidence,
        "remediation": finding.remediation,
        "reporters": list(finding.reporters),
        "components": list(finding.components),
        "in_diff": in_diff,
        "blocking": blocking,
        "confidence": finding.confidence,
        "evidence_type": finding.evidence_type,
        "rule_class": finding.rule_class,
        "category": finding.category,
        "risk": dict(finding.risk) or None,
        "source": finding.source,
        "gate": decision.outcome if decision is not None else None,
        "suppressed": decision is not None and decision.outcome == "suppressed",
        "exception": (
            {"rule": entry.rule, "path": entry.path, "authority": entry.authority}
            if entry is not None
            else None
        ),
        "fingerprint": fingerprint,
        "waiver": waiver[:300] if waiver is not None else None,
        "waiver_line": waiver if waiver is not None and not tracked else None,
        "tracked_issue": finding.tracked_issue,
    }


def _diff_scope(
    findings,
    repo: Path,
    base_sha: str,
    changed_paths,
    precomputed_ranges=None,
    exceptions=(),
    coverage=None,
    model_scope=None,
):
    """(blocking, in_diff, diff_scoped) for the aggregated findings. A
    Major/Critical on a line this PR changed blocks; every other finding stays
    in the artifact as a non-blocking notice. `in_diff` is None, and every
    Critical/Major blocks, when the changed lines could not be computed.
    `precomputed_ranges` is `(compute_changed_line_ranges(...),)`, passed in so
    the reviewers' briefing and this gate use one computation (the one element
    may itself be None, meaning "could not be computed"); left out, the ranges
    are computed here. `model_scope`, on a run with an anchor, is
    `(changed_paths, ranges)` from `anchor_delta_scope` (issue #1052): a model
    finding is then on a changed line only when it is on a line changed since
    the anchor, while a script finding keeps the whole PR delta (R13)."""
    from scripts.marketplace_ci.review import (
        compute_changed_line_ranges,
        gate_decision,
        split_findings_by_diff,
    )

    if precomputed_ranges is not None:
        ranges = precomputed_ranges[0]
    else:
        ranges = compute_changed_line_ranges(repo, base_sha)
    # git prints repo-root-relative paths whatever the working directory is, so
    # symlink checks must resolve them against the git root, not against cwd.
    root = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.rstrip("\n")
    gated = {
        f
        for f in findings
        if gate_decision(f, in_diff=True, exceptions=exceptions, coverage=coverage).outcome
        == "block"
    }
    if ranges is None:
        return gated, None, False
    # One classification pass (one tree lookup); blocking is the gated subset of
    # the findings on a changed line, so the two sets can never disagree.
    in_diff = set(
        split_findings_by_diff(findings, ranges, changed_paths=changed_paths, repo_root=Path(root))[
            0
        ]
    )
    if model_scope is not None:
        model_paths, model_ranges = model_scope
        model = [f for f in findings if f.source != "script"]
        in_diff = {f for f in in_diff if f.source == "script"} | set(
            split_findings_by_diff(
                model, model_ranges, changed_paths=model_paths, repo_root=Path(root)
            )[0]
        )
    return gated & in_diff, in_diff, True


def _git_out(repo: Path, *argv: str) -> str | None:
    """Trimmed stdout of a git command, or None when it fails or prints nothing. Goes through
    review.py's shared `_run_git` so this module adds no subprocess call site of its own."""
    from scripts.marketplace_ci.review import _run_git

    try:
        out = _run_git(repo, *argv).decode("utf-8", errors="replace").strip()
    except RuntimeError:
        return None
    return out or None


def _run_provenance(
    repo: Path, base_sha: str | None, reports: Sequence, probe_log: Sequence[str] = ()
) -> dict:
    """What a review ran on, recorded in every result shape so an artifact can be read
    without the log: the PR head (second parent on the merge ref), the checked-out merge
    ref, the base the delta used, the model and CLI version the reviewers reported, the pins
    the run was configured with (the model variable and the CLI version CI installs), which a
    reviewer's self-report can contradict, and the version the `codex` CLI on this run's PATH
    reports (issue #818), which can differ from the pin on a local run."""
    from scripts.marketplace_ci import review_contract
    from scripts.marketplace_ci.review import observed_codex_version

    merge_ref_sha = _git_out(repo, "rev-parse", "HEAD")
    second_parent = _git_out(repo, "rev-parse", "--verify", "-q", "HEAD^2")
    reported: dict[str, str | None] = {"model": None, "cli_version": None}
    for report in reports:
        envelope = report.output.get("provenance") if isinstance(report.output, dict) else None
        if not isinstance(envelope, dict):
            continue
        for key in reported:
            value = envelope.get(key)
            if reported[key] is None and isinstance(value, str):
                reported[key] = value
    provenance = {
        "head_sha": second_parent or merge_ref_sha,
        "merge_ref_sha": merge_ref_sha,
        "base_sha": base_sha,
        "configured_model": os.environ.get(review_contract.MODEL_VARIABLE, "").strip() or None,
        "pinned_cli_version": review_contract.CODEX_CLI_VERSION,
        "observed_cli_version": observed_codex_version(),
        **reported,
    }
    unsandboxed = sorted(r.reviewer for r in reports if getattr(r, "unsandboxed", False))
    if unsandboxed:
        # Reviewers that ran through codex-windows-guardrails (danger-full-access, best-effort
        # guardrails): the isolation of the whole result is only as strong as its weakest reviewer.
        provenance["unsandboxed_reviewers"] = unsandboxed
    if probe_log:
        # What each sandbox probe saw, in order: a probe that passed before reviewers failed on the
        # sandbox mid-run (issue #652) is otherwise invisible in the result.
        provenance["sandbox_probe"] = list(probe_log)
    return provenance


def _reviewer_results(reports: Sequence, failed: Sequence[str] = ()) -> dict:
    """Per reviewer: `could_not_run` when the dispatch failed, its output is missing or has no
    findings list, or the caller names it in `failed` (its envelope did not validate); else
    `findings` or `clean` by whether its envelope reported any finding."""
    results = {}
    for report in reports:
        findings = report.output.get("findings") if isinstance(report.output, dict) else None
        if report.status == "failed" or report.reviewer in failed or not isinstance(findings, list):
            status = "could_not_run"
        else:
            status = "findings" if findings else "clean"
        results[report.reviewer] = {"status": status, "attempts": report.attempts}
        if report.seconds is not None:
            results[report.reviewer]["seconds"] = report.seconds
        if getattr(report, "unsandboxed", False):
            results[report.reviewer]["unsandboxed"] = True
        if getattr(report, "fallback_over_cap", False):
            results[report.reviewer]["fallback_over_cap"] = True
    return results


def _completed_reviewer_findings(reports: Sequence) -> dict:
    """Raw envelope findings of the reviewers that did complete, so a run that exits 2 does not lose
    them (issue #644). Not validated or gated: the run is exit 2."""
    from scripts.marketplace_ci.review import _redact_json_values

    return {
        r.reviewer: _redact_json_values(r.output["findings"])
        for r in reports
        if r.status == "completed"
        and isinstance(r.output, dict)
        and isinstance(r.output.get("findings"), list)
        and r.output["findings"]
    }


def _fail_run_codex_review(
    args: argparse.Namespace,
    message: str,
    reports: Sequence = (),
    failed: Sequence[str] = (),
) -> int:
    """Report an infrastructure failure of `run-codex-review` (exit 2): the log
    line, plus a machine-readable copy in `--output` so the uploaded artifact
    always reflects this run (a stale file from the PR checkout is overwritten,
    never published as if it were this run's result). Nothing else reads it."""
    print(f"run-codex-review: {message}", file=sys.stderr)
    if args.output:
        from scripts.marketplace_ci.review import _MAX_ERROR_CHARS

        failure = {
            "status": "could_not_run",
            "blocking": True,
            "error": message[:_MAX_ERROR_CHARS],
            "reviewer_results": _reviewer_results(reports, failed),
            "completed_reviewer_findings": _completed_reviewer_findings(reports),
            "provenance": _run_provenance(
                Path.cwd(),
                getattr(args, "base_sha", None),
                reports,
                getattr(args, "sandbox_probe_log", ()),
            ),
        }
        Path(args.output).write_text(json.dumps(failure, indent=2) + "\n", encoding="utf-8")
    return 2


def _instructions_dir_problem(path: Path, repo: Path, output: str | None) -> str | None:
    """Why `--instructions-dir` can't be used, or None. The reviewers write files
    into it, so it must be a new path outside the checkout: an existing directory
    or symlink would be written through, one inside the checkout would leave
    scratch files in a shippable location, and one equal to or below `--output`
    would turn the result file's path into a directory."""
    if path.is_symlink() or path.exists():
        return f"--instructions-dir {str(path)!r} already exists; pass a new path"
    resolved = path.resolve()
    if output and Path(output).resolve() in (resolved, *resolved.parents):
        return "--instructions-dir must not be --output or below it"
    if (path.parent.resolve() / path.name).is_relative_to(repo.resolve()):
        return f"--instructions-dir {str(path)!r} is inside the checkout; use a scratch directory"
    return None


def _verifier_result(outcome) -> dict:
    """One verifier's entry in the result file. A file it could not read is a finding of its own, so
    `clean` always means every candidate file was read and judged (except that `structure` leaves a
    changed grant document the parser refuses to `grant-to-body`, which reports it)."""
    return {
        "name": outcome.name,
        "status": "findings" if outcome.findings else "clean",
        "findings": len(outcome.findings),
        "checked": len(outcome.checked),
    }


def _sandbox_probe_for(args: argparse.Namespace, probe):
    """The pre-dispatch sandbox probe: the real one on Windows (the setup-refresh failure exists
    nowhere else), or a stub that reports the sandbox down when the caller already knows it is."""
    if getattr(args, "sandbox_known_down", False):
        return lambda: (
            "reported down by the caller (an earlier cross-model-review had to fall back)"
        )
    return probe if sys.platform == "win32" else None


def _handle_run_codex_review(args: argparse.Namespace) -> int:
    """The single entry point the Codex GitHub Actions workflow calls: scope
    the diff since `base_sha`, run the deterministic structural check
    in-process, dispatch every Codex reviewer directly (no outer
    Codex-executed skill), validate every returned envelope, and aggregate.
    Exit 2 on any infrastructure failure (unresolvable base SHA, dispatch
    failure, malformed output) — never silently treated as a passing review.
    Exit 1 only for a genuine blocking finding (see _diff_scope: a Major/Critical
    on a changed line).
    """
    from scripts.marketplace_ci import review_contract, review_verifiers
    from scripts.marketplace_ci.review import (
        CHECKOUT_READ_FILES,
        FULL_ESCALATION_PATHS,
        PrDeltaError,
        ReviewOutputError,
        ReviewResult,
        _changed_path_set,
        aggregate_findings,
        anchor_delta_scope,
        classify_failure,
        collapse_identical_mirrors,
        compute_changed_line_ranges,
        compute_pr_delta,
        derive_review_scope,
        dispatch_reviewers,
        fallback_files_changed,
        finding_waiver_key,
        gate_decision,
        general_correctness_coverage,
        mark_example_code,
        mark_skill_sections,
        mark_symlinked,
        probe_sandbox,
        relative_citations,
        render_could_not_run,
        review_advisory,
        run_delta_structural_checks,
        snapshot_fallback_files,
        snapshot_intact,
        validate_review_output,
        verdict_is_inconclusive,
    )

    repo = Path.cwd()
    base_sha = args.base_sha

    # Read before anything is dispatched or claimed: a gate that cannot read its exceptions
    # must stop, not run as if there were none.
    try:
        exceptions = review_contract.load_exceptions(review_contract.EXCEPTIONS_PATH)
    except review_contract.ContractError as exc:
        return _fail_run_codex_review(args, f"exceptions registry unusable: {exc}")

    # R7/R17: read before dispatch, so the reviewers are briefed and a list that cannot be read
    # stops the run rather than leaving every waived finding blocking without a word.
    from scripts.marketplace_ci.review import read_waiver_section

    accepted_text, open_issues, confirmed_keys = "", set(), set()
    tracked_issues: list[dict] = []
    if args.accepted_findings:
        try:
            accepted_text, open_issues, confirmed_keys = _load_accepted_findings(
                args.accepted_findings
            )
            tracked_issues = _load_tracked_issues(args.accepted_findings)
        except (OSError, ValueError) as exc:
            return _fail_run_codex_review(args, f"accepted findings unreadable: {exc}")
    waiver_section = read_waiver_section(accepted_text, open_issues.__contains__)
    # R18: only the issues the section still declares, in its order, whose text could be read.
    from scripts.marketplace_ci.review import briefable_tracked

    by_number = {r["number"]: r for r in tracked_issues}
    tracked_issues = [by_number[n] for n in waiver_section.tracked if n in by_number]
    applicable_tracked = briefable_tracked(tracked_issues)
    tracked_issues = [r for r in tracked_issues if r["number"] in applicable_tracked]
    unread_tracked = [
        (f"- tracked #{n}", "its title and summary could not be read")
        for n in waiver_section.tracked
        if n not in applicable_tracked
    ]

    prior_records = _load_prior_findings(args.prior_findings) if args.prior_findings else []

    instructions_dir = Path(args.instructions_dir) if args.instructions_dir else None
    if instructions_dir is not None:
        problem = _instructions_dir_problem(instructions_dir, repo, args.output)
        if problem:
            return _fail_run_codex_review(args, problem)

    resolved = subprocess.run(
        ["git", "rev-parse", "--verify", f"{base_sha}^{{commit}}"], cwd=repo, capture_output=True
    )
    if resolved.returncode != 0:
        return _fail_run_codex_review(args, f"cannot resolve base SHA {base_sha!r}")
    # Issue #818: the full SHA, not the argument, so a run started with an abbreviated base
    # records the 40-character base that `score --stability` compares (and later failures too).
    base_sha = resolved.stdout.decode("ascii").strip()
    args.base_sha = base_sha

    try:
        full_delta = compute_pr_delta(repo, base_sha)
        changed = collapse_identical_mirrors(repo, full_delta, base_sha)
    except PrDeltaError as exc:
        return _fail_run_codex_review(args, str(exc))

    # The reviewers get only the CI-narrowed delta (issue #639); the script verifiers and the
    # diff-scoped gate below still use the whole PR delta.
    scope = derive_review_scope(
        _ci_review_delta(
            args,
            repo,
            changed,
            base_sha,
            pr_head=_git_out(repo, "rev-parse", "--verify", "-q", "HEAD^2"),
        ),
        {},
        first_run=_first_run(args),
    )

    if scope.mode == "full" and not scope.validate and not scope.audit:
        # derive_review_scope populates a real reviewer set for both known
        # full-mode triggers (a shared-governance path edit, or a dependency
        # closure over the size limit) -- always including DELTA_VALIDATE's
        # own baseline, never just the governance-specific set alone, so
        # escalation can never dispatch fewer reviewers than the equivalent
        # non-escalated delta scope would have. This branch is reachable
        # only when a governance path is in FULL_ESCALATION_PATHS but has no
        # matching entry in FULL_MODE_GOVERNANCE_REVIEWERS -- derive_review_scope
        # itself detects that gap and deliberately returns an empty scope
        # here rather than raising or silently dropping the missing
        # reviewer. Dispatching an empty scope.validate/audit would silently
        # report a clean pass with zero actual review coverage, so fail
        # closed instead.
        triggering_paths = [p for p in scope.paths if p in FULL_ESCALATION_PATHS]
        reason = (
            f"shared-governance path(s): {', '.join(triggering_paths)}"
            if triggering_paths
            else f"dependency closure ({len(scope.paths)} affected paths, over the limit)"
        )
        return _fail_run_codex_review(
            args,
            "mode=full escalation has no defined reviewer "
            "dispatch for this trigger -- this requires human review, not an "
            f"automated pass. Trigger: {reason}",
        )

    try:
        structural_findings = run_delta_structural_checks(repo, changed)
        verifier_outcomes = review_verifiers.run_verifiers(
            repo, changed, base_sha, structural=structural_findings
        )
    except Exception as exc:  # fail closed: a check that crashed is not a clean pass
        return _fail_run_codex_review(args, f"script verifier failed: {exc!r}")
    changed_ranges = compute_changed_line_ranges(repo, base_sha)
    # Issue #1052: on a run with an anchor, the model reviewers are briefed on, and their findings
    # block on, only the lines changed since the anchor; the earlier run reviewed the rest. Script
    # findings keep the whole PR delta (R13). A scope that cannot be computed keeps the whole PR's.
    model_scope = None
    if getattr(args, "ci_delta", False) and getattr(args, "anchor_sha", ""):
        # The uncollapsed delta: a finding on an identical .claude/ mirror is judged there too,
        # as the whole-PR ranges do.
        # On the merge ref the PR head is HEAD^2 and --pr-base-sha the event's base: the frame
        # compute-scope's carry decides in. A file is narrowed only when it is a clean edit there
        # too, and one that frame keeps is never dropped (security passes 3 and 4).
        since_changed, since_ranges = anchor_delta_scope(
            repo,
            full_delta,
            base_sha,
            args.anchor_sha,
            changed_ranges,
            pr_head=_git_out(repo, "rev-parse", "--verify", "-q", "HEAD^2"),
            pr_base=getattr(args, "pr_base_sha", "") or None,
        )
        if since_ranges is not None:
            model_scope = (_changed_path_set(since_changed), since_ranges)
    allow_fallback = getattr(args, "allow_unsandboxed_fallback", False)
    fallback_cleanup = contextlib.ExitStack()
    fallback_root: Path | None = None
    snapshot_manifest: dict[str, str] = {}
    refusal: str | None = None  # why the requested fallback was refused, for the failure report
    if allow_fallback:
        # The fallback runs the dispatcher and what it imports from a snapshot of the base tip's
        # git objects, never from the working tree, so a branch that edits them still gets it
        # (issue #676). Only .codex/config.toml, which Codex reads from the checkout, is compared
        # with the base; without a snapshot or with that file changed, a failed sandbox probe
        # fails closed (no reviewer starts).
        touched = fallback_files_changed(repo, base_sha, CHECKOUT_READ_FILES)
        if touched is None:
            refusal = "could not compare .codex/config.toml with the base"
        elif touched:
            refusal = "this branch changes " + ", ".join(touched) + ", which Codex reads"
        else:
            try:
                scratch = Path(
                    fallback_cleanup.enter_context(
                        tempfile.TemporaryDirectory(
                            prefix="codex-fallback-", ignore_cleanup_errors=True
                        )
                    )
                )
            except OSError as exc:
                # A full disk or a bad TMPDIR: refuse the fallback like any other snapshot problem.
                # Only the error class is shown, since the message can carry a local path.
                refusal = f"could not create the snapshot directory ({type(exc).__name__})"
            else:
                try:
                    inside_checkout = scratch.resolve().is_relative_to(repo.resolve())
                except OSError as exc:
                    refusal = f"could not resolve the snapshot directory ({type(exc).__name__})"
                else:
                    if inside_checkout:
                        refusal = (
                            "the snapshot directory would be inside the checkout (check TMPDIR)"
                        )
                    else:
                        refusal = snapshot_fallback_files(
                            repo, base_sha, scratch, snapshot_manifest
                        )
                        if refusal is None:
                            fallback_root = scratch
        if refusal is not None:
            allow_fallback = False
            fallback_cleanup.close()
            print(
                f"run-codex-review: unsandboxed fallback refused: {refusal}; "
                "reviewers run sandboxed only",
                file=sys.stderr,
            )
    if instructions_dir is not None:
        # Claim it exclusively and privately: the validation above is only a check, and
        # `mkdir(exist_ok=True)` later would accept a path planted since, symlinks included.
        try:
            instructions_dir.parent.mkdir(parents=True, exist_ok=True)
            instructions_dir.mkdir(mode=0o700)
        except OSError as exc:
            fallback_cleanup.close()
            return _fail_run_codex_review(
                args, f"cannot claim --instructions-dir {str(instructions_dir)!r}: {exc}"
            )
    probe_log: list[str] = []
    args.sandbox_probe_log = probe_log  # read by _fail_run_codex_review's provenance
    try:
        reports = dispatch_reviewers(
            scope,
            base_sha=base_sha,
            repo=repo,
            instructions_dir=instructions_dir,
            changed_ranges=model_scope[1] if model_scope else changed_ranges,
            changed_paths=model_scope[0] if model_scope else _changed_path_set(changed),
            since_anchor=model_scope is not None,
            exceptions=exceptions,
            accepted_findings=waiver_section.waivers,
            tracked_issues=tracked_issues,
            prior_records=prior_records,
            allow_guardrails_fallback=allow_fallback,
            fallback_root=fallback_root,
            fallback_refusal=refusal,
            sandbox_probe=_sandbox_probe_for(args, probe_sandbox),
            probe_log=probe_log,
            # Re-asked before every unsandboxed call: the snapshot must still match its blobs (an
            # earlier unsandboxed reviewer could have overwritten it) and Codex's config must be
            # unchanged; an unanswerable comparison counts as changed.
            unsandboxed_allowed=(
                (
                    lambda: (
                        snapshot_intact(repo, fallback_root, snapshot_manifest)
                        and fallback_files_changed(repo, base_sha, CHECKOUT_READ_FILES) == []
                    )
                )
                if allow_fallback and fallback_root is not None
                else None
            ),
        )
    except OSError as exc:
        # Raised only before any reviewer starts (e.g. the default instruction
        # directory would land inside the checkout); per-reviewer faults are
        # already reported as failed reports.
        return _fail_run_codex_review(args, f"cannot prepare reviewer dispatch: {exc}")
    finally:
        fallback_cleanup.close()
        if fallback_root is not None and os.path.exists(fallback_root):
            # Cleanup is best effort (a file held open on Windows can block it) and must not fail
            # the review, but a leftover folder holds a dispatcher copy: say so, with no path.
            print(
                "run-codex-review: warning: the fallback snapshot directory could not be removed "
                "and is left in the temp directory",
                file=sys.stderr,
            )

    failed_reports = [r for r in reports if r.status == "failed"]
    if failed_reports:
        print(
            f"run-codex-review: reviewer dispatch failed for: "
            f"{[r.reviewer for r in failed_reports]}",
            file=sys.stderr,
        )
        for r in failed_reports:
            print(
                f"run-codex-review:   {r.reviewer} (attempts: {r.attempts}): {r.error}",
                file=sys.stderr,
            )
        # Said once per cause in plain words, after the raw lines above (which stay as they were).
        fallback_note = None
        if not getattr(args, "allow_unsandboxed_fallback", False):
            fallback_note = "not requested (--allow-unsandboxed-fallback was not given)"
        elif refusal is not None:
            fallback_note = f"refused: {refusal}"
        human = render_could_not_run(reports, fallback_note=fallback_note)
        print(human, file=sys.stderr)
        if args.output:
            # A machine-readable copy of the failure for the uploaded artifact
            # (the log line carries the same text); nothing else reads this file.
            failure_payload = {
                "mode": scope.mode,
                "dispatch_failed": [
                    {
                        "reviewer": r.reviewer,
                        "attempts": r.attempts,
                        "error": r.error,
                        "code": classify_failure(r.error),
                    }
                    for r in failed_reports
                ],
                "human": human,
                "reviewer_attempts": {r.reviewer: r.attempts for r in reports},
                "status": "could_not_run",
                "reviewer_results": _reviewer_results(reports),
                "completed_reviewer_findings": _completed_reviewer_findings(reports),
                "provenance": _run_provenance(repo, base_sha, reports, probe_log),
                "blocking": True,
            }
            Path(args.output).write_text(
                json.dumps(failure_payload, indent=2) + "\n", encoding="utf-8"
            )
        return 2

    _append_step_summary(
        "Reviewer run time",
        [
            f"{r.reviewer}: {r.seconds} s, {r.attempts} call(s)"
            for r in reports
            if r.seconds is not None
        ],
    )

    validated = []
    top_level = Path(_git_out(repo, "rev-parse", "--show-toplevel") or repo)
    unusable: list[tuple[str, str]] = []  # (reviewer, why), in dispatch order
    for report in reports:
        if report.output is None:
            unusable.append((report.reviewer, "completed with no output"))
            continue
        try:
            result = validate_review_output(report.output)
            validated.append(relative_citations(result, top_level))
        except ReviewOutputError as exc:
            unusable.append((report.reviewer, f"returned invalid output: {exc}"))
    if unusable:
        # Every report is checked before failing, so each unusable one is marked in the artifact
        # and none reads as a completed review just because it came after the first bad one.
        first_reviewer, first_reason = unusable[0]
        message = f"{first_reviewer} {first_reason}"
        if len(unusable) > 1:
            message += f" (also unusable: {', '.join(name for name, _ in unusable[1:])})"
        return _fail_run_codex_review(args, message, reports, [name for name, _ in unusable])

    try:
        validated = list(mark_symlinked(validated, top_level))
    except Exception as exc:  # fail closed, like the diff-scoped classification below
        return _fail_run_codex_review(args, f"symlink check failed: {exc!r}", reports)
    # Where each SKILL.md finding sits (frontmatter, Testing & Validation, body), for the
    # example-hook and eval caps (issue #988). An unreadable file leaves it unknown: no cap.
    try:
        validated = list(mark_skill_sections(validated, top_level))
    except Exception as exc:  # fail closed, like the symlink check above
        return _fail_run_codex_review(args, f"SKILL.md section check failed: {exc!r}", reports)
    # Which findings sit only in example code (issue #1041). An unreadable file leaves it unknown.
    try:
        validated = list(mark_example_code(validated, top_level))
    except Exception as exc:  # fail closed, like the section check above
        return _fail_run_codex_review(args, f"example-code check failed: {exc!r}", reports)

    # Script findings join the model findings before aggregation, so the gate, dedup and the result
    # file treat both alike (`source` stays part of the dedup key and the gate's inputs).
    validated.extend(
        ReviewResult(reviewer=outcome.name, verdict="script", findings=outcome.findings)
        for outcome in verifier_outcomes
    )
    try:
        coverage = review_verifiers.script_coverage(repo, verifier_outcomes)
    except Exception as exc:  # fail closed, like the verifiers above
        return _fail_run_codex_review(args, f"script coverage failed: {exc!r}", reports)
    findings = aggregate_findings(validated, coverage)
    try:
        blocking_set, in_diff, diff_scoped = _diff_scope(
            findings,
            repo,
            base_sha,
            _changed_path_set(changed),
            (changed_ranges,),
            exceptions,
            coverage,
            model_scope,
        )
    except Exception as exc:  # fail closed: exit 2 and overwrite the output file
        return _fail_run_codex_review(args, f"diff-scoped classification failed: {exc!r}", reports)
    try:
        fingerprints, waivers_applied, waiver_notes, stale_waivers = _apply_waivers(
            findings,
            blocking_set,
            waiver_section.waivers,
            repo,
            confirmed_keys,
            applicable_tracked,
            base_sha,
        )
        # R19: the waivers the reviewers were briefed with, found at HEAD as dispatch_reviewers
        # found them, so the publish step can re-check a waiver whose finding a reviewer left
        # out. security-reviewer is never briefed, so a run of it alone briefed nothing.
        from scripts.marketplace_ci.review import briefed_waivers, locate_fingerprint

        head_prints: dict[str, list[str] | None] = {}
        briefed = (
            briefed_waivers(
                waiver_section.waivers,
                lambda path, fp, near: locate_fingerprint(
                    repo, "HEAD", path, fp, near, head_prints
                ),
            )
            if any(r.reviewer != "security-reviewer" for r in reports)
            else ()
        )
    except Exception as exc:  # fail closed, like the gate above
        return _fail_run_codex_review(args, f"waiver matching failed: {exc!r}", reports)
    blocking_set = {f for f in blocking_set if f not in waivers_applied}
    blocking = bool(blocking_set)
    # What a clean result does not cover (issue #713). Neither changes the gate or the exit code.
    # Coverage is over what the reviewers saw; advisory is over the whole PR delta, since it is
    # about what the branch changes. Its shadow check reads every path the branch adds or changes
    # (git_state folds a type change into "M", so added-only would miss a retyped file). It reads
    # the uncollapsed delta: an identical .claude/ mirror is reviewed once, but still changed.
    try:
        # An inconclusive review that raised findings stays completed for the gate, but says itself
        # that it did not judge everything, so it covers nothing.
        coverage_field = general_correctness_coverage(
            scope.paths, [r.reviewer for r in reports if not verdict_is_inconclusive(r.output)]
        )
        advisory_field = review_advisory(
            _changed_path_set(full_delta),
            [c.new_path for c in full_delta if c.new_path is not None],
        )
    except Exception as exc:  # fail closed, like the classification above
        return _fail_run_codex_review(args, f"coverage/advisory failed: {exc!r}", reports)
    _append_step_summary(
        "Blocking findings (waive one with its line in `## Accepted Review Findings`)",
        [
            _waiver_hint(*finding_waiver_key(f.rule, f.path, f.line), fingerprints.get(f))
            for f in findings
            if f in blocking_set
        ],
    )
    _append_step_summary(
        "Findings tracked by an open issue (R18)",
        [
            f"{f.rule} {f.path}:{f.line or 0}: {waivers_applied[f]}"
            for f in findings
            if f in waivers_applied and waivers_applied[f].startswith("tracked #")
        ],
    )
    _append_step_summary(
        "Accepted Review Findings not applied",
        _waiver_report([*waiver_section.malformed, *unread_tracked, *stale_waivers], waiver_notes),
    )

    payload = {
        "mode": scope.mode,
        "reviewed_paths": list(scope.paths),
        "reviewers": [r.reviewer for r in reports],
        "reviewer_attempts": {r.reviewer: r.attempts for r in reports},
        "status": "findings" if findings else "clean",
        "reviewer_results": _reviewer_results(reports),
        "provenance": _run_provenance(repo, base_sha, reports, probe_log),
        "structural_findings": [
            {"path": f.path, "operation": f.operation, "reason": f.reason}
            for f in structural_findings
        ],
        "verifiers": [_verifier_result(outcome) for outcome in verifier_outcomes],
        "diff_scoped": diff_scoped,
        "anchor_scoped": model_scope is not None,
        "exceptions_loaded": len(exceptions),
        "findings": [
            _finding_to_dict(
                f,
                None if in_diff is None else f in in_diff,
                f in blocking_set,
                gate_decision(
                    f,
                    in_diff=in_diff is None or f in in_diff,
                    exceptions=exceptions,
                    coverage=coverage,
                ),
                fingerprint=fingerprints.get(f),
                waiver=waivers_applied.get(f),
            )
            for f in findings
        ],
        "coverage": coverage_field,
        "advisory": advisory_field,
        "waived_findings": len(waivers_applied),
        # Uncut: a cut line could not be parsed again when a later run carries it (R19).
        "briefed_waivers": [waiver.text for waiver, _ in briefed],
        "waiver_lines_not_applied": [
            {"line": text, "why": why}
            for text, why in [*waiver_section.malformed, *unread_tracked, *stale_waivers]
        ],
        "blocking": blocking,
    }
    output_text = json.dumps(payload, indent=2)
    if args.output:
        Path(args.output).write_text(output_text + "\n", encoding="utf-8")
    print(output_text)

    return 1 if blocking else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m scripts.marketplace_ci")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser(
        "check-plugin-mirrors", help="verify .claude mirrors match the registry"
    ).set_defaults(handler=_handle_check_plugin_mirrors)

    sync_mirrors = subparsers.add_parser("sync-plugin-mirrors", help="apply .claude mirror parity")
    sync_mirrors.add_argument(
        "--stage",
        action="store_true",
        help="also `git add` each applied destination whose own canonical source is already staged",
    )
    sync_mirrors.set_defaults(handler=_handle_sync_plugin_mirrors)

    subparsers.add_parser(
        "check-codex-exports", help="verify .agents/.codex exports match the registry"
    ).set_defaults(handler=_handle_check_codex_exports)

    convert_exports = subparsers.add_parser(
        "convert-codex-exports", help="apply .agents/.codex export parity"
    )
    convert_exports.add_argument(
        "--stage",
        action="store_true",
        help="also `git add` each applied destination whose own canonical source is already staged",
    )
    convert_exports.set_defaults(handler=_handle_convert_codex_exports)

    subparsers.add_parser(
        "check-token-shapes", help="verify each plugin's secret token-shapes copy matches canonical"
    ).set_defaults(handler=_handle_check_token_shapes)

    subparsers.add_parser(
        "sync-token-shapes", help="copy the canonical secret token shapes into each plugin"
    ).set_defaults(handler=_handle_sync_token_shapes)

    subparsers.add_parser(
        "check-git-output-grants",
        help="fail on a wildcard git diff/log/show grant that is not in the baseline",
    ).set_defaults(handler=_handle_check_git_output_grants)

    subparsers.add_parser(
        "check-prefixes", help="verify plugin-root files carry their registered prefix"
    ).set_defaults(handler=_handle_check_prefixes)

    check_prefix_permanence = subparsers.add_parser(
        "check-prefix-permanence",
        help="verify no plugin's registered prefix was reassigned or dropped since --base-sha",
    )
    check_prefix_permanence.add_argument("--base-sha", required=True, metavar="SHA")
    check_prefix_permanence.set_defaults(handler=_handle_check_prefix_permanence)

    check_all = subparsers.add_parser("check-all", help="run every deterministic check")
    check_all.add_argument("--json-output", metavar="PATH", help="also write a JSON report")
    check_all.add_argument(
        "--staged", action="store_true", help="fast pre-commit check: Git index only"
    )
    check_all.add_argument(
        "--committed", metavar="REF", help="pre-push check: verify the given ref resolves"
    )
    check_all.set_defaults(handler=_handle_check_all)

    repair_all = subparsers.add_parser(
        "repair-all", help="reconcile mirrors/exports/hooks against the registry"
    )
    repair_all.add_argument(
        "--bootstrap", action="store_true", help="also reconcile unregistered destinations"
    )
    repair_all.add_argument(
        "--apply", action="store_true", help="execute a --bootstrap plan (otherwise plan-only)"
    )
    repair_all.set_defaults(handler=_handle_repair_all)

    check_pr = subparsers.add_parser("check-pr", help="validate a PR event against policy")
    check_pr.add_argument("--event", required=True, metavar="PATH", help="PR event JSON path")
    check_pr.add_argument(
        "--python-quality-skip-output",
        metavar="PATH",
        help="append skip_python_quality=true|false (GITHUB_OUTPUT format) to PATH",
    )
    check_pr.add_argument(
        "--codex-review-skip-output",
        metavar="PATH",
        help="append skip_codex_review=true|false (GITHUB_OUTPUT format) to PATH",
    )
    check_pr.set_defaults(handler=_handle_check_pr)

    subparsers.add_parser(
        "handle-post-edit", help="PostToolUse hook: cascade a canonical edit to mirror/export"
    ).set_defaults(handler=_handle_handle_post_edit)

    run_delta = subparsers.add_parser(
        "run-delta-structural-checks", help="scope check-all's structural checks to changed paths"
    )
    run_delta.add_argument("--changed", required=True, nargs="+", metavar="PATH")
    run_delta.set_defaults(handler=_handle_run_delta_structural_checks)

    prepare_instruction = subparsers.add_parser(
        "prepare-reviewer-instruction",
        help="extract a reviewer's developer_instructions from a validated base SHA",
    )
    prepare_instruction.add_argument("--agent", required=True, metavar="NAME")
    prepare_instruction.add_argument("--base-sha", required=True, metavar="SHA")
    prepare_instruction.add_argument("--out", required=True, metavar="PATH")
    prepare_instruction.set_defaults(handler=_handle_prepare_reviewer_instruction)

    prepare_review = subparsers.add_parser(
        "prepare-review", help="compute a ReviewScope for the given changed paths"
    )
    prepare_review.add_argument("--changed", required=True, nargs="+", metavar="PATH")
    prepare_review.add_argument("--json-output", metavar="PATH")
    prepare_review.set_defaults(handler=_handle_prepare_review)

    check_review_output = subparsers.add_parser(
        "check-review-output", help="validate a reviewer's structured output envelope"
    )
    check_review_output.add_argument("--file", required=True, metavar="PATH")
    check_review_output.set_defaults(handler=_handle_check_review_output)

    check_bypass_parser = subparsers.add_parser(
        "check-bypass", help="validate a SHA-bound bypass attestation"
    )
    check_bypass_parser.add_argument("--event", required=True, metavar="PATH")
    check_bypass_parser.set_defaults(handler=_handle_check_bypass)

    resolve_actor_parser = subparsers.add_parser(
        "resolve-attested-actor",
        help="resolve which real GitHub commenter attested a bypass for a given head SHA",
    )
    resolve_actor_parser.add_argument("--comments-with-login", required=True, metavar="PATH")
    resolve_actor_parser.add_argument("--head-sha", required=True, metavar="SHA")
    resolve_mode = resolve_actor_parser.add_mutually_exclusive_group()
    resolve_mode.add_argument(
        "--list-candidates",
        action="store_true",
        help="print the distinct attesting logins (one per line) instead of resolving one",
    )
    resolve_mode.add_argument(
        "--permissions",
        metavar="PATH",
        help="JSON object of login -> permission; only bypass-capable non-bot logins are eligible",
    )
    resolve_actor_parser.set_defaults(handler=_handle_resolve_attested_actor)

    check_scope_bypass = subparsers.add_parser(
        "check-scope-bypass",
        help="compute whether a PR's diff is eligible for the automatic reviewer-scope bypass",
    )
    check_scope_bypass.add_argument("--base-sha", required=True, metavar="SHA")
    check_scope_bypass.add_argument(
        "--before", default="", metavar="SHA", help="pre-push head SHA (synchronize event only)"
    )
    check_scope_bypass.add_argument(
        "--after", default="", metavar="SHA", help="post-push head SHA (synchronize event only)"
    )
    check_scope_bypass.add_argument("--json-output", metavar="PATH")
    check_scope_bypass.add_argument(
        "--ci-delta",
        action="store_true",
        help="CI only (issue #639): leave tests, fixtures, issues/, evals/, reviewer-eval/ and "
        "generated agent mirrors out of the reviewed scope",
    )
    check_scope_bypass.add_argument(
        "--anchor-sha",
        default="",
        metavar="SHA",
        help="with --ci-delta: review only what the PR changed since this already-reviewed head",
    )
    check_scope_bypass.add_argument(
        "--review-exclusions",
        choices=("codex", "claude"),
        default="codex",
        help="with --ci-delta: claude keeps tests, fixtures and nested evals in scope (its R4) "
        "and only emits the paths, without the bypass decision",
    )
    check_scope_bypass.add_argument(
        "--emit-review-paths",
        default="",
        metavar="PATH",
        help="also write the reviewed paths and the anchor's treatment as JSON",
    )
    check_scope_bypass.set_defaults(handler=_handle_check_scope_bypass)

    find_anchor = subparsers.add_parser(
        "find-review-anchor",
        help="find the head an earlier run of a review workflow last reviewed (issue #639)",
    )
    find_anchor.add_argument("--profile", required=True, choices=("codex", "claude"))
    find_anchor.add_argument("--repo", required=True, metavar="OWNER/REPO")
    find_anchor.add_argument("--run-id", required=True, type=int)
    find_anchor.add_argument("--pr-number", required=True, type=int)
    find_anchor.add_argument("--head-ref", required=True)
    find_anchor.add_argument("--event-action", required=True)
    find_anchor.add_argument("--is-draft", required=True, choices=("true", "false"))
    find_anchor.add_argument("--temp-dir", required=True, metavar="DIR")
    find_anchor.add_argument("--github-output", required=True, metavar="PATH")
    find_anchor.add_argument("--result-out", default="", metavar="PATH")
    find_anchor.add_argument(
        "--pass",
        dest="review_pass",
        default="",
        choices=("", "general", "security"),
        help="the claude profile's pass whose anchor to find (Claude R3); claude profile only",
    )
    find_anchor.set_defaults(handler=_handle_find_review_anchor)

    claude_settings = subparsers.add_parser(
        "claude-review-settings", help="validate the Claude review's repository variables"
    )
    claude_settings.add_argument("--github-output", required=True, metavar="PATH")
    claude_settings.set_defaults(handler=_handle_claude_review_settings)

    claude_prompts = subparsers.add_parser(
        "claude-review-prompts", help="build the Claude review's reviewer prompts"
    )
    for flag in ("--scope", "--template", "--review-md", "--security-md", "--out-dir"):
        claude_prompts.add_argument(flag, required=True, metavar="PATH")
    claude_prompts.add_argument("--security-scope", default=None, metavar="PATH")
    claude_prompts.add_argument("--base-sha", required=True, metavar="SHA")
    claude_prompts.add_argument("--head-sha", required=True, metavar="SHA")
    claude_prompts.add_argument("--github-output", required=True, metavar="PATH")
    claude_prompts.add_argument(
        "--accepted-findings",
        default="",
        metavar="PATH",
        help="fetch-accepted-findings' JSON: the waivers go into the prompts as data (R17)",
    )
    claude_prompts.set_defaults(handler=_handle_claude_review_prompts)

    claude_patch = subparsers.add_parser(
        "claude-review-patch", help="write the pull request's patch for the Claude review"
    )
    claude_patch.add_argument("--scope", required=True, metavar="PATH")
    claude_patch.add_argument("--base-sha", required=True, metavar="SHA")
    claude_patch.add_argument("--head-sha", required=True, metavar="SHA")
    claude_patch.add_argument("--out", required=True, metavar="PATH")
    claude_patch.set_defaults(handler=_handle_claude_review_patch)

    claude_publish = subparsers.add_parser(
        "publish-claude-review", help="post the Claude review's findings and decide its check"
    )
    claude_publish.add_argument("--switched-off", default="false", choices=("true", "false"))
    claude_publish.add_argument("--scope", default="", metavar="PATH")
    claude_publish.add_argument("--security-scope", default=None, metavar="PATH")
    claude_publish.add_argument("--raw", default="", metavar="PATH")
    claude_publish.add_argument("--review-job", required=True)
    claude_publish.add_argument("--model", required=True)
    claude_publish.add_argument("--head-sha", required=True, metavar="SHA")
    claude_publish.add_argument(
        "--base-sha",
        default=None,
        metavar="SHA",
        help="where a file the pull request deletes is read for its fingerprint (R7, issue #835)",
    )
    claude_publish.add_argument("--run-attempt", required=True)
    claude_publish.add_argument("--repo", required=True, metavar="OWNER/REPO")
    claude_publish.add_argument("--pr-number", required=True, type=int)
    claude_publish.add_argument("--result-out", required=True, metavar="PATH")
    claude_publish.add_argument(
        "--accepted-findings",
        default="",
        metavar="PATH",
        help="fetch-accepted-findings' JSON: a finding a waiver matches is marked waived (R17)",
    )
    claude_publish.set_defaults(handler=_handle_publish_claude_review)

    headless_pass = subparsers.add_parser(
        "headless-review-pass", help="run one pass of the test headless Claude review"
    )
    headless_pass.add_argument("--route", required=True, choices=("sdk", "api"))
    headless_pass.add_argument(
        "--pass", dest="review_pass", required=True, choices=("general", "security")
    )
    headless_pass.add_argument("--prompt", required=True, metavar="PATH")
    headless_pass.add_argument("--model", required=True)
    headless_pass.add_argument("--checkout", required=True, metavar="DIR")
    headless_pass.add_argument("--out", required=True, metavar="PATH")
    headless_pass.set_defaults(handler=_handle_headless_review_pass)

    headless_summary = subparsers.add_parser(
        "headless-review-summary", help="compare the test headless Claude review's routes"
    )
    headless_summary.add_argument("--raw-dir", required=True, metavar="DIR")
    headless_summary.add_argument("--scope", default="", metavar="PATH")
    headless_summary.add_argument("--model", required=True)
    headless_summary.add_argument("--out", required=True, metavar="PATH")
    headless_summary.set_defaults(handler=_handle_headless_review_summary)

    carry_findings = subparsers.add_parser(
        "carry-findings",
        help="list the last reviewed run's blocking findings that still block (issue #639)",
    )
    carry_findings.add_argument("--base-sha", required=True, metavar="SHA")
    carry_findings.add_argument("--anchor-sha", default="", metavar="SHA")
    carry_findings.add_argument("--anchor-result", default="", metavar="PATH")
    carry_findings.add_argument("--pr-body-file", default="", metavar="PATH")
    carry_findings.add_argument("--repo", default="", metavar="OWNER/REPO")
    carry_findings.add_argument(
        "--pr-number",
        default="",
        metavar="N",
        help="the pull request whose comments may confirm a waiver (R7)",
    )
    carry_findings.add_argument("--json-output", required=True, metavar="PATH")
    carry_findings.set_defaults(handler=_handle_carry_findings)

    list_prior = subparsers.add_parser(
        "list-prior-findings",
        help="CI only (R20): the last reviewed run's own findings, cleaned, for the reviewers' "
        "prior-round briefing",
    )
    list_prior.add_argument("--anchor-result", required=True, metavar="PATH")
    list_prior.add_argument("--json-output", required=True, metavar="PATH")
    list_prior.set_defaults(handler=_handle_list_prior_findings)

    merge_carried = subparsers.add_parser(
        "merge-carried-findings",
        help="CI only (issue #639, R7): add the carried blocking findings to this run's "
        "codex-review-result so a later run's anchor still holds them",
    )
    merge_carried.add_argument("--result", required=True, metavar="PATH")
    merge_carried.add_argument("--carried", required=True, metavar="PATH")
    merge_carried.add_argument("--carried-count", default="", metavar="N")
    merge_carried.add_argument("--head-sha", default="", metavar="SHA")
    merge_carried.add_argument("--run-attempt", default="", metavar="N")
    merge_carried.set_defaults(handler=_handle_merge_carried_findings)

    run_codex_review = subparsers.add_parser(
        "run-codex-review",
        help="scope, dispatch, validate, and aggregate a full Codex delta review",
    )
    run_codex_review.add_argument("--base-sha", required=True, metavar="SHA")
    run_codex_review.add_argument("--output", metavar="PATH")
    run_codex_review.add_argument(
        "--ci-delta",
        action="store_true",
        help="CI only (issue #639): leave tests, fixtures, issues/, evals/, reviewer-eval/ and "
        "generated agent mirrors out of the reviewed scope",
    )
    run_codex_review.add_argument(
        "--anchor-sha",
        default="",
        metavar="SHA",
        help="with --ci-delta: review only what the PR changed since this already-reviewed head",
    )
    run_codex_review.add_argument(
        "--pr-base-sha",
        default="",
        metavar="SHA",
        help="with --anchor-sha on a merge ref: the event's base SHA, which compute-scope's carry "
        "uses, so the model gate narrows only what the carry also treats as narrowed (issue #1052)",
    )
    run_codex_review.add_argument(
        "--instructions-dir",
        metavar="PATH",
        help="new directory outside the checkout for the per-reviewer instruction files "
        "(default: a temporary directory, removed afterwards on a best-effort basis)",
    )
    run_codex_review.add_argument(
        "--allow-unsandboxed-fallback",
        action="store_true",
        help="when a sandbox probe confirms a reviewer's Codex sandbox cannot start (the Windows "
        "setup-refresh failure, issue #644), run it through codex-windows-guardrails: "
        "danger-full-access, no sandbox, this account's permissions and network. Passed by the "
        "local parity wrapper on Windows after it checks the fallback's files; CI never passes it",
    )
    run_codex_review.add_argument(
        "--sandbox-known-down",
        action="store_true",
        help="the caller already knows the Codex sandbox is down (an earlier cross-model-review "
        "had to fall back): treat the pre-dispatch probe as failed instead of running it",
    )
    run_codex_review.add_argument(
        "--accepted-findings",
        default="",
        metavar="PATH",
        help="fetch-accepted-findings' JSON (R7, R17): a blocking finding a waiver matches is "
        "recorded as waived, and the waivers brief the reviewers as data",
    )
    run_codex_review.add_argument(
        "--prior-findings",
        default="",
        metavar="PATH",
        help="list-prior-findings' JSON (R20): the last reviewed run's findings brief the "
        "reviewers, except security-reviewer, as data; the file is removed "
        "once read, and an unreadable one means no briefing",
    )
    run_codex_review.set_defaults(handler=_handle_run_codex_review)

    fetch_accepted = subparsers.add_parser(
        "fetch-accepted-findings",
        help="read a PR's Accepted Review Findings, open deferred issues and confirmations (R7)",
    )
    fetch_accepted.add_argument("--repo", default="", metavar="OWNER/REPO")
    fetch_accepted.add_argument("--pr-number", default="", metavar="N")
    fetch_accepted.add_argument(
        "--body-file",
        default="",
        metavar="PATH",
        help="read the waiver lines from this file instead of the PR body (the local list, R17)",
    )
    fetch_accepted.add_argument(
        "--gh", default="gh", metavar="PATH", help="the gh executable (CI passes an absolute path)"
    )
    fetch_accepted.add_argument(
        "--strict",
        action="store_true",
        help="exit 2 when an issue state, the comments or a role cannot be read (R19 publish)",
    )
    fetch_accepted.add_argument("--output", required=True, metavar="PATH")
    fetch_accepted.set_defaults(handler=_handle_fetch_accepted_findings)

    recheck_waivers = subparsers.add_parser(
        "recheck-waivers",
        help="re-check the waivers a review result applied against fresh accepted findings (R19)",
    )
    recheck_waivers.add_argument(
        "--accepted-findings",
        required=True,
        metavar="PATH",
        help="fetch-accepted-findings' JSON, read when the result is published",
    )
    recheck_waivers.add_argument(
        "--result",
        action="append",
        default=[],
        metavar="PATH",
        help="a codex-review-result or carried-findings file whose waived entries to re-check "
        "(repeatable)",
    )
    recheck_waivers.set_defaults(handler=_handle_recheck_waivers)

    narrow_accepted = subparsers.add_parser(
        "narrow-accepted-findings",
        help="keep only the accepted findings both the run's start and publish read (R19)",
    )
    narrow_accepted.add_argument("--start", required=True, metavar="PATH")
    narrow_accepted.add_argument("--fresh", required=True, metavar="PATH")
    narrow_accepted.add_argument("--output", required=True, metavar="PATH")
    narrow_accepted.set_defaults(handler=_handle_narrow_accepted_findings)

    check_trust_boundary = subparsers.add_parser(
        "check-trust-boundary",
        help="local, warn-only preview of codex-review's Tier-1 trust-boundary gate",
    )
    check_trust_boundary.add_argument(
        "--target", default="origin/main", metavar="REF", help="branch to diff against"
    )
    check_trust_boundary.set_defaults(handler=_handle_check_trust_boundary)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "handler"):
        parser.print_help()
        return 2
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())
