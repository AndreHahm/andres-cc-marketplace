"""A plugin command may say it cannot be invoked via `Skill()` only when its frontmatter sets
`disable-model-invocation: true`, the flag that removes it from the model's skill list (issue
#570, item 12). Without the flag, a command is a slash-command entry like a skill and `Skill()`
loads its body: seen live for `git-status` on 2026-10-14 and `agy-status` on 2026-12-05.

One direction only: a flagged command without the note is not a failure."""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
# Tolerates a note wrapped across blockquote lines ("cannot be\n> invoked via Skill()").
_NOTE = re.compile(r"cannot[\s>]+be[\s>]+invoked[\s>]+via[\s>]+`?Skill\(\)`?")
_FLAG = re.compile(r"^disable-model-invocation:\s*true\s*$", re.MULTILINE)


def _frontmatter(text: str) -> str:
    if not text.startswith("---\n"):
        return ""
    end = text.find("\n---", 4)
    return text[4:end] if end != -1 else ""


def _commands() -> list[Path]:
    return sorted(REPO_ROOT.glob("plugins/*/commands/*.md"))


def test_note_only_on_commands_that_disable_model_invocation() -> None:
    unbacked = []
    for path in _commands():
        text = path.read_text(encoding="utf-8")
        if _NOTE.search(text) and not _FLAG.search(_frontmatter(text)):
            unbacked.append(path.relative_to(REPO_ROOT).as_posix())
    assert not unbacked, f"note claims a block the frontmatter does not set: {unbacked}"


def test_scan_finds_the_flagged_commands_that_carry_the_note() -> None:
    noted = {
        path.relative_to(REPO_ROOT).as_posix()
        for path in _commands()
        if _NOTE.search(path.read_text(encoding="utf-8"))
    }
    assert "plugins/codex-kit/commands/cdx-setup.md" in noted
    assert "plugins/antigravity-kit/commands/agy-migrate.md" in noted


def test_note_pattern_matches_a_wrapped_note() -> None:
    assert _NOTE.search("This command cannot be\n> invoked via Skill() — it must be triggered")
    assert not _NOTE.search("This command can be invoked via `Skill()`.")
