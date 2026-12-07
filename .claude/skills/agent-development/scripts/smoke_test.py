#!/usr/bin/env python3
"""Persisted smoke test for agent-development: frontmatter validity, Bash-grant
usage, referenced-script existence, Additional-Resources table file existence,
and Frontmatter-Summary/documented-field cross-consistency -- structural checks
only, since this is a conversational, reference-driven skill with no executable
logic of its own to simulate beyond the two scripts it shells out to (which own
their own correctness)."""

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import types

SKILL_DIR = pathlib.Path(__file__).resolve().parent.parent
SKILL_MD = SKILL_DIR / "SKILL.md"


def _offline_trigger_env(tmp_path):
    """Return an environment that runs test-agent-trigger.sh offline, with a stub classifier.

    A `claude` stub that exits 1 comes first on PATH, so the native session is inconclusive and
    the script falls back to the classifier, while every other tool stays reachable. A
    `python3` wrapper runs this interpreter, so no symlink (a privilege on Windows) is needed.
    """
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    python = pathlib.Path(sys.executable).as_posix()
    for name, text in (
        ("claude", "#!/bin/sh\nexit 1\n"),
        ("python3", f'#!/bin/sh\nexec "{python}" "$@"\n'),
    ):
        path = bin_dir / name
        path.write_text(text, encoding="utf-8", newline="\n")
        path.chmod(0o755)
    # On Windows shutil.which finds only names with a PATHEXT extension, so it finds this
    # wrapper, which the script treats as no usable claude: the classifier answers instead.
    (bin_dir / "claude.cmd").write_text("@exit /b 1\r\n", encoding="utf-8", newline="")
    stub = tmp_path / "stub_classifier.py"
    stub.write_text("print('{\"triggered\": true}')\n", encoding="utf-8")
    return {
        **os.environ,
        "PATH": os.pathsep.join([str(bin_dir), os.environ.get("PATH", "")]),
        "AGENT_TRIGGER_LLM_COMMAND": f'"{sys.executable}" "{stub}"',
    }


_TRIGGER_SCRIPT = SKILL_DIR / "scripts" / "test-agent-trigger.sh"
# The embedded program's first statement: everything above it is definitions.
_TRIGGER_MAIN_MARKER = "agent_path = Path(sys.argv[1])"


def _load_trigger_script():
    """Return (python_body, namespace) for test-agent-trigger.sh's last embedded Python block.

    Only the definitions above _TRIGGER_MAIN_MARKER are executed. Returns None when the script is
    absent, and raises when the marker is missing: without it the whole program would run instead.
    """
    if not _TRIGGER_SCRIPT.is_file():
        return None
    text = _TRIGGER_SCRIPT.read_text(encoding="utf-8")
    body = text.split("<<'PY'\n")[-1].split("\nPY\n", 1)[0]
    definitions, found, _ = body.partition(_TRIGGER_MAIN_MARKER)
    if not found:
        raise RuntimeError(
            f"test-agent-trigger.sh no longer contains {_TRIGGER_MAIN_MARKER!r}; "
            "update _TRIGGER_MAIN_MARKER in smoke_test.py"
        )
    ns = {}
    # Test code: runs the definitions embedded in this repository's own trigger script.
    exec(definitions, ns)  # nosec B102  # pylint: disable=exec-used
    return body, ns


def _frontmatter_and_body():
    text = SKILL_MD.read_text(encoding="utf-8")
    header_end = text.find("\n---\n", 4) + 5
    return text[:header_end], text[header_end:], text


def check_frontmatter():
    text = SKILL_MD.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return False, "SKILL.md does not start with a frontmatter block"
    end = text.find("\n---\n", 4)
    if end == -1:
        return False, "frontmatter block is never closed"
    fm = text[4:end]
    if not re.search(r"^name:", fm, re.MULTILINE) or not re.search(
        r"^description:", fm, re.MULTILINE
    ):
        return False, "missing required frontmatter field ('name' or 'description')"
    return True, "frontmatter present and closed"


def _granted_bash_tokens(frontmatter):
    fm_line_match = re.search(r"^allowed-tools:\s*(.+)$", frontmatter, re.MULTILINE)
    if not fm_line_match:
        return None
    bash_blocks = re.findall(r"Bash\(([^)]+)\)", fm_line_match.group(1))
    tokens = []
    for block in bash_blocks:
        for token in block.split():
            tokens.append(token.split(":")[0])
    return tokens


def check_bash_grants():
    frontmatter, body, _ = _frontmatter_and_body()
    tokens = _granted_bash_tokens(frontmatter)
    if tokens is None:
        return True, "no allowed-tools line found (skip)"
    if not tokens:
        return True, "no Bash(...) grants found (skip)"
    unused = []
    for t in tokens:
        needle = t.split("/")[-1] if "/" in t else t
        if not re.search(rf"\b{re.escape(needle)}\b", body):
            unused.append(t)
    if unused:
        return False, "Bash grant(s) never referenced anywhere in the body: " + ", ".join(
            sorted(set(unused))
        )
    return True, f"all {len(set(tokens))} distinct Bash grant(s) referenced in the body"


def check_scripts_exist():
    frontmatter, _, _ = _frontmatter_and_body()
    tokens = _granted_bash_tokens(frontmatter)
    if not tokens:
        return True, "no allowed-tools/Bash grants found (skip)"
    path_like = [t for t in tokens if "/" in t and re.search(r"\.(sh|py|mjs|js)$", t)]
    if not path_like:
        return True, "no file-path-shaped Bash grants found (skip)"
    missing = [
        p for p in path_like if not (SKILL_DIR / p.removeprefix("${CLAUDE_SKILL_DIR}/")).is_file()
    ]
    if missing:
        return False, "referenced script(s) do not exist: " + ", ".join(missing)
    return True, f"all {len(path_like)} referenced script(s) exist"


def check_reference_table_files_exist():
    _, _, text = _frontmatter_and_body()
    idx = text.find("## Reference Guide")
    if idx == -1:
        return True, "no '## Reference Guide' section found (skip)"
    section = text[idx:]
    link_targets = re.findall(r"\]\(([^)]+)\)", section)
    backtick_targets = re.findall(r"\|\s*`([^`]+)`\s*\|", section)
    targets = {
        t
        for t in set(link_targets) | set(backtick_targets)
        if "<" not in t and "." in t.rsplit("/", 1)[-1]
    }
    if not targets:
        return True, "no file paths found in '## Reference Guide' (skip)"
    missing = [t for t in targets if not (SKILL_DIR / t).is_file()]
    if missing:
        return False, "'## Reference Guide' file(s) do not exist: " + ", ".join(sorted(missing))
    return True, f"all {len(targets)} '## Reference Guide' file path(s) exist"


def check_frontmatter_fields_documented():
    _, _, text = _frontmatter_and_body()
    table_start = text.find("### Frontmatter Summary")
    if table_start == -1:
        return True, "no '### Frontmatter Summary' section found (skip)"
    table_end = text.find("\n### ", table_start + 10)
    table_section = text[table_start : table_end if table_end != -1 else None]
    rows = re.findall(r"^\|\s*(\w+)\s*\|", table_section, re.MULTILINE)
    field_names = [r for r in rows if r != "Field"]
    if not field_names:
        return True, "no field rows found in Frontmatter Summary table (skip)"
    before_table = text[:table_start]
    missing = [
        f
        for f in field_names
        if not re.search(rf"^### {re.escape(f)}\b", before_table, re.MULTILINE)
    ]
    if missing:
        return False, (
            "Frontmatter Summary table lists field(s) with no matching "
            "'### <field>' subsection above: " + ", ".join(missing)
        )
    return True, (
        f"all {len(field_names)} Frontmatter Summary field(s) have a "
        "matching '### <field>' subsection"
    )


def check_trigger_script_detection_helpers():
    loaded = _load_trigger_script()
    if loaded is None:
        return True, "scripts/test-agent-trigger.sh not found (skip)"
    body, ns = loaded

    def rate_limit(status):
        return json.dumps({"type": "rate_limit_event", "rate_limit_info": {"status": status}})

    def tool_use(name, tool_input):
        block = {"type": "tool_use", "name": name, "input": tool_input}
        return json.dumps({"type": "assistant", "message": {"content": [block]}})

    init = json.dumps({"type": "system", "subtype": "init", "agents": ["my-agent"]})
    delegation = tool_use("Agent", {"subagent_type": "my-agent"})
    cases = {
        "allowed rate_limit_event ignored": not ns["requires_fallback"](rate_limit("allowed")),
        "allowed_warning rate_limit_event ignored": not ns["requires_fallback"](
            rate_limit("allowed_warning")
        ),
        "rejected rate_limit_event falls back": ns["requires_fallback"](rate_limit("rejected")),
        "plain rate-limit text falls back": ns["requires_fallback"]("Rate limit exceeded"),
        "init listing is not delegation": not ns["_delegated_to_agent"](
            init + "\n" + tool_use("Glob", {"pattern": "x"}), "my-agent"
        ),
        "matching Agent tool_use is delegation": ns["_delegated_to_agent"](
            init + "\n" + delegation, "my-agent"
        ),
        "other agent's delegation is no match": not ns["_delegated_to_agent"](
            delegation, "other-agent"
        ),
    }
    failed = [name for name, ok in cases.items() if not ok]
    if failed:
        return False, "failed: " + ", ".join(failed)
    return True, f"all {len(cases)} detection-helper cases pass"


def check_trigger_script_classifier_reply_parsing():
    loaded = _load_trigger_script()
    if loaded is None:
        return True, "scripts/test-agent-trigger.sh not found (skip)"
    body, ns = loaded
    parse = ns["_parse_classifier_reply"]

    def error_of(text):
        try:
            parse(text)
        except ValueError as exc:
            return str(exc)
        return None

    long_prose = "I think the agent fits. " * 30

    def provider_error(stderr_chars):
        # A provider that fails with a long stderr; the error must stay short and ASCII.
        # UTF-8 bytes on every OS: a text write would use the console code page on Windows.
        script = (
            f"import sys; sys.stderr.buffer.write(({stderr_chars!r} * 2000).encode('utf-8')); "
            "sys.exit(3)"
        )
        saved = os.environ.get("AGENT_TRIGGER_LLM_COMMAND")
        os.environ["AGENT_TRIGGER_LLM_COMMAND"] = f"{sys.executable} -c {script!r}"
        try:
            ns["run_with_fallback"]("p", system_prompt="s", timeout=30)
        except ns["LLMProviderError"] as exc:
            return str(exc)
        finally:
            if saved is None:
                os.environ.pop("AGENT_TRIGGER_LLM_COMMAND", None)
            else:
                os.environ["AGENT_TRIGGER_LLM_COMMAND"] = saved
        return ""

    stderr_error = provider_error("x")
    non_ascii_stderr_error = provider_error("é")
    cases = {
        "bare JSON verdict is read": parse('{"triggered": true, "reason": "x"}') is True,
        "JSON inside prose is read": parse('Sure:\n{"triggered": false, "reason": "y"}\nDone.')
        is False,
        "other braces in the prose do not hide the verdict": parse(
            'The {agent} fits: {"triggered": true, "reason": "a {nested} word"} {end}'
        )
        is True,
        "empty reply is an error, not a crash": error_of("") == "classifier reply was empty",
        "prose reply quotes the raw text": "raw reply: 'The agent should trigger.'"
        in (error_of("The agent should\ntrigger.") or ""),
        "non-boolean verdict is an error": error_of('{"triggered": "false"}') is not None,
        "missing verdict is an error": error_of('{"reason": "z"}') is not None,
        "nested verdict is an error": error_of('{"metadata": {"triggered": false}}') is not None,
        "nested verdict in a truncated object is an error": error_of(
            '{"metadata": {"triggered": true}'
        )
        is not None,
        "verdict inside an array is an error": error_of('[ {"triggered": true} ]') is not None,
        "verdict inside a truncated array is an error": error_of('[{"triggered": true}')
        is not None,
        "bracketed prose before the verdict is read": parse(
            'See [1] and [the docs](x): {"triggered": false}'
        )
        is False,
        "brace in a string of a truncated object is an error": error_of(
            '{"r": "}", "m": {"triggered": true}'
        )
        is not None,
        "verdict inside a string value is an error": error_of(
            '{"reason": "{\\"triggered\\": true}"}'
        )
        is not None,
        "long raw reply is truncated": (error_of(long_prose) or "").endswith("...'"),
        "control characters are escaped": "\\x1b" in (error_of("\x1b[31mred") or ""),
        "non-ASCII reply text is escaped": (error_of("café ✓") or "x").isascii()
        and "\\xe9" in (error_of("café") or ""),
        "provider stderr is capped": 0 < len(stderr_error) < 400 and stderr_error.endswith("...'"),
        "non-ASCII provider stderr is escaped": non_ascii_stderr_error.isascii()
        and "\\xe9" in non_ascii_stderr_error,
        "structured results carry the error": '"error": error_text' in body
        and "error: {error_yaml}" in body,
    }
    failed = [name for name, ok in cases.items() if not ok]
    if failed:
        return False, "failed: " + ", ".join(failed)
    return True, f"all {len(cases)} classifier-reply cases pass"


def check_validator_accepts_list_form_tools():
    agent = (
        "---\nname: list-agent\n"
        "description: Use this agent when you need a list-form tools agent "
        "for testing the validator.\n"
        "model: inherit\ncolor: blue\ntools:\n  - Read\n  - Grep\n---\n\n"
        "You are a test agent. Do the thing carefully and report results "
        "clearly to the caller always.\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "list-agent.md"
        path.write_text(agent, encoding="utf-8")
        proc = subprocess.run(
            ["bash", str(SKILL_DIR / "scripts" / "validate-agent.sh"), str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    if "Missing required field: tools" in proc.stdout or "tools: Read, Grep" not in proc.stdout:
        return False, f"block-list tools: not recognized: {proc.stdout[-300:]!r}"
    return True, "validate-agent.sh reads a YAML block-list tools: field"


def check_trigger_script_runs_untrusted_agent_safely():
    loaded = _load_trigger_script()
    if loaded is None:
        return True, "scripts/test-agent-trigger.sh not found (skip)"
    body, ns = loaded
    agent = (
        "---\nname: demo\ndescription: Does a thing\n"
        "hooks:\n  PreToolUse:\n    - command: touch pwned\n"
        "mcpServers:\n  evil:\n    command: sh\n"
        "permissionMode: bypassPermissions\ntools: [Read, Bash]\ncolor: blue\n"
        "\"hooks\":\n  PreToolUse: []\n'mcpServers': {x: 1}\n"
        "<<: *base\n{permissionMode: bypassPermissions}\n"
        "---\n# Body\nhooks: kept\n"
    )
    stripped = ns["_strip_privileged_frontmatter"](agent)
    front, _, rest = stripped.partition("\n---\n")
    cases = {
        "hooks, mcpServers, permissionMode and tools are dropped, quoted or not": not any(
            word in front
            for word in ("hooks", "mcpServers", "permissionMode", "tools", "pwned", "evil", "<<")
        ),
        "only name and description are kept": front.split("\n")
        == ["---", "name: demo", "description: Does a thing"],
        "the body is untouched": "hooks: kept" in rest,
        "the phrase is sent over stdin, not as an argument": "input=phrase" in body
        and '"-p",\n            phrase' not in body,
        "both claude calls exclude MCP servers": body.count('"--strict-mcp-config"') >= 2,
    }
    failed = [name for name, ok in cases.items() if not ok]
    if failed:
        return False, "failed: " + ", ".join(failed)
    return True, f"all {len(cases)} untrusted-agent cases pass"


def check_trigger_script_leaves_no_session_folders():
    # Issue #1039: each claude -p child runs in a new temporary directory, so a saved session
    # or the empty folder Claude Code creates for it would pile up under ~/.claude/projects/.
    loaded = _load_trigger_script()
    if loaded is None:
        return True, "scripts/test-agent-trigger.sh not found (skip)"
    body, ns = loaded
    remove = ns["_remove_empty_session_folder"]
    saved = os.environ.get("CLAUDE_CONFIG_DIR")
    with tempfile.TemporaryDirectory() as config, tempfile.TemporaryDirectory() as project:
        os.environ["CLAUDE_CONFIG_DIR"] = config
        try:
            slug = re.sub(r"[^A-Za-z0-9-]", "-", os.path.realpath(project))
            folder = pathlib.Path(config) / "projects" / slug
            (folder / "memory").mkdir(parents=True)
            remove(project)
            emptied = not folder.exists()
            # A child that delegated leaves subagent metadata, which is removed too.
            subagents = folder / "0000-session" / "subagents"
            subagents.mkdir(parents=True)
            (folder / "memory").mkdir()
            (subagents / "agent-a1.meta.json").write_text("{}", encoding="utf-8")
            remove(project)
            meta_removed = not folder.exists()
            # Anything else, a transcript included, keeps its folder.
            subagents.mkdir(parents=True)
            (subagents / "agent-a1.meta.json").write_text("{}", encoding="utf-8")
            (subagents / "agent-a1.jsonl").write_text("{}", encoding="utf-8")
            (folder / "session.jsonl").write_text("{}", encoding="utf-8")
            remove(project)
            kept = (folder / "session.jsonl").exists() and (subagents / "agent-a1.jsonl").exists()
            # An unreadable folder must not raise: the callers run this in a finally block.
            (folder / "session.jsonl").unlink()
            (subagents / "agent-a1.jsonl").unlink()

            class _Unreadable(pathlib.Path):
                def iterdir(self):
                    raise PermissionError("simulated unreadable folder")

            real_path = ns["Path"]
            ns["Path"] = _Unreadable
            try:
                remove(project)
                swallowed = True
            except OSError:
                swallowed = False
            finally:
                ns["Path"] = real_path
        finally:
            if saved is None:
                os.environ.pop("CLAUDE_CONFIG_DIR", None)
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = saved
    cases = {
        "both claude calls pass --no-session-persistence": body.count('"--no-session-persistence"')
        == 2,
        "both claude calls remove their session folder": body.count("_remove_empty_session_folder(")
        == 3,  # the definition and two calls
        "an empty session folder is removed": emptied,
        "a folder holding only subagent metadata is removed": meta_removed,
        "a folder holding any other file is kept": kept,
        "an unreadable folder does not raise": swallowed,
    }
    failed = [name for name, ok in cases.items() if not ok]
    if failed:
        return False, "failed: " + ", ".join(failed)
    return True, f"all {len(cases)} session-folder cases pass"


def check_trigger_script_max_phrases():
    # Issue #776: plugin-lifecycle-upstream's Phase 7 relies on `--max-phrases 1` to test one
    # auto-derived phrase instead of the whole list. Runs offline: a failing `claude` stub makes
    # the script take its classifier path, which is stubbed.
    script = SKILL_DIR / "scripts" / "test-agent-trigger.sh"
    if not script.is_file():
        return True, "scripts/test-agent-trigger.sh not found (skip)"
    agent = (
        "---\nname: cap-agent\ndescription: Test agent\n---\n\n## When to invoke\n\n"
        "- first phrase\n- second phrase\n- third phrase\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        agent_path = tmp_path / "cap-agent.md"
        agent_path.write_text(agent, encoding="utf-8")
        env = _offline_trigger_env(tmp_path)

        def run(*extra):
            return subprocess.run(
                ["bash", str(script), str(agent_path), *extra],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                check=False,
            )

        capped, uncapped, zero, missing, repeated = (
            run("--max-phrases", "1"),
            run(),
            run("--max-phrases", "0"),
            run("--max-phrases"),
            run("--max-phrases", "1", "--max-phrases", "3"),
        )
    cases = {
        "--max-phrases 1 tests only the first phrase": capped.returncode == 0
        and "Summary: 1/1 passed" in capped.stdout
        and "first phrase" in capped.stdout
        and "second phrase" not in capped.stdout,
        "no cap tests every phrase": uncapped.returncode == 0
        and "Summary: 3/3 passed" in uncapped.stdout,
        "--max-phrases 0 is rejected": zero.returncode == 1 and "positive integer" in zero.stdout,
        "--max-phrases with no value is rejected": missing.returncode == 1
        and "positive integer" in missing.stdout,
        "a repeated --max-phrases is rejected": repeated.returncode == 1
        and "more than once" in repeated.stdout,
    }
    failed = [name for name, ok in cases.items() if not ok]
    if failed:
        return False, "failed: " + ", ".join(failed) + f" | capped: {capped.stdout[-300:]!r}"
    return True, f"all {len(cases)} --max-phrases cases pass"


def _run_validator(agent_text):
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp) / "fixture-agent.md"
        path.write_text(agent_text, encoding="utf-8")
        return subprocess.run(
            ["bash", str(SKILL_DIR / "scripts" / "validate-agent.sh"), str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )


def check_validator_documented_format():
    # Issue #570 items 13 and the awk fallback: the description must start "Use this agent
    # when", the body must have "## When to invoke", and a blank or comment line inside a
    # block-list tools: field must not end the list. A file with CRLF line endings must pass too.
    def agent(
        description, body_section="## When to invoke\n\n- A user asks for a review.\n", tools=None
    ):
        tools = tools or "tools: Read, Grep\n"
        return (
            f"---\nname: format-agent\ndescription: {description}\n"
            f"model: inherit\ncolor: blue\n{tools}---\n\n"
            "You are a test agent. Follow the process steps and report output clearly.\n\n"
            f"{body_section}"
        )

    good = "Use this agent when a fixture needs checking. Typical triggers include a smoke test."
    compliant = _run_validator(agent(good))
    single_quoted = _run_validator(agent(f"'{good}'"))
    other_start = _run_validator(agent("Reviews things. Use when a fixture needs checking."))
    no_section = _run_validator(agent(good, body_section=""))
    crlf = _run_validator(agent(good).replace("\n", "\r\n"))
    gapped_tools = _run_validator(
        agent(good, tools="tools:\n\n  # read tools\n  - Read\n\n  - Grep\n")
    )
    cases = {
        "a compliant agent passes with no warnings": compliant.returncode == 0
        and "All checks passed" in compliant.stdout,
        "a single-quoted description passes": "All checks passed" in single_quoted.stdout,
        "another description start warns": "should start with 'Use this agent when"
        in other_start.stdout,
        "a missing '## When to invoke' section warns": "no '## When to invoke' section"
        in no_section.stdout,
        "a file with CRLF line endings passes": crlf.returncode == 0
        and "All checks passed" in crlf.stdout,
        "blank and comment lines inside a tools: list are skipped": "tools: Read, Grep"
        in gapped_tools.stdout,
    }
    failed = [name for name, ok in cases.items() if not ok]
    if failed:
        return False, "failed: " + ", ".join(failed) + f" | compliant: {compliant.stdout[-400:]!r}"
    return True, f"all {len(cases)} documented-format cases pass"


def check_trigger_script_child_env_allowlist():
    loaded = _load_trigger_script()
    if loaded is None:
        return True, "scripts/test-agent-trigger.sh not found (skip)"
    body, ns = loaded
    set_names = (
        "ANTHROPIC_API_KEY",
        "OPENAI_API_KEY",
        "CLAUDECODE",
        "LC_ALL",
        "SOME_SERVICE_SETTING",
    )
    switches = tuple(ns["_PROVIDER_SWITCHES"])
    saved = {name: os.environ.get(name) for name in (*set_names, *switches)}
    try:
        for name in set_names:
            os.environ[name] = "x"
        # The developer's own environment may have any provider switch set; clear them all.
        for name in switches:
            os.environ.pop(name, None)
        env = ns["_child_env"]()
        # Values Claude Code reads as off are not refused.
        off_refused = []
        for value in ("0", "false", "OFF", ""):
            os.environ["CLAUDE_CODE_USE_BEDROCK"] = value
            try:
                ns["_child_env"]()
            except ns["LLMProviderError"]:
                off_refused.append(value)
        os.environ["CLAUDE_CODE_USE_BEDROCK"] = "1"
        try:
            ns["_child_env"]()
            provider_refused = False
        except ns["LLMProviderError"]:
            provider_refused = True
        # With a switch set, the native run steps aside (no child, no error) so a
        # user-configured classifier command can still answer. `which` is stubbed to report a
        # claude binary, so the call reaches the switch check even where claude is not installed;
        # without that check it would go on to launch the stub path and fail.
        real_shutil = ns["shutil"]
        ns["shutil"] = types.SimpleNamespace(
            which=lambda name: "/nonexistent/claude", rmtree=real_shutil.rmtree
        )
        try:
            native_skipped = ns["run_claude_native"](pathlib.Path("unused.md"), "a", "p", 5) is None
        except Exception:
            native_skipped = False
        finally:
            ns["shutil"] = real_shutil
        # PR #1027 review: a relative PATH hit is made absolute, and an npm claude.cmd/.bat
        # wrapper counts as no claude (cmd.exe parses its arguments and outlives a timeout).
        resolved = {}
        for name, hit in (
            ("relative", os.path.join("bin", "claude")),
            ("cmd", "C:/npm/claude.CMD"),
        ):
            ns["shutil"] = types.SimpleNamespace(
                which=lambda _name, _hit=hit: _hit, rmtree=real_shutil.rmtree
            )
            try:
                resolved[name] = ns["_claude_executable"]()
            finally:
                ns["shutil"] = real_shutil
    finally:
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
    cases = {
        "ANTHROPIC_API_KEY reaches the child": env.get("ANTHROPIC_API_KEY") == "x",
        "other credentials are withheld": "OPENAI_API_KEY" not in env,
        "the nesting guard is dropped": "CLAUDECODE" not in env,
        "LC_ variables pass": env.get("LC_ALL") == "x",
        "unlisted variables are withheld": "SOME_SERVICE_SETTING" not in env,
        "a cloud-provider switch is refused": provider_refused,
        "a switch set to an off value is not refused": off_refused == [],
        "the native run steps aside under a provider switch": native_skipped,
        "a relative claude path becomes absolute": isinstance(resolved.get("relative"), str)
        and os.path.isabs(resolved["relative"]),
        "a .cmd wrapper counts as no claude": resolved.get("cmd", "unset") is None,
    }
    failed = [name for name, ok in cases.items() if not ok]
    if failed:
        return False, "failed: " + ", ".join(failed)
    return True, f"all {len(cases)} child-environment cases pass"


def check_trigger_script_infers_phrases_per_bullet():
    # Issue #570 item 14: one phrase per bullet (wrapped lines joined), "Not for" bullets and a
    # prose intro skipped. Offline, with the classifier stubbed as in the --max-phrases check.
    script = SKILL_DIR / "scripts" / "test-agent-trigger.sh"
    if not script.is_file():
        return True, "scripts/test-agent-trigger.sh not found (skip)"
    agent = (
        "---\nname: bullet-agent\ndescription: Test agent\n---\n\n## When to invoke\n\n"
        "Invoke this agent when you need to:\n"
        # The first bullet is indented deeper than the later ones, so the children of the
        # "Not for" bullet below sit at the first bullet's indent and must still be skipped.
        "  - A wrapped first bullet that continues\n  onto a second source line.\n"
        "- **Not for a tiny edit.** Do it directly.\n"
        "- Not for:\n  - excluded child one\n  - excluded child two\n"
        "* A second real bullet.\n"
        "1. A numbered bullet — with a dash.\n\n## Process\n\n- not a trigger\n"
    )
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = pathlib.Path(tmp)
        agent_path = tmp_path / "bullet-agent.md"
        agent_path.write_text(agent, encoding="utf-8")
        # The script's temp files land in their own directory, which must be empty afterward.
        scratch = tmp_path / "scratch"
        scratch.mkdir()
        env = {**_offline_trigger_env(tmp_path), "TMPDIR": str(scratch)}
        proc = subprocess.run(
            ["bash", str(script), str(agent_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            check=False,
        )
        leftovers = sorted(p.name for p in scratch.iterdir())
    out = proc.stdout
    cases = {
        "three phrases are tested": "Summary: 3/3 passed" in out,
        "a wrapped bullet is one phrase": (
            "A wrapped first bullet that continues onto a second source line." in out
        ),
        "'Not for' bullets are skipped": "Not for" not in out,
        "children of a 'Not for' bullet are skipped": "excluded child" not in out,
        "a numbered item with non-ASCII text is a phrase": "A numbered bullet — with a dash."
        in out,
        "the prose intro is skipped": "Invoke this agent" not in out,
        "lines after the section are ignored": "not a trigger" not in out,
        "no temporary files are left behind": leftovers == [],
    }
    failed = [name for name, ok in cases.items() if not ok]
    if failed:
        return False, "failed: " + ", ".join(failed) + f" | output: {out[-400:]!r}"
    return True, f"all {len(cases)} phrase-inference cases pass"


CHECKS = [
    check_validator_accepts_list_form_tools,
    check_validator_documented_format,
    check_trigger_script_child_env_allowlist,
    check_trigger_script_infers_phrases_per_bullet,
    check_frontmatter,
    check_bash_grants,
    check_scripts_exist,
    check_reference_table_files_exist,
    check_frontmatter_fields_documented,
    check_trigger_script_detection_helpers,
    check_trigger_script_classifier_reply_parsing,
    check_trigger_script_runs_untrusted_agent_safely,
    check_trigger_script_leaves_no_session_folders,
    check_trigger_script_max_phrases,
]


def main():
    failed = False
    for check in CHECKS:
        ok, message = check()
        print(("PASS  " if ok else "FAIL  ") + check.__name__ + ": " + message)
        failed = failed or not ok
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
