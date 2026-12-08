"""PreToolUse guard for promptlibrary-kit (PUR-4).

Denies a Write, Edit, MultiEdit or NotebookEdit whose target is inside the catalog or the approvals
folder, and a Bash or PowerShell command that names one of them and looks like a write, unless the
command is a single call of this plugin's own validator. Started by plib-guard-catalog.sh only
after its text pre-check matched; the wrapper passes the session's working folder as argv[1],
because it runs this script from the hook's own folder.

A guardrail, not a security boundary: shell text is judged by patterns (owner decision 2026-12-07,
"write-shaped only"), so a write built from variables or another tool slips through. Any error exits
non-zero, which the hook's "onFailure": "continue" registration turns into a warning that lets the
call through (owner decision 2026-12-07); the README states this.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
VALIDATOR = SCRIPTS / "plib_catalog_validate.py"

CHECK_FAILED = 3  # the wrapper stops its interpreter cascade on this exit code

# Loaded by file path: the validator is a sibling folder's script, not an installed module. A
# failure to load it exits CHECK_FAILED when run as the hook, since another interpreter would fail
# the same way.
try:
    _SPEC = importlib.util.spec_from_file_location("plib_catalog_validate", VALIDATOR)
    if _SPEC is None or _SPEC.loader is None:
        raise ImportError(f"cannot load {VALIDATOR}")
    v = importlib.util.module_from_spec(_SPEC)
    sys.modules["plib_catalog_validate"] = v
    _SPEC.loader.exec_module(v)
except Exception as exc:
    if __name__ != "__main__":
        raise
    sys.stderr.write(f"promptlibrary-kit guard hook failed: {type(exc).__name__}: {exc}\n")
    sys.exit(CHECK_FAILED)

FILE_TOOLS = {
    "Write": "file_path",
    "Edit": "file_path",
    "MultiEdit": "file_path",
    "NotebookEdit": "notebook_path",
}
SHELL_TOOLS = {"Bash", "PowerShell"}
# The one form the skills use (their allowed-tools); anything else, such as `uv run --with <pkg>`,
# could load other code before the validator.
VALIDATOR_PREFIX = [
    "uv",
    "run",
    "--isolated",
    "--no-project",
    "--no-config",
    "--python-preference",
    "only-managed",
    "python",
    "-I",
]
# How the skills may write the validator's path before the shell expands it: the plugin root
# variable, or this repository's .claude/ mirror (resolve-plugin-root-to-claude-mirror.md).
_VALIDATOR_VARIABLES = (
    "${CLAUDE_PLUGIN_ROOT}/scripts/plib_catalog_validate.py",
    "$CLAUDE_PLUGIN_ROOT/scripts/plib_catalog_validate.py",
    "$PWD/.claude/scripts/plib_catalog_validate.py",
)
# What lets bash or PowerShell run more than the one validator call, outside quotes: separators,
# redirection, substitution, variables, PowerShell's ( ) { } @ and arrays. Inside single quotes
# both shells read text literally; inside double quotes both expand `$` and backticks.
_META_OUTSIDE = frozenset(";&|<>`\n\r$(){}@,")
_META_IN_DOUBLE = frozenset("$`\n\r")
# PowerShell also reads typographic quotes as quotes, where this scan would not.
_SMART_QUOTES = frozenset("\u2018\u2019\u201a\u201b\u201c\u201d\u201e\u201f")

# Commands and PowerShell cmdlets that can change a file, matched as whole words in the
# lowercased command after the protected paths are cut out of it (so a prompt named `install`
# is not a command). Interpreters, shells and downloaders are here because they can write
# anything.
_WRITE_WORDS = """
    rm rmdir del erase rd mv move cp copy ren rename touch tee truncate dd ln install chmod chown
    patch rsync tar unzip shred xargs sed awk gawk ed vi vim nano yq perl ruby php python python3
    py node deno uv bash sh zsh cmd pwsh powershell curl wget robocopy xcopy set-content
    add-content out-file new-item remove-item move-item copy-item rename-item clear-content
    tee-object set-item export-csv export-clixml sc ac ni ri mi cpi rni clc
""".split()
# .NET file methods, called as [IO.File]::Name( or $obj.Name(, with or without an Async suffix.
_WRITE_METHODS = """
    writealltext writealllines writeallbytes appendalltext appendalllines appendtext create
    createtext delete replace move copy moveto copyto encrypt decrypt setattributes
""".split()
_GIT_WRITE = """
    checkout restore reset rm mv clean stash apply am pull merge rebase cherry-pick revert switch
    worktree update-index read-tree
""".split()
_WRITE_RE = re.compile(r"(?<![\w-])(?:" + "|".join(map(re.escape, _WRITE_WORDS)) + r")(?![\w-])")
_METHOD_RE = re.compile(r"(?:::|\.)\s*(?:" + "|".join(_WRITE_METHODS) + r")(?:async)?\s*\(")
# Anywhere in the same git command, so options with arguments (`git -C . checkout`) are covered.
_GIT_RE = re.compile(
    r"(?<![\w-])git(?:\.exe)?\s[^;&|\n]*?(?<![\w-])(?:" + "|".join(_GIT_WRITE) + r")(?![\w-])"
)
_FIND_RE = re.compile(r"(?<![\w-])find\b.*\s-(?:delete|exec|execdir|ok|fprint\w*)\b")
# Redirections that cannot write a file: fd duplication and the null device.
# `nul` and `$null` are null devices only for PowerShell: bash writes a file named `nul`, and its
# `$null` is an ordinary variable that may hold a path.
# The device name must end the word: `> nul.yaml` or `> nul+a.md` is a file.
# So must the descriptor: bash reads `>&1/../a.md` as a write to the file `1/../a.md`.
# A quote or backtick joins the word (`>&1"/a.md"`, `> $null'a.md'`), so it does not end it.
_DEVICE_END = r"(?=$|[\s;|&()<>])"
_BASH_HARMLESS = r"\d?>&\d+" + _DEVICE_END + r"|&?>{1,2}\s*/dev/null" + _DEVICE_END
_HARMLESS_REDIRECT = {
    "Bash": re.compile(_BASH_HARMLESS),
    "PowerShell": re.compile(_BASH_HARMLESS + r"|(?:&|\d)?>{1,2}\s*(?:\$null|nul)" + _DEVICE_END),
}


def _norm_text(text: str) -> str:
    """Slashes forward, lowercase, `//` and `/./` collapsed, a trailing slash dropped."""
    text = text.replace("\\", "/").lower()
    text = re.sub(r"/{2,}", "/", text)
    while "/./" in text:
        text = text.replace("/./", "/")
    text = text[2:] if text.startswith("./") else text
    return text[:-1] if len(text) > 1 and text.endswith("/") else text


def _same_or_inside(child: Path, parent: Path) -> bool:
    if v.contained(child, parent):
        return True
    fold = v._case_insensitive(parent)
    return v._norm(child, fold) == v._norm(parent, fold)


def protected_places(cwd: Path) -> tuple[list[tuple[str, Path]], Path | None]:
    """The catalog root (when one resolves) and the approvals folder, plus the project root."""
    places = []
    project_root = None
    try:
        info = v.resolve_root(None, cwd)
        project_root = Path(info["project_root"])
        places.append(("catalog", Path(info["catalog_root"])))
    except v.CatalogError:
        pass  # no usable catalog root: nothing to protect there
    places.append(("approvals file", v.approvals_dir()))
    return places, project_root


def _drive_forms(text: str) -> set[str]:
    """`c:/x` also as Git Bash's `/c/x` and WSL's `/mnt/c/x`."""
    match = re.match(r"^([a-z]):/(.*)$", text)
    if not match:
        return {text}
    drive, rest = match.groups()
    return {text, f"/{drive}/{rest}", f"/mnt/{drive}/{rest}"}


def _path_forms(name: str, place: Path, cwd: Path, project_root: Path | None) -> list[str]:
    """Text forms of a place that a command may contain."""
    forms: set[str] = set()
    for absolute in (str(place), os.path.realpath(str(place))):
        forms |= _drive_forms(_norm_text(absolute))
    for base in (cwd, project_root):
        if base is None:
            continue
        try:
            forms.add(_norm_text(os.path.relpath(str(place), str(base))))
        except ValueError:  # another drive
            pass
    forms.add("catalog.yaml" if name == "catalog" else "promptlibrary-kit/approvals")
    # A form made only of `..` parts would match unrelated commands; a cwd inside the place is
    # handled by _shell_check instead.
    return [f for f in forms if f and set(f.split("/")) - {".", ".."}]


def _expand_validator_variables(command: str, cwd: Path) -> str:
    # Forward slashes: an expanded value is never read for escapes, unlike a typed backslash.
    values = {
        "${CLAUDE_PLUGIN_ROOT}": HERE.parent.as_posix(),
        "$CLAUDE_PLUGIN_ROOT": HERE.parent.as_posix(),
        "$PWD": cwd.as_posix(),
    }
    for written in _VALIDATOR_VARIABLES:
        variable = written.split("/", 1)[0]
        command = command.replace(written, values[variable] + written[len(variable) :])
    return command


def split_plain_words(command: str, tool: str) -> list[str] | None:
    """The words of a command that holds no shell code, else None. Backslashes stay literal, as
    PowerShell reads them; bash reads an unquoted one, or one before `"` or `\\` inside double
    quotes, as an escape, so those are refused rather than guessed."""
    if any(ch in _SMART_QUOTES for ch in command):
        return None
    words: list[str] = []
    word: list[str] = []
    quote = None
    has_word = False
    for i, ch in enumerate(command):
        if quote == "'":
            if ch == "'":
                quote = None
            else:
                word.append(ch)
        elif quote == '"':
            if ch == '"':
                quote = None
            elif ch in _META_IN_DOUBLE or (ch == "\\" and command[i + 1 : i + 2] in ('"', "\\")):
                return None
            else:
                word.append(ch)
        elif ch in ("'", '"'):
            quote, has_word = ch, True
        elif ch in " \t":
            if has_word:
                words.append("".join(word))
                word, has_word = [], False
        elif ch in _META_OUTSIDE or (ch == "\\" and tool == "Bash"):
            return None
        else:
            word.append(ch)
            has_word = True
    if quote is not None:
        return None
    if has_word:
        words.append("".join(word))
    return words


def is_own_validator_call(command: str, cwd: Path, tool: str = "Bash") -> bool:
    """True for a single, plain call of this plugin's own validator in the skills' form."""
    argv = split_plain_words(_expand_validator_variables(command, cwd), tool)
    n = len(VALIDATOR_PREFIX)
    if argv is None or len(argv) <= n + 1 or argv[:n] != VALIDATOR_PREFIX:
        return False
    target = Path(argv[n])
    fold = v._case_insensitive(SCRIPTS)
    return target.is_absolute() and v._norm(target, fold) == v._norm(VALIDATOR, fold)


def write_shaped(text: str, tool: str = "Bash") -> bool:
    """`text` is already normalized, with the protected paths cut out."""
    if ">" in _HARMLESS_REDIRECT[tool].sub(" ", text):
        return True
    return any(pattern.search(text) for pattern in (_WRITE_RE, _METHOD_RE, _GIT_RE, _FIND_RE))


def _shell_check(tool: str, command: str, cwd: Path) -> str | None:
    if is_own_validator_call(command, cwd, tool):
        return None
    text = _norm_text(command)
    places, project_root = protected_places(cwd)
    named = []
    for name, place in places:
        if _same_or_inside(cwd, place):  # any relative path may point into it
            named.append(name)
            continue
        forms = _path_forms(name, place, cwd, project_root)
        if any(form in text for form in forms):
            named.append(name)
            for form in sorted(forms, key=len, reverse=True):
                # Cut the path and the rest of its word, so names inside it are not commands;
                # the cut stops at quotes and shell punctuation such as `).Delete(`.
                # Only where a path can start, so a short form cannot cut a word such as `chmod`.
                cut = r"(?<![\w-])" + re.escape(form) + r"[^\s\"'()\[\]{};,|&<>`]*"
                text = re.sub(cut, " ", text)
    if named and write_shaped(text, tool):
        return f"a {tool} command that may change the promptlibrary-kit {' and '.join(named)}"
    return None


_POSIX_DRIVE = re.compile(r"^[/\\](?:mnt[/\\])?([A-Za-z])(?:[/\\](.*))?$", re.DOTALL)


# A local device prefix (`\\?\`, `\\.\`, `\??\`, any slash mix) in front of a drive letter.
_LOCAL_DEVICE = re.compile(r"^(?:[\\/]{2}[?.]|[\\/]\?\?)[\\/](?=[A-Za-z]:(?:[\\/]|$))")


def file_targets(raw: str, cwd: Path, windows: bool = os.name == "nt") -> list[Path]:
    """Where a file tool's path may point. On Windows `/c/x` (Git Bash) and `/mnt/c/x` (WSL) are
    also read as `c:/x`, next to the literal reading, since either may be meant; elsewhere such a
    path is an ordinary absolute path."""
    targets = [Path(raw) if os.path.isabs(raw) else cwd / raw]
    match = _POSIX_DRIVE.match(raw) if windows else None
    if match:
        drive, rest = match.groups()
        targets.append(Path(f"{drive}:/{rest or ''}"))
    return targets


def check(event: dict, cwd: Path) -> str | None:
    """The reason to deny, or None to allow."""
    tool = event.get("tool_name")
    tool_input = event.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    if tool in FILE_TOOLS:
        raw = tool_input.get(FILE_TOOLS[tool])
        if not isinstance(raw, str) or not raw:
            return None
        raw = _LOCAL_DEVICE.sub("", raw, count=1)  # `\\?\C:\x` is the local `C:\x`
        places = protected_places(cwd)[0]
        if v._is_unc(raw):
            # Resolving a network path can contact its host, so it is judged by its text only:
            # denied when it holds a protected place's last two folders, such as `\\localhost\c$\
            # ...\.claude\prompts\x` (owner decision 2026-12-08, security review M1).
            text = _norm_text(raw) + "/"
            for name, place in places:
                tail = "/".join(_norm_text(str(place)).split("/")[-2:])
                if f"/{tail}/" in text:
                    return f"{tool} on a file in the promptlibrary-kit {name}"
            return None
        targets = file_targets(raw, cwd)
        for name, place in places:
            if any(_same_or_inside(target, place) for target in targets):
                return f"{tool} on a file in the promptlibrary-kit {name}"
        return None
    if tool in SHELL_TOOLS:
        command = tool_input.get("command")
        if not isinstance(command, str) or not command.strip():
            return None
        return _shell_check(tool, command, cwd)
    return None


def session_cwd(event: dict, argv: list[str]) -> Path:
    """The event's cwd, else the folder the wrapper was started in, else this process's."""
    for candidate in (event.get("cwd"), argv[1] if len(argv) > 1 else None):
        if isinstance(candidate, str) and candidate and os.path.isdir(candidate):
            return Path(candidate)
    return Path.cwd()


def main() -> int:
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if not isinstance(event, dict):
            raise ValueError("hook input is not a JSON object")
        reason = check(event, session_cwd(event, sys.argv))
    except Exception as exc:  # any failure: warn and let the call through (onFailure: continue)
        sys.stderr.write(f"promptlibrary-kit guard hook failed: {type(exc).__name__}: {exc}\n")
        return CHECK_FAILED
    if reason is None:
        return 0
    message = (
        f"promptlibrary-kit's guard hook blocked {reason}. Catalog prompts and remembered "
        "approvals change only through /prompt-library and /prompt-execution, which call the "
        "plugin's validator. To restore a hand-edited prompt from git, run the git command "
        "yourself in a terminal."
    )
    out = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": message,
        }
    }
    sys.stdout.write(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
