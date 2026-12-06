#!/usr/bin/env python3
"""Run this repository's CI `Codex delta review` locally, with CI's own settings.

`create-pr` calls this before the first push so blocking findings the CI job would raise
surface locally instead of one CI round at a time (issue #540). It wraps the exact entry
point the workflow uses (`python -m scripts.marketplace_ci run-codex-review`) and reads the
settings that must match CI from the workflow file itself, so they cannot drift:

  - CODEX_KIT_REVIEW_TIMEOUT_MS: the repository variable of that name when node confirms the bridge
    would accept it (as in CI, where the workflow takes `vars.CODEX_KIT_REVIEW_TIMEOUT_MS ||
    '<fallback>'`), else the fallback parsed from .github/workflows/marketplace-ci.yml.
  - Codex CLI pin and model variable name: read as data from scripts/marketplace_ci/
    review_contract.py (never imported, so the branch's code is not run to learn them); a differing
    local version only warns. A checkout without that file falls back to the workflow's pin.
  - Warns when the branch changed a Tier-1 file (list read from the base-tip copy).
  - Base: `origin/main` is fetched first (best effort); its tip SHA, used as CI's base.sha, is
    printed.
  - CODEX_KIT_REVIEW_MODEL: a repository variable (vars.*), not a workflow value, so it is
    read with `gh variable list --json`; when unset or unreadable the local Codex default is used
    and that is stated in the output.

On Windows a reviewer whose Codex sandbox cannot start (the "setup refresh" failure, issue #644)
is retried through codex-windows-guardrails without a sandbox, the way `cross-model-review` does:
the sandbox is tried first, and only a failing sandbox probe (never a reviewer's own text) switches
over. Guardrails must be enabled locally. The fallback runs the dispatcher from a snapshot of the
base tip, so a branch that edits the dispatcher keeps it (issue #676); it is skipped (sandbox
only, said in the output) only when the branch changes `.codex/config.toml`, which Codex reads from
the checkout. `--sandbox-down` says an earlier
`cross-model-review` already had to fall back, so the run starts unsandboxed without probing.

Exit codes: 0 clean, 1 blocking findings, 2 could not run (never a pass; this includes a missing,
malformed or contradictory result file, and a pre-existing or unwritable --output path), 3 not
applicable (this checkout has no marketplace CI to mirror).

This repository's own convention only.
"""

from __future__ import annotations

import argparse
import ast
import io
import json
import os
import re
import signal
import subprocess
import sys
import unicodedata
from pathlib import Path

WORKFLOW = Path(".github/workflows/marketplace-ci.yml")
ENTRY_POINT = Path("scripts/marketplace_ci/__main__.py")
CONTRACT = "scripts/marketplace_ci/review_contract.py"
TRUST_BOUNDARY = "scripts/marketplace_ci/trust_boundary.py"
# The one file the unsandboxed fallback still reads from the working tree: Codex reads the project's
# config (it can start MCP servers) from the checkout it runs in. Everything else the fallback runs
# (the dispatcher and what it imports) comes from a snapshot of the base tip's git objects, so a
# branch that edits those keeps the fallback (issue #676). A test pins this to run-codex-review's.
CHECKOUT_READ_FILES = (".codex/config.toml",)
MODEL_VARIABLE = "CODEX_KIT_REVIEW_MODEL"
TIMEOUT_VARIABLE = "CODEX_KIT_REVIEW_TIMEOUT_MS"
# The CI job's own timeout-minutes is 45; stay under it so a hung run can't outlive CI's budget.
RUN_TIMEOUT_SECONDS = 45 * 60
# Bound for every helper call (git, gh, codex --version): a stalled network or a credential prompt
# must fall through to the documented warning / exit 2 path instead of hanging the gate.
_HELPER_TIMEOUT_SECONDS = 60
# A model slug is data from a repository variable; pass it on only if the bridge would accept it.
_MODEL_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")  # identical to bridge-invoke.mjs
# Group 1: a literal value. Group 2: the fallback N in the workflow's `vars.<NAME> || 'N'` form.
_TIMEOUT_RE = re.compile(
    r"CODEX_KIT_REVIEW_TIMEOUT_MS:\s*"
    r"(?:\"?(\d+)\"?|\$\{\{[^}]*\|\|\s*'(\d+)'\s*\}\})"
)
# A timeout variable is data too. CI forwards it verbatim and bridge-invoke.mjs accepts it when
# `Number(value)` is a positive integer. JavaScript's number grammar is open-ended (0x10, 1e-0, +5,
# ...), so the wrapper asks node with the very same test, passing the value as an argument, never
# as code.
_NODE_TIMEOUT_CHECK = (
    "const n = Number(process.argv[1]); process.exit(Number.isInteger(n) && n > 0 ? 0 : 3)"
)
_PIN_RE = re.compile(r"npm install -g @openai/codex@(\d+\.\d+\.\d+)")
_VERSION_RE = re.compile(r"\d+\.\d+\.\d+")
_EXACT_VERSION_RE = re.compile(r"\d+\.\d+\.\d+")
# Only a CODEX_KIT_* name: the contract's name is set or removed in the child's environment, so it
# must not be able to name PATH or a credential variable.
_VARIABLE_NAME_RE = re.compile(r"CODEX_KIT_[A-Z0-9_]{1,50}")
_SLUG_RE = re.compile(r"^(?:https://github\.com/|git@github\.com:)([\w.-]+/[\w.-]+?)(?:\.git)?$")


_STEP_RE = re.compile(r"^\s*- name:", re.MULTILINE)


def _step_block(workflow_text: str, name_prefix: str) -> str:
    """The text of the workflow step whose `- name:` starts with `name_prefix` ("" if absent)."""
    start = re.search(rf"^\s*- name: {re.escape(name_prefix)}", workflow_text, re.MULTILINE)
    if not start:
        return ""
    following = _STEP_RE.search(workflow_text, start.end())
    return workflow_text[start.start() : following.start() if following else len(workflow_text)]


def parse_ci_settings(workflow_text: str) -> tuple[str, str] | None:
    """Return (timeout_ms, codex_pin) from the codex-review job's own steps, or None if missing.

    Anchored to the named steps so a comment or another job elsewhere in the file can't match.
    """
    timeout = _TIMEOUT_RE.search(_step_block(workflow_text, "Dispatch reviewers directly"))
    pin = _PIN_RE.search(_step_block(workflow_text, "Install Codex CLI"))
    if not timeout or not pin:
        return None
    return timeout.group(1) or timeout.group(2), pin.group(1)


def workflow_exports_model_variable(workflow_text: str, name: str) -> bool:
    """True when the dispatch step exports `name` from the repository variable of the same name,
    the way CI does for the model. The contract may only name a variable CI really exports.
    Matches the one-line `NAME: ${{ vars.NAME }}` form (optionally quoted, optionally followed by a
    comment), not a full YAML parse."""
    block = _step_block(workflow_text, "Dispatch reviewers directly")
    # Valid YAML around the same expression still counts: matching quotes, and a comment that
    # starts after whitespace (a `#` glued to the value is part of the value, not a comment).
    var = re.escape(name)
    pattern = rf"^\s*{var}:\s*(?P<q>[\"']?)\$\{{\{{\s*vars\.{var}\s*\}}\}}(?P=q)(?:\s+#.*)?\s*$"
    return re.search(pattern, block, re.MULTILINE) is not None


def read_contract_pins(contract_text: str) -> tuple[str, str] | None:
    """(Codex CLI version, model variable name) from the review contract's source, or None.

    Parsed with `ast`, not imported: the file is the branch's own, and learning two constants must
    not run its code. Only plain string-literal assignments count, and each value must have the
    shape CI uses (an x.y.z version, an upper-case variable name).
    """
    try:
        tree = ast.parse(contract_text)
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None
    found: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target, value = node.targets[0], node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            target, value = node.target, node.value
        else:
            continue
        if (
            isinstance(target, ast.Name)
            and target.id in ("CODEX_CLI_VERSION", "MODEL_VARIABLE")
            and isinstance(value, ast.Constant)
            and isinstance(value.value, str)
        ):
            found[target.id] = value.value
    version, variable = found.get("CODEX_CLI_VERSION"), found.get("MODEL_VARIABLE")
    if not (version and variable):
        return None
    if not (_EXACT_VERSION_RE.fullmatch(version) and _VARIABLE_NAME_RE.fullmatch(variable)):
        return None
    return version, variable


def _run(argv: list[str], **kwargs) -> subprocess.CompletedProcess[str] | None:
    kwargs.setdefault("timeout", _HELPER_TIMEOUT_SECONDS)
    kwargs.setdefault("encoding", "utf-8")
    try:
        return subprocess.run(argv, capture_output=True, text=True, check=False, **kwargs)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None


def _windows_job(pid: int) -> int | None:
    """A Windows job object holding process `pid`, so a kill also reaches every process it starts.

    A process `pid` starts before the assignment below stays outside the job; the caller's bounded
    wait still returns on time then. None off Windows, or when the job cannot be set up."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        return None
    process = kernel32.OpenProcess(0x0101, False, pid)  # PROCESS_SET_QUOTA | PROCESS_TERMINATE
    assigned = bool(process) and bool(kernel32.AssignProcessToJobObject(job, process))
    if process:
        kernel32.CloseHandle(process)
    if not assigned:
        kernel32.CloseHandle(job)
        return None
    return job


def _kill_windows_job(job: int | None) -> None:
    """End every process in a job from `_windows_job`; the job stays open."""
    if sys.platform != "win32" or job is None:
        return
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
    kernel32.TerminateJobObject(job, 1)


def _close_windows_job(job: int | None) -> None:
    """Close a job from `_windows_job`; processes still in it keep running."""
    if sys.platform != "win32" or job is None:
        return
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel32.CloseHandle(job)


def _run_in_group(
    argv: list[str], *, env: dict[str, str], timeout: float
) -> subprocess.CompletedProcess[str] | None:
    """Run `argv` so a timeout kills the whole tree (uv, node, codex): its own session on POSIX,
    a job object on Windows (see `_windows_job`)."""
    try:
        proc = subprocess.Popen(
            argv,
            # The pipes are read as UTF-8; a piped Python child would otherwise write the locale
            # codec (cp1252 on Windows).
            env={**env, "PYTHONIOENCODING": "utf-8"},
            text=True,
            encoding="utf-8",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=os.name == "posix",
        )
    except FileNotFoundError:
        return None
    job = None if os.name == "posix" else _windows_job(proc.pid)
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if os.name == "posix":
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            # Killing only the direct child would let a surviving descendant keep the pipes open.
            _kill_windows_job(job)
            proc.kill()  # also when the job could not be set up
        try:
            proc.communicate(timeout=_HELPER_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            pass  # a descendant still holds the pipes; the run is already abandoned
        return None
    finally:
        _close_windows_job(job)
    return subprocess.CompletedProcess(argv, proc.returncode, stdout, stderr)


def _origin_slug() -> str | None:
    """`owner/repo` of `origin`, so the variable lookup targets where this branch is pushed."""
    result = _run(["git", "remote", "get-url", "origin"])
    if result is None or result.returncode != 0:
        return None
    match = _SLUG_RE.match(result.stdout.strip())
    return match.group(1) if match else None


# R17 (issue #808): the accepted findings before a pull request exists, in the same line format as
# the PR body's `## Accepted Review Findings` section. Gitignored (`**/*.local.*`).
LOCAL_ACCEPTED_FINDINGS = Path(".claude/accepted-review-findings.local.md")


_NO_PR = "no pull requests found"


_PR_URL_RE = re.compile(r"https://github\.com/([A-Za-z0-9._-]+/[A-Za-z0-9._-]+)/pull/([0-9]+)")


def _open_pr() -> tuple[str, str] | tuple[str, None] | None:
    """The number and `owner/repo` of the open pull request for this branch, `("", None)` when
    there is none, or None when gh cannot tell (not installed, not signed in, no network): only
    gh's own "no pull requests found" answer, or a pull request that is not open, counts as none.
    The repository comes from the pull request's own URL, never from `origin`: gh may resolve
    the branch against another default repository, where the same number is another PR."""
    result = _run(
        ["gh", "pr", "view", "--json", "state,url", "--jq", 'select(.state == "OPEN") | .url']
    )
    if result is None:
        return None
    url = result.stdout.strip()
    if result.returncode == 0:
        if not url:
            return "", None
        match = _PR_URL_RE.fullmatch(url)
        return (match.group(2), match.group(1)) if match else None
    return ("", None) if result.returncode == 1 and _NO_PR in result.stderr else None


def _local_list_refusal() -> str | None:
    """Why the local list must not be read, by cross-model-review's helper rule (a symlink on its
    path, a copy git tracks, or git unable to tell), or None."""
    helper = Path(__file__).with_name("git-review-accepted-findings.py")
    try:
        import importlib.util

        spec = importlib.util.spec_from_file_location("git_review_accepted_findings", helper)
        if spec is None or spec.loader is None:
            raise ImportError(helper)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module._list_refusal()
    except Exception as exc:  # the helper is missing or broken: fail closed
        return f"its trust check could not run ({type(exc).__name__})"


def accepted_findings_source() -> tuple[list[str], str] | str | None:
    """`fetch-accepted-findings`' arguments for the list CI would read (R17): the open pull
    request's body when there is one, else the local file, else None. The second item names the
    source for the log. A string instead says why no list is read although one may apply."""
    pr = _open_pr()
    if pr is None:
        return "could not tell whether this branch has an open pull request"
    number, pr_slug = pr
    if number and pr_slug:
        return ["--repo", pr_slug, "--pr-number", number], f"the body of PR #{number}"
    slug = _origin_slug()
    if LOCAL_ACCEPTED_FINDINGS.is_file() or LOCAL_ACCEPTED_FINDINGS.is_symlink():
        refusal = _local_list_refusal()
        if refusal is not None:
            return f"{LOCAL_ACCEPTED_FINDINGS}: {refusal}"
        # With the repository, a `deferred` line's issue is checked as CI will once a PR exists.
        repo_args = ["--repo", slug] if slug else []
        return [*repo_args, "--body-file", str(LOCAL_ACCEPTED_FINDINGS)], str(
            LOCAL_ACCEPTED_FINDINGS
        )
    return None


def _gh_variable(name: str) -> str | None:
    """A repository variable's raw value, or None when it is unset or `gh` cannot read it."""
    slug = _origin_slug()
    repo_args = ["--repo", slug] if slug else []
    # `gh variable get` only exists in newer gh releases (absent in 2.45.0); `list --json` is older.
    selector = f'.[] | select(.name == "{name}") | .value'
    result = _run(["gh", "variable", "list", "--json", "name,value", "--jq", selector, *repo_args])
    if result is None or result.returncode != 0:
        return None
    return result.stdout.strip() or None


def resolve_model(variable: str = MODEL_VARIABLE) -> str | None:
    model = _gh_variable(variable)
    return model if model and _MODEL_RE.match(model) else None


def _is_bridge_timeout(value: str) -> bool | None:
    """True or False as bridge-invoke.mjs would decide for `value`; None when node could not say
    (not installed, timed out, crashed), which is not the same as a rejection."""
    result = _run(["node", "-e", _NODE_TIMEOUT_CHECK, "--", value])
    if result is None:
        return None
    return {0: True, 3: False}.get(result.returncode)


def resolve_timeout_ms(fallback: str) -> tuple[str, str]:
    """(timeout_ms, source) with source `variable`, `unset`, `rejected` or `unchecked`: the
    repository variable when the bridge would accept it (passed on verbatim, as CI does), else
    the workflow's fallback."""
    value = _gh_variable(TIMEOUT_VARIABLE)
    if value is None:
        return fallback, "unset"
    accepted = _is_bridge_timeout(value)
    if accepted is None:
        return fallback, "unchecked"
    return (value, "variable") if accepted else (fallback, "rejected")


def main() -> int:
    # git's and gh's output can hold any character; a piped stream defaults to the locale
    # codec (cp1252 on Windows), which cannot print all of it.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", required=True, metavar="PATH", help="result JSON (scratch dir)")
    parser.add_argument(
        "--sandbox-down",
        action="store_true",
        help="an earlier cross-model-review in this session already had to fall back to "
        "codex-windows-guardrails: start the reviewers unsandboxed instead of probing the sandbox",
    )
    args = parser.parse_args()
    # abspath, not resolve(): never follow a final-component symlink, so the existence check below
    # sees the path the caller named (a symlink is refused), not its target. (Before the chdir.)
    output = Path(os.path.abspath(args.output))

    # Resolve paths against the checkout root, not the cwd: a session sitting in a subdirectory
    # must not look like "no marketplace CI here", the one outcome the caller treats as a skip.
    top = _run(["git", "rev-parse", "--show-toplevel"])
    if top is not None and top.returncode == 0 and top.stdout.strip():
        os.chdir(top.stdout.strip())

    if not WORKFLOW.is_file() or not ENTRY_POINT.is_file():
        print("PARITY: no marketplace CI in this checkout; nothing to run.")
        return 3

    workflow_text = WORKFLOW.read_text(encoding="utf-8")
    settings = parse_ci_settings(workflow_text)
    if settings is None:
        print(f"PARITY: could not read the timeout and Codex pin from {WORKFLOW}.", file=sys.stderr)
        return 2
    timeout_ms, pin = settings

    # CI installs the workflow's pin and exports the workflow's model variable, so those are what
    # parity matches. The contract is a second copy that a test keeps equal; a disagreement is a
    # branch mid-change and is reported as a difference of its own, never adopted silently.
    model_variable: str | None = MODEL_VARIABLE
    differences: list[str] = []
    contract_file = Path(CONTRACT)
    if contract_file.is_file():
        try:
            pins = read_contract_pins(contract_file.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            pins = None
        if pins is None:
            print(
                f"PARITY: could not read the Codex pin and model variable from {CONTRACT}.",
                file=sys.stderr,
            )
            return 2
        contract_pin, contract_variable = pins
        if contract_pin != pin:
            print(
                f"PARITY WARNING: the workflow installs {pin} but the review contract pins "
                f"{contract_pin}; comparing against the workflow's, which is what CI runs."
            )
            differences.append(f"review contract pins {contract_pin}, workflow installs {pin}")
        if workflow_exports_model_variable(workflow_text, contract_variable):
            model_variable = contract_variable
        elif workflow_exports_model_variable(workflow_text, MODEL_VARIABLE):
            print(
                f"PARITY WARNING: the review contract names {contract_variable} as the model "
                f"variable but the workflow exports {MODEL_VARIABLE}; using {MODEL_VARIABLE}."
            )
            differences.append(
                f"model variable: the contract names {contract_variable}, "
                f"the workflow exports {MODEL_VARIABLE}"
            )
        else:
            # Guessing a name here would query a variable CI may never read.
            model_variable = None
            print(
                f"PARITY WARNING: the workflow exports neither {contract_variable} (the review "
                f"contract's model variable) nor {MODEL_VARIABLE}; no model variable is passed."
            )
    else:
        print("PARITY WARNING: no review contract in this checkout; using the workflow's pin.")

    codex = _run(["codex", "--version"])
    if codex is None or codex.returncode != 0:
        print("PARITY: the Codex CLI is not available locally; cannot run.", file=sys.stderr)
        return 2
    found = _VERSION_RE.search(codex.stdout)
    local_version = found.group(0) if found else "unknown"
    if local_version != pin:
        print(f"PARITY WARNING: local Codex CLI {local_version} differs from CI's pin {pin}.")
        differences.append(f"Codex CLI {local_version} vs CI's {pin}")

    # CI reviews against the PR's current base tip; a stale local origin/main would mean older
    # reviewer instructions.
    # The explicit refspec updates the tracking ref this script reads next, whatever the remote's
    # configured fetch refspec is (a plain `git fetch origin main` only does so under the default).
    fetch = _run(
        ["git", "fetch", "--quiet", "origin", "+refs/heads/main:refs/remotes/origin/main"],
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )
    if fetch is None or fetch.returncode != 0:
        print("PARITY WARNING: could not fetch origin/main; the local ref may be stale.")

    # CI passes the PR's base *tip* (github.event.pull_request.base.sha), and the entry point reads
    # each reviewer's .codex/agents/<name>.toml from exactly that SHA, so a merge-base would run
    # stale reviewer instructions on a long-lived branch. The entry point takes its own three-dot
    # diff.
    tip = _run(["git", "rev-parse", "--verify", "origin/main^{commit}"])
    base_sha = tip.stdout.strip() if tip and tip.returncode == 0 else ""
    if not base_sha:
        print("PARITY: could not resolve origin/main.", file=sys.stderr)
        return 2
    print(f"PARITY: base {base_sha[:12]} (tip of origin/main, as CI's base.sha).")

    # The checks below read HEAD's tree; the review must run on that same tree.
    head = _head_sha()
    if head is None:
        print("PARITY: could not resolve HEAD; cannot run.")
        return 2
    touched = tier1_touches(base_sha)
    if touched is None:
        print("PARITY WARNING: could not check whether review-dispatch files changed.")
    elif touched:
        print(
            "PARITY WARNING: this branch changes review-dispatch-critical files "
            f"({', '.join(touched)}). CI hard-refuses to dispatch on these, and this local run "
            "executes the branch's own copy of that code with your Codex credentials; treat a "
            "clean result as non-authoritative."
        )
    collisions = case_collisions()
    if collisions is None:
        print("PARITY: could not list this branch's tree to check for case collisions; cannot run.")
        return 2
    if collisions:
        print(
            "PARITY: this branch has paths that differ only in case "
            f"({_render_paths(collisions)}). On a case-insensitive checkout they are one file on "
            "disk, which the trust-boundary checks cannot see; cannot run."
        )
        return 2
    shadows = shadow_touches(base_sha)
    if shadows is None:
        print("PARITY WARNING: could not check whether this branch adds an import shadow.")
    else:
        shadow_names, symlinks = shadows
        if symlinks:
            # The result records paths, not file modes, so it could never account for these.
            print(
                "PARITY: this branch adds or changes a symlink under scripts/ or at the top level "
                f"({_render_paths(symlinks)}). CI refuses to dispatch on it, and this run could "
                "not verify what the symlink stands in for; cannot run."
            )
            return 2
        if shadow_names:
            print(
                "PARITY WARNING: this branch adds files that can shadow a review-dispatch module "
                f"({_render_paths(shadow_names)}). CI hard-refuses to dispatch on these; treat a "
                "clean result as non-authoritative."
            )
    # What the result's `advisory.paths` must include, from base-anchored checks; None when either
    # check could not run, which leaves the result's own field unverified.
    expected = (
        None if touched is None or shadows is None else sorted(set(touched) | set(shadows[0]))
    )

    if (output.parent.resolve() / output.name).is_relative_to(Path.cwd().resolve()):
        print(f"PARITY: --output {output} is inside the checkout; use a scratch directory.")
        return 2
    # The child writes its result only after the whole (10 to 40 minute) review, so a missing or
    # unwritable directory must be caught here, not at the end of an expensive run.
    if not output.parent.is_dir() or not os.access(output.parent, os.W_OK):
        print(f"PARITY: the directory for --output ({output.parent}) is missing or not writable.")
        return 2
    # Never delete or overwrite anything: a pre-existing path (file, directory or symlink, even a
    # dangling one) is refused. The caller names a fresh file per run, so no stale result exists.
    if output.is_symlink():
        print(f"PARITY: --output is a symlink ({output}); pass a new path (nothing is followed).")
        return 2
    if output.exists():
        print(f"PARITY: {output} already exists; pass a new --output path (nothing is deleted).")
        return 2
    # Beside --output, so the per-reviewer instruction files never touch the checkout. Refused when
    # it already exists (symlinks included): the child would write through it.
    instructions_dir = output.with_name(f"{output.stem}-instructions")
    if instructions_dir.is_symlink() or instructions_dir.exists():
        print(f"PARITY: {instructions_dir} already exists; pass a new --output path.")
        return 2

    timeout_ms, timeout_source = resolve_timeout_ms(timeout_ms)
    env: dict[str, str] = {**os.environ, TIMEOUT_VARIABLE: timeout_ms}
    if timeout_source == "variable":
        print(f"PARITY: timeout {timeout_ms} ms (from repository variable {TIMEOUT_VARIABLE}).")
    elif timeout_source == "unchecked":
        differences.append("timeout: the workflow fallback, which CI may not use")
        print(
            f"PARITY WARNING: could not check {TIMEOUT_VARIABLE} with node as the bridge does; "
            f"using the workflow fallback, {timeout_ms} ms, which may differ from CI."
        )
    elif timeout_source == "rejected":
        differences.append("timeout: the workflow fallback, where CI would fail")
        print(
            f"PARITY WARNING: {TIMEOUT_VARIABLE} is set but not a positive integer the bridge "
            f"accepts; using the workflow fallback, {timeout_ms} ms. CI would fail on it."
        )
    else:
        print(
            f"PARITY: timeout {timeout_ms} ms (workflow fallback; "
            f"{TIMEOUT_VARIABLE} unset or unreadable)."
        )
    model = resolve_model(model_variable) if model_variable else None
    if model_variable and model:
        env[model_variable] = model
        print(f"PARITY: model {model} (from repository variable {model_variable}).")
    else:
        env.pop(model_variable or MODEL_VARIABLE, None)
        if model_variable:
            print(f"PARITY WARNING: {model_variable} unset or unreadable; using the local default.")
        else:
            print("PARITY WARNING: no model variable known for CI; using the local default.")
        differences.append("model: the local default, not CI's")
    accepted_args: list[str] = []
    source = accepted_findings_source()
    if isinstance(source, str):
        print(f"PARITY WARNING: accepted review findings not read: {source}.")
        differences.append("accepted findings: not read, so waived findings block here")
    elif source is not None:
        fetch_args, label = source
        accepted = output.with_name(f"{output.stem}-accepted.json")
        if accepted.is_symlink() or accepted.exists():
            print(f"PARITY: {accepted} already exists; pass a new --output path.")
            return 2
        fetched = _run(
            ["uv", "run", "python", "-m", "scripts.marketplace_ci", "fetch-accepted-findings",
             *fetch_args, "--output", str(accepted)]
        )  # fmt: skip
        if fetched is not None and fetched.returncode == 0:
            accepted_args = ["--accepted-findings", str(accepted)]
            print(f"PARITY: accepted review findings from {label}.")
        else:
            print(f"PARITY WARNING: could not read the accepted review findings from {label}.")
            differences.append("accepted findings: not read, so waived findings block here")
    if differences:
        print(
            "PARITY NOTE: this run is not a prediction of CI's result "
            f"({'; '.join(differences)}). Treat a clean result as indicative only."
        )

    argv = [
        "uv", "run", "python", "-m", "scripts.marketplace_ci", "run-codex-review",
        "--base-sha", base_sha, "--instructions-dir", str(instructions_dir),
        *accepted_args, "--output", str(output),
    ]  # fmt: skip
    use_fallback, fallback_note = fallback_decision(base_sha)
    if fallback_note:
        print(fallback_note)
    if use_fallback:
        argv.append("--allow-unsandboxed-fallback")
        if args.sandbox_down:
            argv.append("--sandbox-known-down")
    elif args.sandbox_down:
        print(
            "PARITY WARNING: --sandbox-down was given but the fallback is unavailable; "
            "sandbox only."
        )
    if _head_sha() != head:
        print(_HEAD_MOVED)
        return 2
    result = _run_in_group(argv, env=env, timeout=RUN_TIMEOUT_SECONDS)
    if result is None:
        print("PARITY: run-codex-review could not be started or timed out.", file=sys.stderr)
        return 2
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    if result.returncode not in (0, 1):
        if use_fallback and not args.sandbox_down and result.returncode == 2:
            hint = sandbox_rerun_hint(output)
            if hint:
                print(hint)
        return 2
    if _head_sha() != head:
        print(_HEAD_MOVED)
        return 2
    # Fail closed: an exit status alone is not evidence that a review ran and what it concluded.
    data = _read_result(output)
    if data is None:
        print(f"PARITY: exit {result.returncode} but no valid result at {output}; cannot run.")
        return 2
    blocking = data["blocking"]
    if blocking != (result.returncode == 1):
        print(f"PARITY: exit {result.returncode} contradicts the result (blocking={blocking}).")
        return 2
    lines, contradiction = coverage_and_advisory(data, expected)
    if contradiction:
        print(contradiction)
        return 2
    for line in lines:
        print(line)
    return result.returncode


# The failure code `run-codex-review` writes per failed reviewer when the Codex sandbox, not the
# review, is what failed (issues #644/#652/#676). The wording that decides it lives in one place,
# scripts/marketplace_ci/review.py (`classify_failure`), so this wrapper keeps no copy of it.
# Advisory only: it decides whether to print a hint, never what runs.
_SANDBOX_FAILURE_CODE = "sandbox_setup_refresh_failed"


def sandbox_rerun_hint(output: Path) -> str | None:
    """A line telling the caller to rerun with `--sandbox-down`, when a could-not-run result names
    reviewers that failed on the Codex sandbox, else None. The sandbox probe can pass while
    reviewers still fail on a flaky sandbox (issue #652); `--sandbox-down` skips the probe and
    starts the fallback-eligible reviewers through the guardrails fallback. Data only: the result
    is read, never acted on, and its reviewer names are printed through `_render_paths` (issue
    #898): a name is branch-controlled text, so it must not end the line or forge a `PARITY:`
    line."""
    try:
        data = json.loads(output.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    failed = data.get("dispatch_failed") if isinstance(data, dict) else None
    if not isinstance(failed, list):
        return None
    names = sorted(
        {
            str(entry.get("reviewer"))
            for entry in failed
            if isinstance(entry, dict) and entry.get("code") == _SANDBOX_FAILURE_CODE
        }
    )
    if not names:
        return None
    provenance = data.get("provenance")
    provenance = provenance if isinstance(provenance, dict) else {}
    ran_unsandboxed = provenance.get("unsandboxed_reviewers")
    probe_log = provenance.get("sandbox_probe")
    ran = set(ran_unsandboxed) if isinstance(ran_unsandboxed, list) else set()
    probe_was_down = isinstance(probe_log, list) and any(
        isinstance(line, str) and ": down" in line for line in probe_log
    )
    # Reviewers the fallback cannot take (their path list is over its limit, issue #816) run
    # sandboxed whatever the flag, so --sandbox-down cannot help them.
    results = data.get("reviewer_results")
    results = results if isinstance(results, dict) else {}
    over_cap = {
        name
        for name, entry in results.items()
        if isinstance(entry, dict) and entry.get("fallback_over_cap") is True
    }
    # Per reviewer: one that already ran unsandboxed would just repeat that mode with
    # --sandbox-down. A down probe alone does not mean a reviewer ran unsandboxed, so the others
    # keep the advice.
    capped = [name for name in names if name in over_cap]
    already = [name for name in names if name in ran and name not in over_cap]
    fresh = [name for name in names if name not in ran and name not in over_cap]
    lines = []
    if capped:
        lines.append(
            f"PARITY: {_render_paths(capped)} reported a Codex sandbox failure, and --sandbox-down "
            "cannot help: the path list is over the unsandboxed fallback's path limit, so they "
            "always run in the sandbox. Fix the sandbox (quit the Codex desktop app and rerun) "
            "or split the change."
        )
    if already:
        lines.append(
            f"PARITY: {_render_paths(already)} reported a Codex sandbox failure although they "
            "already ran unsandboxed; --sandbox-down would repeat that mode. Quit the Codex "
            "desktop app and rerun."
        )
    if fresh:
        evidence = (
            "the sandbox probe reported the sandbox down, but they did not run unsandboxed"
            if probe_was_down
            else "their own text, which the sandbox probe did not confirm"
        )
        lines.append(
            f"PARITY: {_render_paths(fresh)} reported a Codex sandbox failure ({evidence}). "
            "--sandbox-down skips the probe and starts the fallback-eligible reviewers through the "
            "guardrails fallback (unsandboxed: no sandbox, this account's permissions, network); "
            "rerun with it only if you accept that."
        )
    return "\n".join(lines)


# Keys every completed run-codex-review result carries (scripts/marketplace_ci/__main__.py
# builds the payload; a drift test checks each is still written there).
_RESULT_LIST_KEYS = ("reviewed_paths", "reviewers", "structural_findings", "findings")
# What a clean result does not cover (issue #713); shapes checked by `_valid_coverage` and
# `_valid_advisory`.
_RESULT_DICT_KEYS = ("coverage", "advisory")


def _str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _valid_coverage(value: object) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("complete"), bool)
        and _str_list(value.get("uncovered_paths"))
        and _str_list(value.get("general_correctness_reviewers"))
        and value["complete"] == (not value["uncovered_paths"])
    )


# Every reason review.py's `review_advisory` gives; a drift test keeps the two equal. The result
# is branch-produced, so a reason outside this set makes it not a valid result.
_ADVISORY_REASONS = frozenset(
    {"review-dispatch-critical", "reviewer-steering", "reviewer-definition", "import-shadow"}
)


def _valid_advisory(value: object) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("advisory"), bool)
        and _str_list(value.get("paths"))
        and _str_list(value.get("reasons"))
        and set(value["reasons"]) <= _ADVISORY_REASONS
        and value["advisory"] == bool(value["paths"])
    )


# At most this many paths go into one printed line; the result file keeps them all.
_PRINTED_PATHS_CAP = 20


def _render_paths(paths: list[str]) -> str:
    """Paths for a printed line. They are branch-controlled file names (a newline, a backtick or
    instruction-shaped text is a legal name), so each is printed JSON-quoted and ASCII-escaped:
    one name can never end the line, forge a `PARITY:` line, or fail to encode."""
    shown = ", ".join(json.dumps(p) for p in paths[:_PRINTED_PATHS_CAP])
    rest = len(paths) - _PRINTED_PATHS_CAP
    return f"{shown} (and {rest} more)" if rest > 0 else shown


# Copies of review.py's SCRIPTS_SHADOW_PATTERN and TOP_LEVEL_SHADOW_PATTERN, the two name patterns
# CI's "adds an importable top-level shadow" step greps for. This wrapper does not import the
# branch's review.py (that is the code under suspicion); a drift test keeps the three copies equal.
_SCRIPTS_SHADOW_PATTERN = (
    r"^scripts/(.*/)?__pycache__(/|$)|^scripts/.*\.(pyc|pyw|pyd|so)$|^scripts/.*/__init__\.|"
    r"^scripts/marketplace_ci/(__init__|__main__|review|review_contract|review_verifiers|"
    r"git_state|registry|sync_plan|conversion|prefix_check|pr_policy)(/|$)"
)
_TOP_LEVEL_SHADOW_PATTERN = r"^[^/]+\.(py|pyc|pyw|pyd|so)$|^[^/]+/__init__\.[^/]+$|^\.venv(/|$)"
# Without case, as review.py matches them: see `case_collisions` for why.
_SHADOW_RE = re.compile(
    f"(?:{_SCRIPTS_SHADOW_PATTERN})|(?:{_TOP_LEVEL_SHADOW_PATTERN})", re.DOTALL | re.IGNORECASE
)


def case_collisions() -> list[str] | None:
    """Paths in HEAD's tree (files and every directory above them) that equal another HEAD path
    once case is folded, or None when git could not say. On a case-insensitive checkout (Windows,
    macOS) both land on one file on disk, so a branch's `Scripts/marketplace_ci/review.py` can
    overwrite the real `scripts/...` module while every name check here, made for CI's
    case-sensitive Linux, sees an unrelated new path. Refused on every platform, so the verdict
    does not depend on the file system."""
    files = _git_z(["ls-tree", "-r", "-z", "--name-only", "HEAD"])
    if files is None:
        return None
    paths = set(files)
    for file in files:
        parts = file.split("/")
        paths.update("/".join(parts[:i]) for i in range(1, len(parts)))
    groups: dict[str, set[str]] = {}
    for path in paths:
        groups.setdefault(_case_key(path), set()).add(path)
    return sorted(p for group in groups.values() if len(group) > 1 for p in group)


def _case_key(path: str) -> str:
    """A key two names share when a case-insensitive file system may store them as one: NFC (macOS
    normalizes), then upper() (NTFS compares by simple uppercase, so dotless `ı` equals `i`), then
    casefold(). Broader than any one file system, which only adds refusals."""
    return unicodedata.normalize("NFC", path).upper().casefold()


_HEAD_MOVED = (
    "PARITY: HEAD changed during this run, so the review did not cover the tree the "
    "trust-boundary checks inspected; cannot run. Run again on a settled checkout."
)


def _head_sha() -> str | None:
    done = _run(["git", "rev-parse", "--verify", "HEAD^{commit}"])
    if done is None or done.returncode != 0:
        return None
    return done.stdout.strip() or None


def _git_z(argv: list[str]) -> list[str] | None:
    done = _run(["git", *argv], encoding="utf-8", errors="surrogateescape")
    if done is None or done.returncode != 0:
        return None
    return [field for field in done.stdout.split("\0") if field]


def shadow_touches(base_sha: str) -> tuple[list[str], list[str]] | None:
    """(added files that can shadow a review-dispatch module, symlinks added or changed under
    scripts/ or at the top level) since the merge-base with `base_sha`, or None when git could not
    say. A port of CI's refuse step of the same name: committed changes only, like CI."""
    merge_base = _run(["git", "merge-base", base_sha, "HEAD"])
    if merge_base is None or merge_base.returncode != 0 or not merge_base.stdout.strip():
        return None
    base = merge_base.stdout.strip()
    added = _git_z(["diff", "-z", "--no-renames", "--name-only", "--diff-filter=AT", base, "HEAD"])
    raw = _git_z(["diff", "-z", "--raw", "--no-renames", "--diff-filter=ATM", base, "HEAD"])
    if added is None or raw is None or len(raw) % 2:
        return None
    names = sorted(p for p in added if _SHADOW_RE.search(p))
    links = sorted(
        path
        for meta, path in zip(raw[::2], raw[1::2], strict=True)
        # Folded like every other name here: `Scripts/` is scripts/ on a case-insensitive checkout.
        if meta.split(" ")[1:2] == ["120000"]
        and (_case_key(path).startswith("scripts/") or "/" not in path)
    )
    return names, links


def coverage_and_advisory(data: dict, expected: list[str] | None) -> tuple[list[str], str | None]:
    """(lines to print, a contradiction message or None) for a result `_read_result` accepted.

    The result's `coverage` and `advisory` come from the branch's own copy of run-codex-review, so
    a branch could clear them. `expected` is what the base-anchored checks (`tier1_touches`,
    `shadow_touches`) found: every path in it must be in the result's advisory paths, or the result
    is not trusted. None (a check could not run) leaves the field unverified, so the result is
    advisory whatever it says. A result with neither field (`_read_result`'s legacy case) is
    always advisory: nothing in it says what it covered."""
    if not any(key in data for key in _RESULT_DICT_KEYS):
        return [
            "PARITY WARNING: the result has no `coverage` or `advisory` field (this branch's "
            "run-codex-review is older than issue #713), so neither could be checked.",
            "PARITY: ADVISORY: treat a clean result as advisory, not a full pass "
            "(the result file's `coverage` and `advisory` fields).",
        ], None
    coverage, advisory = data["coverage"], data["advisory"]
    missing = sorted(set(expected or ()) - set(advisory["paths"]))
    if missing:
        return [], (
            "PARITY: the result contradicts the base-SHA trust-boundary check: it does not mark "
            f"{_render_paths(missing)} as advisory; cannot run."
        )
    lines = []
    if expected is None:
        lines.append(
            "PARITY WARNING: the result's advisory field could not be checked against the base SHA."
        )
    if not coverage["complete"]:
        lines.append(
            "PARITY WARNING: this code has no credited general-correctness coverage (no such "
            "reviewer was given it, or its review was inconclusive): "
            f"{_render_paths(coverage['uncovered_paths'])}."
        )
    if advisory["advisory"]:
        lines.append(
            "PARITY WARNING: this branch changes what runs or steers the reviewers ("
            f"{_render_paths(advisory['reasons'])}: {_render_paths(advisory['paths'])})."
        )
    if lines:
        lines.append(
            "PARITY: ADVISORY: treat a clean result as advisory, not a full pass "
            "(the result file's `coverage` and `advisory` fields)."
        )
    return lines, None


def _read_result(output: Path) -> dict | None:
    """A completed run-codex-review result, parsed once, or None if the file isn't one.

    Completed means the payload `_handle_run_codex_review` writes: a non-empty string `mode`, the
    list fields above, well-formed `coverage` and `advisory` objects, and a boolean `blocking`.
    Anything else (missing, unreadable, truncated, or the entry point's `error` payload) is not
    evidence that a review ran.
    """
    try:
        data = json.loads(output.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    mode, blocking = data.get("mode"), data.get("blocking")
    if not (isinstance(mode, str) and mode and isinstance(blocking, bool)):
        return None
    if not all(isinstance(data.get(key), list) for key in _RESULT_LIST_KEYS):
        return None
    if not any(key in data for key in _RESULT_DICT_KEYS):
        # A dispatcher older than issue #713 (an installed wrapper on a branch cut before it)
        # writes neither field; `coverage_and_advisory` then reports the result as advisory.
        return data
    if not (_valid_coverage(data.get("coverage")) and _valid_advisory(data.get("advisory"))):
        return None
    return data


def fallback_touches(base_sha: str) -> list[str] | None:
    """CHECKOUT_READ_FILES whose working-tree content differs from the branch's merge-base with
    `base_sha`, or None when git could not say. Codex reads these from the working tree, so
    committed, staged and unstaged edits all count; a single-ref `git diff` covers all three,
    where `base...HEAD` would miss anything not yet committed."""
    merge_base = _run(["git", "merge-base", base_sha, "HEAD"])
    if merge_base is None or merge_base.returncode != 0 or not merge_base.stdout.strip():
        return None
    diff = _run(
        ["git", "diff", "--name-only", merge_base.stdout.strip(), "--", *CHECKOUT_READ_FILES]
    )
    if diff is None or diff.returncode != 0:
        return None
    return [line for line in diff.stdout.splitlines() if line]


def fallback_decision(base_sha: str, platform: str = sys.platform) -> tuple[bool, str]:
    """(use the guardrails fallback, one line to print). Windows only: the dispatcher refuses
    elsewhere, where the sandbox works. `run-codex-review` runs the dispatcher and everything it
    imports from a snapshot of the base tip, so a branch that edits them keeps the fallback (the
    Tier-1 warning above discloses it). A branch that changed `.codex/config.toml`, which Codex
    reads from the checkout, gets no fallback (sandbox only, said plainly)."""
    if platform != "win32":
        return False, ""
    changed = fallback_touches(base_sha)
    if changed is None:
        return False, (
            "PARITY WARNING: could not compare .codex/config.toml with the base; "
            "running sandboxed only."
        )
    if changed:
        return False, (
            "PARITY WARNING: this branch changes a file Codex reads from the checkout ("
            + ", ".join(changed)
            + "); running sandboxed only."
        )
    return True, (
        "PARITY: if the Codex sandbox cannot start, reviewers fall back to "
        "codex-windows-guardrails (danger-full-access: no sandbox, this account's permissions, "
        "network), as cross-model-review does; a sandbox probe decides, and guardrails must be "
        "enabled locally."
    )


def tier1_touches(base_sha: str) -> list[str] | None:
    """Tier-1 (review-dispatch-critical) files this branch changed since `base_sha`, or None.

    CI hard-refuses to dispatch when a PR changes these, because the PR would control the code
    that runs with the review credentials. The file list is read from the `base_sha` copy of
    trust_boundary.py, never the branch's own copy, so the branch cannot shrink it.
    """
    shown = _run(["git", "show", f"{base_sha}:{TRUST_BOUNDARY}"])
    if shown is None or shown.returncode != 0:
        return None
    try:
        for node in ast.parse(shown.stdout).body:
            if (
                isinstance(node, ast.Assign)
                and isinstance(node.value, ast.Call)
                and any(isinstance(t, ast.Name) and t.id == "TIER1_FILES" for t in node.targets)
            ):
                paths = sorted(ast.literal_eval(node.value.args[0]))  # frozenset({...})
                break
        else:
            return None
    except (
        SyntaxError,
        ValueError,
        AttributeError,
        IndexError,
        TypeError,
        RecursionError,
        MemoryError,
    ):
        return None
    diff = _run(["git", "diff", "--name-only", f"{base_sha}...HEAD", "--", *paths])
    if diff is None or diff.returncode != 0:
        return None
    return [line for line in diff.stdout.splitlines() if line]


def _guarded_main() -> int:
    # An uncaught exception would exit 1, which the caller reads as "blocking findings".
    try:
        return main()
    except Exception as exc:
        print(f"PARITY: unexpected failure: {exc!r}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(_guarded_main())
