#!/usr/bin/env python3
"""Fixture tests for the PUR-4 guard hook (hooks/plib_guard_catalog.py and plib-guard-catalog.sh).
Run directly: python plib_test_guard_catalog.py

Each test builds a throwaway git repository and approvals folder under the system temp directory, so
nothing is written to the working tree. Standard library only.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess  # nosec B404 - test helper, fixed argument lists, no shell
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HOOKS = Path(__file__).resolve().parent.parent / "hooks"
_SPEC = importlib.util.spec_from_file_location(
    "plib_guard_catalog", HOOKS / "plib_guard_catalog.py"
)
assert _SPEC is not None and _SPEC.loader is not None  # nosec B101 - test module
G = importlib.util.module_from_spec(_SPEC)
sys.modules["plib_guard_catalog"] = G
_SPEC.loader.exec_module(G)

VALIDATOR = str(G.VALIDATOR)
UV_PREFIX = " ".join(G.VALIDATOR_PREFIX)  # the skills' form, as their allowed-tools grant it
UV_CALL = f'{UV_PREFIX} "{VALIDATOR}"'


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(self._tmp.name))
        self.proj = base / "proj"
        self.proj.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=self.proj, check=True)  # nosec B603 B607
        (self.proj / ".claude" / "prompts").mkdir(parents=True)
        self.config = base / "config"
        self.approvals = self.config / "promptlibrary-kit" / "approvals"
        self.approvals.mkdir(parents=True)
        env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.config)})
        env.start()
        self.addCleanup(env.stop)

    def tearDown(self):
        self._tmp.cleanup()

    def file(self, tool: str, path: str):
        key = G.FILE_TOOLS[tool]
        return G.check({"tool_name": tool, "tool_input": {key: path}}, self.proj)

    def shell(self, command: str, tool: str = "Bash"):
        return G.check({"tool_name": tool, "tool_input": {"command": command}}, self.proj)


class FileTools(Base):
    def test_write_into_catalog_is_denied(self):
        self.assertIsNotNone(self.file("Write", str(self.proj / ".claude/prompts/a.md")))

    def test_relative_edit_into_catalog_is_denied(self):
        self.assertIsNotNone(self.file("Edit", ".claude/prompts/catalog.yaml"))

    def test_notebook_edit_into_catalog_is_denied(self):
        self.assertIsNotNone(self.file("NotebookEdit", ".claude/prompts/x.ipynb"))

    def test_multi_edit_into_catalog_is_denied(self):
        self.assertIsNotNone(self.file("MultiEdit", ".claude/prompts/a.md"))
        self.assertIsNotNone(self.file("MultiEdit", str(self.approvals / "abc.json")))

    def test_hook_matcher_names_every_guarded_tool(self):
        hooks = json.loads((G.HERE / "hooks.json").read_text(encoding="utf-8"))
        matcher = hooks["hooks"]["PreToolUse"][0]["matcher"]
        for tool in [*G.FILE_TOOLS, *G.SHELL_TOOLS]:
            with self.subTest(tool=tool):
                self.assertRegex(tool, matcher)

    def test_hook_fails_open_through_the_supported_field(self):
        # Claude Code reads only onFailure; an unknown field such as onError is ignored.
        hooks = json.loads((G.HERE / "hooks.json").read_text(encoding="utf-8"))
        entry = hooks["hooks"]["PreToolUse"][0]["hooks"][0]
        self.assertEqual(entry.get("onFailure"), "continue")
        self.assertNotIn("onError", entry)

    def test_write_to_catalog_root_itself_is_denied(self):
        self.assertIsNotNone(self.file("Write", ".claude/prompts"))

    def test_write_into_approvals_is_denied(self):
        self.assertIn("approvals", self.file("Write", str(self.approvals / "abc.json")))

    def test_write_elsewhere_is_allowed(self):
        self.assertIsNone(self.file("Write", "README.md"))
        self.assertIsNone(self.file("Edit", ".claude/prompts-old/a.md"))

    def test_override_moves_the_protected_catalog(self):
        (self.proj / ".claude" / "promptlibrary-kit.local.json").write_text(
            '{"catalog_root": "docs/prompts"}', encoding="utf-8"
        )
        self.assertIsNotNone(self.file("Write", "docs/prompts/a.md"))
        self.assertIsNone(self.file("Write", ".claude/prompts/a.md"))

    @unittest.skipUnless(hasattr(os, "symlink"), "symlinks unavailable")
    def test_link_into_catalog_is_denied(self):
        link = self.proj / "shortcut"
        try:
            os.symlink(self.proj / ".claude" / "prompts", link, target_is_directory=True)
        except OSError:
            self.skipTest("cannot create a symlink here")
        self.assertIsNotNone(self.file("Write", "shortcut/a.md"))

    def test_drive_forms_are_read_as_drive_paths_only_on_windows(self):
        for raw in ("/c/Users/x/a.md", "/mnt/c/Users/x/a.md", "\\c\\Users\\x\\a.md"):
            with self.subTest(raw=raw):
                # str(), not as_posix(): a Linux Path keeps backslashes that Windows reads as `/`.
                targets = G.file_targets(raw, self.proj, True)
                on_windows = [str(p).replace("\\", "/").lower() for p in targets]
                self.assertIn("c:/users/x/a.md", on_windows)
                self.assertEqual(len(G.file_targets(raw, self.proj, False)), 1)
        self.assertEqual(len(G.file_targets("/opt/x/a.md", self.proj, True)), 1)
        self.assertEqual(len(G.file_targets("docs/a.md", self.proj, True)), 1)

    @unittest.skipUnless(os.name == "nt", "Git Bash and WSL path forms exist only on Windows")
    def test_git_bash_and_wsl_forms_into_catalog_are_denied(self):
        native = (self.proj / ".claude" / "prompts" / "a.md").as_posix()
        drive, rest = native[0].lower(), native[3:]
        for raw in (f"/{drive}/{rest}", f"/mnt/{drive}/{rest}"):
            with self.subTest(raw=raw):
                self.assertIsNotNone(self.file("Write", raw))

    def test_network_paths_are_judged_by_text_without_resolving(self):
        real = os.path.realpath

        def realpath(path, *args, **kwargs):
            if G.v._is_unc(os.fspath(path)):
                raise AssertionError(f"resolved a UNC path: {path}")
            return real(path, *args, **kwargs)

        with mock.patch.object(G.os.path, "realpath", side_effect=realpath):
            for raw in (r"\\host\share\x.md", "//host/share/docs/prompts/x.md"):
                with self.subTest(raw=raw):
                    self.assertIsNone(self.file("Write", raw))
            # A loopback or admin share can name a protected folder (security review M1).
            for raw in (
                r"\\localhost\c$\work\proj\.claude\prompts\a.md",
                r"\\?\UNC\127.0.0.1\c$\work\proj\.claude\prompts",
                "//host/c$/Users/x/.claude/promptlibrary-kit/approvals/abc.json",
            ):
                with self.subTest(raw=raw):
                    self.assertIsNotNone(self.file("Write", raw))

    @unittest.skipUnless(os.name == "nt", "device paths exist only on Windows")
    def test_local_device_paths_into_protected_places_are_denied(self):
        catalog = str(self.proj / ".claude" / "prompts" / "a.md")
        approval = str(self.approvals / "abc.json")
        for prefix in ("\\\\?\\", "\\\\.\\", "\\??\\", "//?/"):
            for target in (catalog, approval):
                with self.subTest(prefix=prefix, target=target):
                    self.assertIsNotNone(self.file("Write", prefix + target))
        self.assertIsNone(self.file("Write", "\\\\?\\" + str(self.proj / "README.md")))

    def test_other_tools_and_missing_paths_are_allowed(self):
        event = {"tool_name": "Read", "tool_input": {"file_path": ".claude/prompts/a.md"}}
        self.assertIsNone(G.check(event, self.proj))
        self.assertIsNone(G.check({"tool_name": "Write", "tool_input": {}}, self.proj))


class ShellCommands(Base):
    def test_writes_naming_the_catalog_are_denied(self):
        for command in (
            "rm .claude/prompts/a.md",
            "echo hi > .claude/prompts/catalog.yaml",
            "echo hi >> .claude/prompts/a.md",
            "sed -i s/a/b/ .claude/prompts/a.md",
            "cp /tmp/x .claude/prompts/a.md",
            "git restore .claude/prompts/a.md",
            "git -C . checkout -- .claude/prompts",
            "find .claude/prompts -name '*.md' -delete",
            "python -c \"open('.claude/prompts/a.md','w')\"",
            "cat catalog.yaml | tee catalog.yaml",
        ):
            with self.subTest(command=command):
                self.assertIsNotNone(self.shell(command))

    def test_powershell_writes_are_denied(self):
        for command in (
            r"Set-Content .claude\prompts\a.md 'x'",
            r"Remove-Item -Recurse .claude\prompts",
            r"[IO.File]::WriteAllText('.claude\prompts\a.md', 'x')",
            r"'x' | Out-File C:\proj\.claude\prompts\a.md",
        ):
            with self.subTest(command=command):
                self.assertIsNotNone(self.shell(command, tool="PowerShell"))

    def test_absolute_catalog_path_is_recognized(self):
        self.assertIsNotNone(self.shell(f'rm "{self.proj / ".claude" / "prompts" / "a.md"}"'))

    def test_approvals_writes_are_denied(self):
        self.assertIsNotNone(self.shell("rm ~/.claude/promptlibrary-kit/approvals/x.json"))
        self.assertIsNotNone(self.shell(f'echo {{}} > "{self.approvals / "x.json"}"'))

    def test_reads_are_allowed(self):
        for command in (
            "cat .claude/prompts/a.md",
            "ls .claude/prompts",
            "git diff -- .claude/prompts",
            "git log --oneline -- .claude/prompts",
            "grep -rn review .claude/prompts 2>&1",
            "ls .claude/prompts > /dev/null",
            "cat ~/.claude/promptlibrary-kit/approvals/x.json",
        ):
            with self.subTest(command=command):
                self.assertIsNone(self.shell(command))

    def test_writes_elsewhere_are_allowed(self):
        self.assertIsNone(self.shell("rm build/out.txt"))
        self.assertIsNone(self.shell("echo hi > notes.txt"))

    def test_own_validator_call_is_allowed(self):
        self.assertIsNone(self.shell(f"{UV_CALL} hash .claude/prompts/drafts/a.md"))
        self.assertIsNone(self.shell(f"{UV_CALL} activate review__x --expect-sha256 {'0' * 64}"))

    def test_validator_call_with_extra_shell_is_denied(self):
        self.assertIsNotNone(self.shell(f"{UV_CALL} validate; rm .claude/prompts/a.md"))
        self.assertIsNotNone(self.shell(f"{UV_CALL} validate && echo x > .claude/prompts/a.md"))

    def test_other_validator_forms_are_denied(self):
        fake = self.proj / "plib_catalog_validate.py"
        fake_call = f'{UV_PREFIX} "{fake}"'
        self.assertIsNotNone(self.shell(f"{fake_call} hash .claude/prompts/a.md"))
        with_pkg = UV_CALL.replace("uv run", "uv run --with evil")
        self.assertIsNotNone(self.shell(f"{with_pkg} hash .claude/prompts/a.md"))

    def test_empty_command_is_allowed(self):
        self.assertIsNone(self.shell("   "))

    def test_powershell_expressions_in_a_validator_call_are_denied(self):
        # PowerShell evaluates ( ), @( ) and { } arguments before it starts the command.
        for extra in (
            "(Set-Content .claude/prompts/catalog.yaml 'x')",
            "@(Remove-Item .claude/prompts/a.md)",
            "{Remove-Item .claude/prompts/a.md}",
        ):
            with self.subTest(extra=extra):
                self.assertIsNotNone(self.shell(f"{UV_CALL} validate {extra}", tool="PowerShell"))

    def test_validator_path_written_with_the_plugin_root_variable_is_allowed(self):
        call = UV_CALL.replace(
            str(G.VALIDATOR), "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py"
        )
        self.assertIsNone(self.shell(f"{call} hash .claude/prompts/drafts/a.md"))
        bare = call.replace("${CLAUDE_PLUGIN_ROOT}", "$CLAUDE_PLUGIN_ROOT")
        self.assertIsNone(self.shell(f"{bare} hash .claude/prompts/drafts/a.md"))

    def test_validator_path_written_with_pwd_counts_only_for_the_mirror(self):
        call = UV_CALL.replace(str(G.VALIDATOR), "$PWD/.claude/scripts/plib_catalog_validate.py")
        command = f"{call} hash .claude/prompts/drafts/a.md"
        self.assertIsNotNone(self.shell(command))  # this plugin's validator is not there
        mirror = self.proj / ".claude" / "scripts"
        mirror.mkdir()
        (mirror / "plib_catalog_validate.py").write_text("", encoding="utf-8")
        with (
            mock.patch.object(G, "SCRIPTS", mirror),
            mock.patch.object(G, "VALIDATOR", mirror / "plib_catalog_validate.py"),
        ):
            self.assertIsNone(self.shell(command))

    def test_other_variables_in_a_validator_call_are_denied(self):
        self.assertIsNotNone(self.shell(f"{UV_CALL} hash $HOME/../.claude/prompts/a.md"))

    def test_quoted_text_in_a_validator_call_is_allowed(self):
        target = ".claude/prompts/drafts/a.md"
        for tool in ("Bash", "PowerShell"):
            with self.subTest(tool=tool):
                command = f"{UV_CALL} hash {target} --note 'cost (usd), $5; #1 @x'"
                self.assertIsNone(self.shell(command, tool=tool))
                self.assertIsNone(self.shell(f'{UV_CALL} hash "{target}"', tool=tool))

    def test_shell_code_inside_quotes_of_a_validator_call_is_denied(self):
        for command in (
            f'{UV_CALL} hash .claude/prompts/a.md "$(rm .claude/prompts/a.md)"',
            f'{UV_CALL} hash .claude/prompts/a.md "`rm x`"',
            f'{UV_CALL} hash .claude/prompts/a.md "a\\" ; rm .claude/prompts/a.md ; \\""',
            f"{UV_CALL} hash .claude/prompts/a.md 'unterminated",
            # PowerShell pairs a straight quote with a typographic one.
            f"{UV_CALL} hash .claude/prompts/a.md 'x’ ; rm .claude/prompts/a.md ; 'y'",
        ):
            with self.subTest(command=command):
                self.assertIsNotNone(self.shell(command, tool="PowerShell"))
                self.assertIsNotNone(self.shell(command))

    def test_unquoted_backslash_validator_path_counts_only_for_powershell(self):
        # A fixed path without spaces, so a checkout path with one cannot split the word.
        scripts = Path("C:/plib/scripts") if os.name == "nt" else Path("/plib/scripts")
        for patch in (
            mock.patch.object(G, "SCRIPTS", scripts),
            mock.patch.object(G, "VALIDATOR", scripts / "plib_catalog_validate.py"),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        native = str(G.VALIDATOR).replace("/", "\\")
        command = f"{UV_PREFIX} {native} hash .claude/prompts/drafts/a.md"
        if os.name == "nt":  # elsewhere a backslash path is not an absolute path at all
            self.assertIsNone(self.shell(command, tool="PowerShell"))
        self.assertIsNotNone(self.shell(command))  # bash would read the backslashes as escapes

    def test_path_forms_from_a_subfolder_are_recognized(self):
        sub = self.proj / "plugins" / "x"
        sub.mkdir(parents=True)
        commands = ["rm ../../.claude/prompts/a.md", f'rm "{self.proj / ".claude/prompts/a.md"}"']
        absolute = str(self.proj / ".claude" / "prompts" / "a.md").replace("\\", "/")
        if absolute[1:3] == ":/":  # Windows: Git Bash's /c/... and WSL's /mnt/c/... forms
            drive, rest = absolute[0].lower(), absolute[3:]
            commands += [f"rm /{drive}/{rest}", f"rm /mnt/{drive}/{rest}"]
        for command in commands:
            with self.subTest(command=command):
                event = {"tool_name": "Bash", "tool_input": {"command": command}}
                self.assertIsNotNone(G.check(event, sub))

    def test_relative_name_from_the_catalogs_parent_is_recognized(self):
        event = {"tool_name": "Bash", "tool_input": {"command": "rm -r prompts"}}
        self.assertIsNotNone(G.check(event, self.proj / ".claude"))

    def test_dot_segments_are_collapsed(self):
        self.assertIsNotNone(self.shell("rm .claude/./prompts/a.md"))
        self.assertIsNotNone(self.shell("rm ./.claude/prompts//a.md"))

    def test_command_words_inside_a_protected_path_are_not_commands(self):
        for command in (
            "cat .claude/prompts/setup/install.md",
            "git log -- .claude/prompts/reset/x.md",
            "cat .claude/prompts/active/copy__files.md",
        ):
            with self.subTest(command=command):
                self.assertIsNone(self.shell(command))
        self.assertIsNotNone(self.shell("/usr/bin/rm .claude/prompts/a.md"))

    def test_more_write_tools_are_denied(self):
        for tool, command in (
            ("Bash", "curl -o .claude/prompts/a.md https://example.com/a"),
            ("Bash", "awk -i inplace '{print}' .claude/prompts/a.md"),
            ("PowerShell", r"robocopy C:\tmp .claude\prompts a.md"),
            ("PowerShell", r"[IO.File]::Delete('.claude\prompts\a.md')"),
            ("PowerShell", r"(Get-Item .claude\prompts\a.md).Delete()"),
            ("PowerShell", r"[IO.File]::WriteAllTextAsync('.claude\prompts\a.md', 'x')"),
            ("PowerShell", r"Get-Date | Export-Csv .claude\prompts\a.md"),
            ("Bash", "echo x >&1/../.claude/prompts/a.md"),
            ("Bash", "echo x > $null'.claude/prompts/a.md'"),
        ):
            with self.subTest(command=command):
                self.assertIsNotNone(self.shell(command, tool=tool))

    def test_cwd_inside_the_catalog_denies_writes_and_allows_reads(self):
        inside = self.proj / ".claude" / "prompts" / "drafts"
        inside.mkdir()
        for command, denied in (
            ("rm a.md", True),
            ("echo x > b.md", True),
            ("cat a.md", False),
            # A name that only starts like the null device is a file.
            ("echo x > nul.yaml", True),
            ("echo x >nul-a.md", True),
            ("echo x > /dev/null.md", True),
            ("echo x > nul+a.md", True),
            ("echo x >nul~", True),
            ("echo x 2>nul,x.yaml", True),
            ("echo x > $null+a.md", True),
            ("cat a.md > /dev/null", False),
            # bash writes a file named nul; only PowerShell has the device (below).
            ("cat a.md 2>nul", True),
            ("echo x > nul", True),
            ("cat a.md >/dev/null 2>&1", False),
            # A descriptor followed by more of the word is a file name, not a duplication.
            ("echo x >&1/../a.md", True),
            ("echo x >&1a.md", True),
            # A quote or backtick continues the word.
            ('echo x >&1"/../a.md"', True),
            ("echo x >&1'/../a.md'", True),
            ("echo x >&1`echo /../a.md`", True),
            ("echo x > $null'a.md'", True),
            ('echo x > nul"a.md"', True),
            ("cat a.md >&2", False),
            ("cat a.md 2>&1|head", False),
            ("cat a.md &>/dev/null; ls", False),
            # In bash `$null` is a variable that may hold a path (security review m1).
            ("cat a.md > $null", True),
        ):
            with self.subTest(command=command):
                event = {"tool_name": "Bash", "tool_input": {"command": command}}
                self.assertEqual(G.check(event, inside) is not None, denied)

    def test_nul_is_the_null_device_only_for_powershell(self):
        inside = self.proj / ".claude" / "prompts" / "drafts"
        inside.mkdir()
        for command in (
            "cat a.md 2>nul",
            "cat a.md > nul",
            "cat a.md >> nul",
            "cat a.md *>nul",
            "cat a.md > $null",
            "cat a.md 2>$null",
        ):
            with self.subTest(command=command):
                event = {"tool_name": "PowerShell", "tool_input": {"command": command}}
                self.assertIsNone(G.check(event, inside))
                event["tool_name"] = "Bash"
                self.assertIsNotNone(G.check(event, inside))

    def test_malformed_tool_input_is_allowed(self):
        self.assertIsNone(G.check({"tool_name": "Bash", "tool_input": ["rm"]}, self.proj))

    def test_session_cwd_prefers_the_event(self):
        other = self.proj / "sub"
        other.mkdir()
        self.assertEqual(G.session_cwd({"cwd": str(other)}, ["x", str(self.proj)]), other)
        self.assertEqual(G.session_cwd({}, ["x", str(other)]), other)
        self.assertEqual(G.session_cwd({"cwd": "no/such/dir"}, ["x"]), Path.cwd())


@unittest.skipUnless(shutil.which("bash"), "bash unavailable")
class Wrapper(Base):
    """The shell wrapper end to end: pre-check, interpreter cascade and JSON output."""

    def run_hook(self, event, script: Path = HOOKS / "plib-guard-catalog.sh", path=None, cwd=None):
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.config))
        env.pop("CLAUDE_PROJECT_DIR", None)
        if path is not None:
            env["PATH"] = path
        data = event.encode("utf-8") if isinstance(event, str) else json.dumps(event).encode()
        return subprocess.run(  # nosec B603
            [shutil.which("bash") or "bash", str(script)],
            input=data,
            capture_output=True,
            cwd=cwd or self.proj,
            env=env,
            timeout=120,
            check=False,
        )

    def assert_denied(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        decision = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")

    def fake_bin(self, scripts: dict[str, str]) -> str:
        """A PATH folder holding only `cat` (the wrapper reads its input with it) and `scripts`."""
        folder = self.proj.parent / "fakebin"
        folder.mkdir()
        cat = shutil.which("cat")
        if cat is None:
            self.skipTest("cat unavailable")
        scripts = {"cat": f'exec "{Path(cat).as_posix()}" "$@"', **scripts}
        for name, body in scripts.items():
            path = folder / name
            path.write_text("#!/bin/bash\n" + body + "\n", encoding="utf-8", newline="\n")
            path.chmod(0o755)
        return str(folder)

    def test_unrelated_call_skips_python(self):
        record = self.proj.parent / "started.txt"
        real = Path(sys.executable).as_posix()
        log = f'echo "$0" >> "{record.as_posix()}"; '
        path = self.fake_bin({"python3": log + f'exec "{real}" "$@"'})
        result = self.run_hook(
            {"tool_name": "Bash", "tool_input": {"command": "rm build/x"}}, path=path
        )
        self.assertEqual((result.returncode, result.stdout), (0, b""))
        self.assertFalse(record.exists(), "the pre-check started an interpreter")
        # Positive control: a protected request does start it.
        event = {"tool_name": "Bash", "tool_input": {"command": "rm .claude/prompts/a.md"}}
        self.assert_denied(self.run_hook(event, path=path))
        self.assertTrue(record.exists())

    def test_catalog_write_is_denied_as_json(self):
        event = {"tool_name": "Bash", "tool_input": {"command": "rm .claude/prompts/a.md"}}
        result = self.run_hook(event)
        self.assertEqual(result.returncode, 0, result.stderr)
        decision = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")

    def test_catalog_read_is_allowed(self):
        event = {"tool_name": "Bash", "tool_input": {"command": "cat .claude/prompts/a.md"}}
        result = self.run_hook(event)
        self.assertEqual((result.returncode, result.stdout), (0, b""), result.stderr)

    def test_local_override_always_runs_the_check(self):
        (self.proj / ".claude" / "promptlibrary-kit.local.json").write_text(
            '{"catalog_root": "docs/prompts"}', encoding="utf-8"
        )
        event = {"tool_name": "Write", "tool_input": {"file_path": "docs/prompts/a.md"}}
        self.assert_denied(self.run_hook(event))

    def test_cwd_inside_the_catalog_reaches_the_full_check(self):
        inside = self.proj / ".claude" / "prompts" / "drafts"
        inside.mkdir()
        event = {"tool_name": "Bash", "tool_input": {"command": "rm a.md"}}
        self.assert_denied(self.run_hook(event, cwd=inside))

    def test_cwd_inside_the_approvals_folder_reaches_the_full_check(self):
        event = {"tool_name": "Bash", "tool_input": {"command": "rm abc.json"}}
        self.assert_denied(self.run_hook(event, cwd=self.approvals))

    def test_upper_case_path_reaches_the_full_check(self):
        event = {"tool_name": "Bash", "tool_input": {"command": "rm .CLAUDE/PROMPTS/A.MD"}}
        self.assert_denied(self.run_hook(event))

    def test_wrapper_avoids_bash_4_case_expansions(self):
        # Stock macOS /bin/bash is 3.2, which rejects ${x,,} and ${x^^} (CodeRabbit, PR #1051).
        text = (HOOKS / "plib-guard-catalog.sh").read_text(encoding="utf-8")
        for expansion in (",,}", "^^}", ",}", "^}"):
            with self.subTest(expansion=expansion):
                self.assertFalse(expansion in text, expansion)

    def test_path_with_an_escaped_quote_reaches_the_full_check(self):
        target = 'x"/../.claude/prompts/a.md'  # a folder named x" in front of the catalog
        event = {"tool_name": "Write", "tool_input": {"file_path": target}}
        self.assert_denied(self.run_hook(event))

    def test_catalog_name_alone_reaches_the_full_check(self):
        event = {"tool_name": "Bash", "tool_input": {"command": "rm -r prompts"}}
        self.assert_denied(self.run_hook(event, cwd=self.proj / ".claude"))

    def test_native_absolute_path_is_denied(self):
        # On Windows json.dumps escapes the backslashes, the form Claude Code sends.
        target = str(self.proj / ".claude" / "prompts" / "a.md")
        self.assert_denied(
            self.run_hook({"tool_name": "Write", "tool_input": {"file_path": target}})
        )

    def test_write_content_is_not_scanned(self):
        event = {
            "tool_name": "Write",
            "tool_input": {"file_path": "notes.md", "content": 'rm "x" .claude/prompts ' * 5000},
        }
        result = self.run_hook(event)
        self.assertEqual((result.returncode, result.stdout), (0, b""), result.stderr)

    def test_malformed_input_warns_without_a_decision(self):
        result = self.run_hook(
            '{"tool_name": "Bash", "tool_input": {"command": "rm .claude/prompts/a"}'
        )
        self.assertEqual((result.returncode, result.stdout), (3, b""))
        self.assertIn(b"guard hook failed", result.stderr)

    def test_no_interpreter_warns(self):
        result = self.run_hook(
            {"tool_name": "Bash", "tool_input": {"command": "rm .claude/prompts/a.md"}},
            path=self.fake_bin({}),
        )
        self.assertEqual((result.returncode, result.stdout), (1, b""))
        self.assertIn(b"no working uv, python3 or python", result.stderr)

    def test_broken_uv_and_python3_fall_through_to_python(self):
        real = Path(sys.executable).as_posix()
        path = self.fake_bin(
            {
                "uv": 'if [ "$1" = --version ]; then echo uv 0; exit 0; fi; exit 2',
                "python3": "exit 9009",  # a Windows Store alias stub
                "python": f'exec "{real}" "$@"',
            }
        )
        event = {"tool_name": "Bash", "tool_input": {"command": "rm .claude/prompts/a.md"}}
        result = self.run_hook(event, path=path)
        self.assert_denied(result)
        self.assertIn(b"uv failed", result.stderr)

    def test_uv_tier_uses_only_a_managed_python_without_virtual_env(self):
        # A .venv or an inherited VIRTUAL_ENV must not pick the check's interpreter (uv 0.13.5).
        record = self.proj.parent / "uv-call.txt"
        real = Path(sys.executable).as_posix()
        path = self.fake_bin(
            {
                "uv": 'if [ "$1" = --version ]; then echo uv 0; exit 0; fi; '
                'printf "%s\\n" "VENV=${VIRTUAL_ENV-unset}" "UVPY=${UV_PYTHON-unset}" "$@" '
                f'> "{record.as_posix()}"; exit 2',
                "python3": f'exec "{real}" "$@"',
            }
        )
        event = {"tool_name": "Bash", "tool_input": {"command": "rm .claude/prompts/a.md"}}
        inherited = {"VIRTUAL_ENV": str(self.proj / ".venv"), "UV_PYTHON": "/usr/bin/python3"}
        with mock.patch.dict(os.environ, inherited):
            result = self.run_hook(event, path=path)
        self.assert_denied(result)
        args = record.read_text(encoding="utf-8").splitlines()
        self.assertEqual(args[:2], ["VENV=unset", "UVPY=unset"])
        self.assertIn("--no-python-downloads", args)
        self.assertEqual(args[args.index("--python-preference") + 1], "only-managed")

    def test_settings_catalog_root_is_read(self):
        plugin = self.proj.parent / "plugin"
        shutil.copytree(HOOKS, plugin / "hooks", ignore=shutil.ignore_patterns("__pycache__"))
        (plugin / "scripts").mkdir()
        for name in ("plib_catalog_validate.py", "plib-token-shapes.json"):
            shutil.copy2(HOOKS.parent / "scripts" / name, plugin / "scripts" / name)
        (plugin / "promptlibrary-kit.settings.json").write_text(
            '{"catalog_root": "docs/library/"}', encoding="utf-8"
        )
        event = {"tool_name": "Bash", "tool_input": {"command": "rm docs/library/a.md"}}
        self.assert_denied(self.run_hook(event, script=plugin / "hooks" / "plib-guard-catalog.sh"))


if __name__ == "__main__":
    unittest.main()
