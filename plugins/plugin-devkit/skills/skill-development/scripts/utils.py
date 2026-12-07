"""Shared utilities for skill-development scripts."""

import os
import re
import shutil
import tempfile
from pathlib import Path

# Variables a nested `claude -p` needs to start and authenticate. Everything else in the
# caller's environment (cloud keys, tokens for other services) is withheld, because the
# child reads the skill under test and that text is untrusted.
_CHILD_ENV_NAMES = frozenset(
    {
        "PATH",
        "HOME",
        "USER",
        "LOGNAME",
        "SHELL",
        "LANG",
        "TERM",
        "TMPDIR",
        "TEMP",
        "TMP",
        "SYSTEMROOT",
        "SYSTEMDRIVE",
        "WINDIR",
        "USERNAME",
        "USERPROFILE",
        "HOMEDRIVE",
        "HOMEPATH",
        "APPDATA",
        "LOCALAPPDATA",
        "PROGRAMFILES",
        "PROGRAMDATA",
        "COMSPEC",
        "PATHEXT",
        # Windows: where Claude Code finds Git Bash when it is not in a default location
        "CLAUDE_CODE_GIT_BASH_PATH",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "NO_PROXY",
        "http_proxy",
        "https_proxy",
        "no_proxy",
        "SSL_CERT_FILE",
        "SSL_CERT_DIR",
        "NODE_EXTRA_CA_CERTS",
        # Claude Code authentication, per [the authentication docs](https://code.claude.com/docs/en/authentication)
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_CUSTOM_HEADERS",
        "ANTHROPIC_PROFILE",
        "CLAUDE_CODE_OAUTH_TOKEN",
        # Endpoint
        "ANTHROPIC_BASE_URL",
        # Config directory, which holds the login, and model selection
        "CLAUDE_CONFIG_DIR",
        "ANTHROPIC_MODEL",
        "ANTHROPIC_DEFAULT_MODEL",
        "ANTHROPIC_DEFAULT_FABLE_MODEL",
        "ANTHROPIC_DEFAULT_HAIKU_MODEL",
        "ANTHROPIC_DEFAULT_OPUS_MODEL",
        "ANTHROPIC_DEFAULT_SONNET_MODEL",
    }
)
_CHILD_ENV_PREFIXES = ("LC_", "XDG_")
# Cloud-provider modes authenticate through provider credentials the allowlist withholds,
# so child_env() refuses them instead of starting a child that cannot authenticate.
_PROVIDER_SWITCHES = (
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_FOUNDRY",
    "CLAUDE_CODE_USE_VERTEX",
)
# Claude Code documents these as off values for on/off variables (any casing) and treats an
# empty value as unset for provider selection.
_SWITCH_OFF_VALUES = frozenset({"", "0", "false", "no", "off"})


def child_env() -> dict[str, str]:
    """Return a minimal environment for a nested `claude -p`.

    Drops CLAUDECODE (the nesting guard, safe to bypass for a programmatic child) and any
    variable outside the allowlist above. A setup that authenticates through other
    variables (for example workload identity federation) must add them here deliberately;
    a cloud-provider mode is refused below whatever the allowlist holds.

    Raises RuntimeError when a cloud-provider switch is on, since its credentials are not
    forwarded.
    """
    active = [
        name
        for name in _PROVIDER_SWITCHES
        if os.environ.get(name, "").lower() not in _SWITCH_OFF_VALUES
    ]
    if active:
        raise RuntimeError(
            f"{', '.join(active)} is on, but the nested claude -p does not receive "
            "cloud-provider credentials. Unset it to use Anthropic authentication."
        )
    return {
        k: v
        for k, v in os.environ.items()
        if k != "CLAUDECODE" and (k in _CHILD_ENV_NAMES or k.startswith(_CHILD_ENV_PREFIXES))
    }


def claude_executable() -> str:
    """Return the absolute path of the `claude` program, or the bare name when none is found.

    Absolute, because the child runs in a temporary directory and a relative PATH entry
    would resolve against it. A `.cmd`/`.bat` wrapper (an npm install on Windows) is refused:
    Windows runs it through cmd.exe, which parses the arguments as shell text and outlives a
    timeout kill, leaving the CLI running. Raises RuntimeError naming the wrapper.
    """
    found = shutil.which("claude")
    if found is None:
        return "claude"
    if Path(found).suffix.lower() in (".cmd", ".bat"):
        raise RuntimeError(
            f"claude resolves to the wrapper {found}; it is not supported, because Windows runs "
            "it through cmd.exe. Install the native claude.exe and put it first on PATH."
        )
    return os.path.abspath(found)


_PROJECT_MARKERS = (".git", ".claude", "CLAUDE.md")


def check_temp_root() -> None:
    """Refuse a temporary directory that sits inside a project.

    The nested `claude -p` runs in a fresh temporary directory so the caller's project
    hooks, settings, skills and CLAUDE.md stay out of it. A TMPDIR pointing into a
    project would bring them back, so any ancestor holding a project marker other than
    the home directory (whose ~/.claude is user-level and loads anyway) is refused.

    Raises RuntimeError naming the directory that holds the marker.
    """
    temp_root = Path(tempfile.gettempdir()).resolve()
    home = Path.home().resolve()
    for directory in (temp_root, *temp_root.parents):
        if directory == home:
            continue
        for marker in _PROJECT_MARKERS:
            if (directory / marker).exists():
                raise RuntimeError(
                    f"the temporary directory {temp_root} is inside {directory}, which holds "
                    f"{marker}; set TMPDIR to a directory outside any project."
                )


def remove_empty_session_folder(project_dir: str) -> None:
    """Remove the empty folder Claude Code leaves for a child's temporary directory.

    Even with --no-session-persistence, claude -p creates <config dir>/projects/<slug>/
    with an empty memory/ inside, one per working directory. The slug (every character
    other than a letter, digit or '-' replaced by '-') is observed, not documented, so this
    is best effort: it only calls rmdir, which removes nothing that holds a file, and a
    name that does not match is left alone. Call it after the child has exited.
    agent-development's test-agent-trigger.sh holds an adapted copy; keep the slug rule in
    step with it.
    """
    config_dir = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    for path in {project_dir, os.path.realpath(project_dir)}:
        folder = config_dir / "projects" / re.sub(r"[^A-Za-z0-9-]", "-", path)
        for directory in (folder / "memory", folder):
            try:
                directory.rmdir()
            except OSError:
                pass  # absent, not empty, or not ours to remove


def parse_skill_md(skill_path: Path) -> tuple[str, str, str]:
    """Parse a SKILL.md file, returning (name, description, full_content)."""
    content = (skill_path / "SKILL.md").read_text(encoding="utf-8")
    lines = content.split("\n")

    if lines[0].strip() != "---":
        raise ValueError("SKILL.md missing frontmatter (no opening ---)")

    end_idx = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end_idx = i
            break

    if end_idx is None:
        raise ValueError("SKILL.md missing frontmatter (no closing ---)")

    name = ""
    description = ""
    frontmatter_lines = lines[1:end_idx]
    i = 0
    while i < len(frontmatter_lines):
        line = frontmatter_lines[i]
        if line.startswith("name:"):
            name = line[len("name:") :].strip().strip('"').strip("'")
        elif line.startswith("description:"):
            value = line[len("description:") :].strip()
            # Handle YAML multiline indicators (>, |, >-, |-)
            if value in (">", "|", ">-", "|-"):
                continuation_lines: list[str] = []
                i += 1
                while i < len(frontmatter_lines) and (
                    frontmatter_lines[i].startswith("  ") or frontmatter_lines[i].startswith("\t")
                ):
                    continuation_lines.append(frontmatter_lines[i].strip())
                    i += 1
                description = " ".join(continuation_lines)
                continue
            else:
                description = value.strip('"').strip("'")
        i += 1

    return name, description, content
