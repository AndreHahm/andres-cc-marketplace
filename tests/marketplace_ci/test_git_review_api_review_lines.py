"""git-review-api.py's `confirm` and `add-waiver` subcommands (issue #987).

The agent, not a person, adds a review confirmation or waiver line, and only the exact line the
user approved. These tests pin that each subcommand sends nothing unless every line is in the form
CI reads, that `add-waiver` changes only the `## Accepted Review Findings` section, re-reads the
body before and after its write, and that the copied patterns match CI's own.
"""

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins/git-kit/scripts/git-review-api.py"
sys.path.insert(0, str(ROOT))
from scripts.marketplace_ci import review  # noqa: E402


def _load_module():
    spec = importlib.util.spec_from_file_location("git_review_api_lines", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


M = _load_module()
FP = "0123456789abcdef0123456789abcdef"
WAIVER = f"- security-reviewer plugins/x/a.py:12 @{FP} – accepted: test fixture only"
TRACKED = "- tracked #812: known flake"
CONFIRM = f"- confirmed security-reviewer plugins/x/a.py @{FP}"
CONFIRM_TRACKED = "- confirmed tracked #812 plugins/x/a.py"
COMMON = ["--owner", "AndreHahm", "--repo", "andres-cc-marketplace", "--pr", "579"]
TEMPLATE = (
    "## Summary\n\nText.\n\n## Accepted Review Findings\n\n"
    "<!-- One line per finding. -->\nNone\n\n## Open Items\n\n- one\n"
)


class SeqRun:
    """subprocess.run stand-in: answers the git-dir probe, then serves PR bodies in order."""

    def __init__(self, git_dir, bodies, state="open", write_rc=0, write_lands=True):
        self.git_dir = git_dir
        self.bodies = list(bodies)  # the body each successive read returns before a write
        self.state = state
        self.write_rc = write_rc
        self.write_lands = write_lands  # False: a read after the write still returns the old body
        self.written = None
        self.calls = []

    def __call__(self, argv, **kwargs):
        assert isinstance(argv, list) and not kwargs.get("shell") and kwargs.get("timeout", 0) > 0
        if argv[:2] == ["git", "rev-parse"]:
            return subprocess.CompletedProcess(argv, 0, stdout=f"{self.git_dir}\n", stderr="")
        self.calls.append((argv, kwargs.get("input")))
        if "PATCH" in argv:
            if self.write_lands and self.write_rc == 0:
                self.written = kwargs["input"].decode()
            return subprocess.CompletedProcess(argv, self.write_rc, stdout="", stderr="")
        if argv[:2] == ["gh", "api"]:
            if self.written is not None:
                body = self.written
            else:
                body = self.bodies.pop(0) if len(self.bodies) > 1 else self.bodies[0]
            pr = {"state": self.state, "body": body}
            return subprocess.CompletedProcess(argv, 0, stdout=json.dumps(pr), stderr="")
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")


@pytest.fixture
def env(tmp_path, monkeypatch):
    git_dir = tmp_path / "gitdir"
    git_dir.mkdir()
    root = tmp_path / "claude-root"
    scratch = root / "project" / "scratchpad"
    scratch.mkdir(parents=True)
    monkeypatch.setattr(M, "allowed_body_roots", lambda: [os.path.realpath(root)])
    return git_dir, scratch


def _marker(git_dir):
    (git_dir / "git-kit-marker.txt").write_text(f"gh-pr-review-wrapper {int(time.time())} x\n")


def _file(scratch, text):
    path = scratch / "lines.txt"
    path.write_text(text, encoding="utf-8", newline="")
    return str(path)


# --- the copied patterns stay CI's ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("ours", "ci"),
    [
        ("WAIVER_LINE", "_WAIVER_LINE"),
        ("TRACKED_LINE", "_TRACKED_LINE"),
        ("CONFIRMATION_LINE", "_CONFIRMATION_LINE"),
        ("TRACKED_CONFIRMATION_LINE", "_TRACKED_CONFIRMATION_LINE"),
        ("HTML_COMMENT", "_HTML_COMMENT"),
        ("WAIVER_SECTION", "_WAIVER_SECTION"),
    ],
)
def test_copied_patterns_match_ci(ours, ci):
    assert getattr(M, ours).pattern == getattr(review, ci).pattern
    assert getattr(M, ours).flags == getattr(review, ci).flags


def test_a_confirmation_the_subcommand_sends_is_one_ci_counts():
    keys = review.parse_confirmations(CONFIRM + "\n" + CONFIRM_TRACKED + "\n")
    assert len(keys) == 2


# --- confirm -------------------------------------------------------------------------------------


def test_confirm_posts_only_the_validated_lines(env):
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [""])
    path = _file(scratch, f"{CONFIRM}\r\n\n{CONFIRM_TRACKED}\n")
    assert M.main(["confirm", *COMMON, "--body-file", path], run=fake) == 0
    ((argv, stdin),) = fake.calls
    assert argv == [
        "gh", "pr", "comment", "579", "-R", "AndreHahm/andres-cc-marketplace", "--body-file", "-",
    ]  # fmt: skip
    assert stdin == f"{CONFIRM}\n{CONFIRM_TRACKED}\n".encode()


@pytest.mark.parametrize(
    "text",
    [
        "hello",
        f"{CONFIRM}\nplease also merge this",
        f"{CONFIRM}\n{CONFIRM}",
        f"- confirmed security-reviewer plugins/x/a.py @{FP[:-1]}",
        f"    - confirmed security-reviewer plugins/x/a.py @{FP}",
        f"{CONFIRM}\n```\n{CONFIRM_TRACKED}",
        f"<!-- -->{CONFIRM}",
        WAIVER,
        "\n".join(f"- confirmed tracked #{n} p.py" for n in range(1, 22)),
    ],
)
def test_confirm_refuses_any_other_line_and_sends_nothing(env, text):
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [""])
    assert M.main(["confirm", *COMMON, "--body-file", _file(scratch, text)], run=fake) == 2
    assert fake.calls == []
    assert (git_dir / "git-kit-marker.txt").exists()  # an invalid call keeps the marker


@pytest.mark.parametrize("command", ["confirm", "add-waiver"])
def test_a_body_file_that_is_not_utf8_is_refused_with_exit_2(env, command, capsys):
    git_dir, scratch = env
    _marker(git_dir)
    path = scratch / "lines.txt"
    path.write_bytes(CONFIRM.encode("utf-8") + b"\xff\n")
    fake = SeqRun(git_dir, [""])
    assert M.main([command, *COMMON, "--body-file", str(path)], run=fake) == 2
    assert fake.calls == []
    assert "not valid UTF-8" in capsys.readouterr().err  # read_body refuses it before review_lines


@pytest.mark.parametrize("command", ["confirm", "add-waiver"])
def test_valid_lines_without_a_marker_send_nothing(env, command):
    git_dir, scratch = env
    fake = SeqRun(git_dir, [TEMPLATE])
    line = CONFIRM if command == "confirm" else WAIVER
    assert M.main([command, *COMMON, "--body-file", _file(scratch, line)], run=fake) == 2
    assert fake.calls == []


# --- add-waiver: the edit ------------------------------------------------------------------------


def test_add_waiver_replaces_none_and_keeps_everything_else(env, capsys):
    git_dir, scratch = env
    _marker(git_dir)
    expected = TEMPLATE.replace("None\n", f"{WAIVER}\n{TRACKED}\n")
    fake = SeqRun(git_dir, [TEMPLATE])
    path = _file(scratch, f"{WAIVER}\n{TRACKED}\n")
    assert M.main(["add-waiver", *COMMON, "--body-file", path], run=fake) == 0
    reads = [a for a, _ in fake.calls if "PATCH" not in a]
    assert len(reads) == 3  # before, right before the write, after
    ((patch, sent),) = [(a, s) for a, s in fake.calls if "PATCH" in a]
    assert patch == [
        "gh", "api", "-X", "PATCH", "repos/AndreHahm/andres-cc-marketplace/pulls/579",
        "-F", "body=@-", "--silent",
    ]  # fmt: skip
    assert sent.decode() == expected
    assert review.read_waiver_section(sent.decode(), lambda n: True).waivers[0].kind == "accepted"
    assert "added: " + WAIVER in capsys.readouterr().out


def test_add_waiver_appends_after_existing_lines(env):
    git_dir, scratch = env
    _marker(git_dir)
    other = f"- codex plugins/y.py:3 @{FP} – refuted: wrong file"
    body = TEMPLATE.replace("None\n", other + "\n")
    expected = body.replace(other + "\n", f"{other}\n{WAIVER}\n")
    fake = SeqRun(git_dir, [body])
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake) == 0
    (sent,) = [s for a, s in fake.calls if "PATCH" in a]
    assert sent.decode() == expected


def test_add_waiver_adds_a_section_when_the_body_has_none(env):
    git_dir, scratch = env
    _marker(git_dir)
    body = "## Summary\n\nText.\n"
    expected = f"## Summary\n\nText.\n\n## Accepted Review Findings\n\n{WAIVER}\n"
    fake = SeqRun(git_dir, [body])
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake) == 0
    (sent,) = [s for a, s in fake.calls if "PATCH" in a]
    assert sent.decode() == expected


def test_add_waiver_with_every_line_present_sends_nothing(env, capsys):
    git_dir, scratch = env
    _marker(git_dir)
    body = TEMPLATE.replace("None\n", WAIVER + "\n")
    fake = SeqRun(git_dir, [body])
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake) == 0
    assert not [a for a, _ in fake.calls if "PATCH" in a]
    assert "nothing sent" in capsys.readouterr().out


def test_add_waiver_refuses_when_the_body_changed_before_the_write(env):
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [TEMPLATE, TEMPLATE + "\nedited\n"])
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake) == 1
    assert not [a for a, _ in fake.calls if "PATCH" in a]


def test_add_waiver_reports_a_body_that_did_not_land_as_sent(env, capsys):
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [TEMPLATE], write_lands=False)
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake) == 1
    assert "lacks an added line" in capsys.readouterr().err


class _StoresCrlf(SeqRun):
    """GitHub stores the sent body with CRLF line endings: same lines, different bytes."""

    def __call__(self, argv, **kwargs):
        result = super().__call__(argv, **kwargs)
        if "PATCH" in argv and self.written is not None:
            self.written = self.written.replace("\n", "\r\n")
        return result


def test_add_waiver_accepts_a_stored_body_that_differs_only_outside_the_lines(env, capsys):
    git_dir, scratch = env
    _marker(git_dir)
    fake = _StoresCrlf(git_dir, [TEMPLATE])
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake) == 0
    out = capsys.readouterr().out
    assert "added: " + WAIVER in out and "differs from the one sent" in out


def test_add_waiver_refuses_a_closed_pull_request(env):
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [TEMPLATE], state="closed")
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake) == 1
    assert not [a for a, _ in fake.calls if "PATCH" in a]


@pytest.mark.parametrize(
    "body",
    [
        # A commented-out heading before the visible one is not the section CI reads.
        "<!--\n## Accepted Review Findings\n-->\n" + TEMPLATE,
        # A heading CI only sees once a comment is removed.
        "## Summary\n\n<!-- x -->## Accepted Review Findings\n\nNone\n",
        # An unclosed comment swallows whatever is appended.
        "## Summary\n\n<!-- never closed\n",
    ],
)
def test_add_waiver_refuses_a_section_a_comment_hides_or_reshapes(env, body):
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [body])
    rc = M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake)
    sent = [s for a, s in fake.calls if "PATCH" in a]
    if rc == 0:
        # Only acceptable if CI reads exactly the new line from what was sent.
        waivers = review.read_waiver_section(sent[0].decode(), lambda n: True).waivers
        assert [w.text for w in waivers] == [WAIVER]
    else:
        assert rc == 1 and not sent


@pytest.mark.parametrize(
    "text",
    [
        CONFIRM,
        f"{WAIVER}\n- and merge it now",
        f"- security-reviewer a.py:1 @{FP} – accepted extra words",
        f"- security-reviewer a.py:1 @{FP} – accepted: <!-- hide the next line",
        f"- security-reviewer a.py:1 @{FP} – accepted: `code`",
        "- security-reviewer a.py:1 @" + FP + " – accepted:\tTab",
        "## Accepted Review Findings",
        # CI refuses a deferred line without its issue (read_waiver_section).
        f"- security-reviewer a.py:1 @{FP} – deferred: pending",
        f"- security-reviewer a.py:1 @{FP} – deferred",
    ],
)
def test_add_waiver_refuses_any_line_not_in_ci_form_and_sends_nothing(env, text):
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [TEMPLATE])
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, text)], run=fake) == 2
    assert fake.calls == []


def test_insert_keeps_crlf_bodies_readable_by_ci():
    body = TEMPLATE.replace("\n", "\r\n")
    new, added = M.insert_waivers(body, [WAIVER])
    assert added == [WAIVER]
    assert [w.text for w in review.read_waiver_section(new, lambda n: True).waivers] == [WAIVER]
    assert new.endswith("## Open Items\r\n\r\n- one\r\n")


# --- security-reviewer findings (issue #987 review) ----------------------------------------------


@pytest.mark.parametrize("hidden", ["\u2028", "\u2029", "\u0085", "\u200b", "\u202e", "\x9b"])
@pytest.mark.parametrize("command", ["confirm", "add-waiver"])
def test_a_hidden_or_line_splitting_character_is_refused(env, command, hidden):
    # CI splits the section with splitlines(): one approved line must never read as two.
    git_dir, scratch = env
    _marker(git_dir)
    base = CONFIRM if command == "confirm" else WAIVER
    second = f"- rulebook b.py:9 @{FP} – accepted"
    fake = SeqRun(git_dir, [TEMPLATE])
    text = base + hidden + second
    assert M.main([command, *COMMON, "--body-file", _file(scratch, text)], run=fake) == 2
    assert fake.calls == []


def test_a_confirmation_ci_would_stop_reading_at_is_refused(env):
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [""])
    line = f"- confirmed a-->b plugins/x/a.py @{FP}"
    assert M.main(["confirm", *COMMON, "--body-file", _file(scratch, line)], run=fake) == 2
    assert fake.calls == []


def test_section_lines_split_where_ci_splits():
    body = "## Accepted Review Findings\n\n" + WAIVER + "\u2028" + TRACKED + "\n"
    assert M.section_lines(body) == [WAIVER, TRACKED]


def test_add_waiver_refuses_a_pull_request_closed_before_the_write(env):
    git_dir, scratch = env
    _marker(git_dir)
    reads = []

    class ClosesLater(SeqRun):
        def __call__(self, argv, **kwargs):
            if argv[:2] == ["gh", "api"] and "PATCH" not in argv:
                reads.append(argv)
                self.state = "open" if len(reads) == 1 else "closed"
            return super().__call__(argv, **kwargs)

    fake = ClosesLater(git_dir, [TEMPLATE])
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake) == 1
    assert not [a for a, _ in fake.calls if "PATCH" in a]


@pytest.mark.parametrize(
    "reason",
    [
        "ping @someone",
        "see ![x](https://example.com/a.png)",
        "see [x](y)",
        "see https://example.com",
    ],
)
def test_add_waiver_refuses_a_mention_image_link_or_url(env, reason):
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [TEMPLATE])
    line = f"- security-reviewer plugins/x/a.py:12 @{FP} – accepted: {reason}"
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, line)], run=fake) == 2
    assert fake.calls == []


def test_the_fingerprint_token_itself_is_not_a_mention(env):
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [TEMPLATE])
    line = "- security-reviewer plugins/x/a.py:0 @- – accepted: no line"
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, line)], run=fake) == 0


# --- gh output is UTF-8, whatever the platform's locale codec (issue #1011) ----------------------


class _LocaleDecoded(SeqRun):
    """Hands back stdout the way subprocess.run decodes it, from the raw UTF-8 bytes gh writes.

    With `text=True` and no `encoding`, subprocess decodes with the locale codec, which is cp1252
    on a Windows machine like the one #1011 was found on; a byte that codec leaves undefined makes
    the reader thread fail and stdout come back None.
    """

    def __call__(self, argv, **kwargs):
        result = super().__call__(argv, **kwargs)
        if not isinstance(result.stdout, str) or not result.stdout:
            return result
        raw = result.stdout
        if argv[:2] == ["gh", "api"]:
            raw = json.dumps(json.loads(raw), ensure_ascii=False)  # gh does not escape non-ASCII
        try:
            result.stdout = raw.encode("utf-8").decode(kwargs.get("encoding") or "cp1252")
        except UnicodeDecodeError:
            result.stdout = None
        return result


def test_add_waiver_keeps_non_ascii_text_already_in_the_body(env):
    git_dir, scratch = env
    _marker(git_dir)
    other = f"- codex plugins/y.py:3 @{FP} – refuted: wrong file"
    body = TEMPLATE.replace("## Summary\n\nText.", "## Summary\n\nText — with dashes —.")
    body = body.replace("None\n", other + "\n")
    expected = body.replace(other + "\n", f"{other}\n{WAIVER}\n")
    fake = _LocaleDecoded(git_dir, [body])
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake) == 0
    (sent,) = [s for a, s in fake.calls if "PATCH" in a]
    assert sent.decode("utf-8") == expected
    assert len(review.read_waiver_section(sent.decode(), lambda n: True).waivers) == 2


def test_add_waiver_reads_a_body_the_locale_codec_cannot_decode(env, capsys):
    git_dir, scratch = env
    _marker(git_dir)
    body = TEMPLATE.replace("Text.", "Text with a ”quote”.")  # U+201D is E2 80 9D in UTF-8
    fake = _LocaleDecoded(git_dir, [body])
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=fake) == 0
    assert "added: " + WAIVER in capsys.readouterr().out


@pytest.mark.parametrize("argv", [["push-destinations"], ["add-waiver"]])
def test_every_text_mode_call_decodes_as_utf8(env, argv):
    git_dir, scratch = env
    _marker(git_dir)
    seen = []
    fake = SeqRun(git_dir, [TEMPLATE])

    def run(cmd, **kwargs):
        if kwargs.get("text"):
            seen.append((cmd[:2], kwargs.get("encoding")))
        return fake(cmd, **kwargs)

    if argv == ["add-waiver"]:
        argv = ["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)]
    M.main(argv, run=run)
    assert seen and all(encoding == "utf-8" for _, encoding in seen), seen


def test_add_waiver_reports_a_reason_the_console_codec_cannot_encode(env, monkeypatch):
    # A piped stdout on Windows is cp1252; printing the added line must not fail after the write.
    import io

    git_dir, scratch = env
    _marker(git_dir)
    line = f"- security-reviewer plugins/x/a.py:12 @{FP} – accepted: maps a → b"
    fake = SeqRun(git_dir, [TEMPLATE])
    out = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(out, encoding="cp1252"))
    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, line)], run=fake) == 0
    sys.stdout.flush()
    assert ("added: " + line) in out.getvalue().decode("utf-8")
    assert [a for a, _ in fake.calls if "PATCH" in a]


# --- issue #1011: gh's output is UTF-8 whatever the locale ----------------------------------------


def test_every_text_mode_call_decodes_utf8_not_the_locale_codec(env):
    # On Windows, text=True alone decodes with the locale codec (cp1252), so a body holding an en
    # dash crashed the re-read after a write that had landed, and add-waiver exited 1 (issue #1011).
    git_dir, scratch = env
    _marker(git_dir)
    fake = SeqRun(git_dir, [TEMPLATE])
    seen = []

    def run(argv, **kwargs):
        if kwargs.get("text"):
            seen.append(kwargs.get("encoding"))
        return fake(argv, **kwargs)

    assert M.main(["add-waiver", *COMMON, "--body-file", _file(scratch, WAIVER)], run=run) == 0
    assert len(seen) == 4  # the marker probe and the three body reads
    assert set(seen) == {"utf-8"}


def test_push_destinations_decodes_utf8():
    seen = []

    def run(argv, **kwargs):
        seen.append((kwargs.get("text"), kwargs.get("encoding")))
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    M.main(["push-destinations"], run=run)
    assert seen == [(True, "utf-8")]
