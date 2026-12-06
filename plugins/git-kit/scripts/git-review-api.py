#!/usr/bin/env python3
"""The only GitHub entry point for handling-review-findings (#580).

The skill used to hold broad `gh api graphql`, `gh api .../pulls/*/comments`, `gh pr comment`,
`gh issue create`, `gh api user` and `sed` grants, which also allow GraphQL mutations such as
`mergePullRequest`, arbitrary comment bodies and, via GNU sed's `e` command, arbitrary commands.
This script replaces them with fixed subcommands. Each runs exactly one `gh` (or `git`) call built
from a static argv (no shell), so no caller input can add an argument or swap the GraphQL document.
merge-pr's step 2 reads review threads through `threads` too, instead of a `gh api graphql` grant
(PR #909, security-review m4).

A body file is never handed to `gh` as a path: it must not be a symlink, must resolve to a regular
file you own below a `scratchpad` directory of <temp>/claude-<uid>, is opened without following a
final symlink, is size- and UTF-8-checked here, and its content is passed to `gh` on stdin. On
Windows (no uid, no O_NOFOLLOW) the root is <temp>/claude (no uid suffix), the file itself must not
be a symlink or junction and its resolved path must hold none below the root, and the owner check
is left to the per-user temp directory (a weaker residual).

The subcommands that write or use GraphQL can no longer be seen by git-guard-raw-pr-review.sh (this
script's own command text contains none of the words that guard matches), so they enforce the
marker handshake themselves: a fresh `gh-pr-review-wrapper` marker written by
`git-write-marker.sh` in the call right before, consumed here on first use. A separate guard type
is needed because that hook deletes every `gh-pr-review` marker on the next Bash call, before this
script could read it. Like the hook's own marker, this is a guardrail against forgetting the
handshake, not a security boundary: anything able to run the marker writer can satisfy it.

Subcommands:
  threads            reviewThreads query, one page (--owner --repo --pr [--cursor])   marker
  resolve            resolveReviewThread mutation (--thread-id)                        marker
  reply              reply to an inline comment (--owner --repo --pr --comment-id
                     --body-file)                                                      marker
  trigger-comment    top-level PR comment (--owner --repo --pr --body-file)            marker
  issue-create       file an issue (--owner --repo --title --body-file)                marker
  confirm            top-level PR comment of CI confirmation lines only (--owner
                     --repo --pr --body-file)                                          marker
  add-waiver         add waiver or tracked lines to the PR body's
                     `## Accepted Review Findings` section (--owner --repo --pr
                     --body-file)                                                      marker
  list-comments      all inline comments, paginated (--owner --repo --pr)              read-only
  whoami             login of the authenticated account                                read-only
  push-destinations  origin's push URLs as owner/repo, one per line                    read-only

`confirm` and `add-waiver` exist so the agent, not a person, adds a review confirmation or waiver
line, and only the exact line the user approved (issue #987). Their body file holds only those
lines: every line must be in the form CI reads (copied below from scripts/marketplace_ci/review.py),
or nothing is sent. `add-waiver` reads the live body, changes only that section (it drops a lone
`None` line there and appends the new lines), checks that CI would read exactly the old lines plus
the new ones, re-reads the body right before the write and stops if it changed, and re-reads it
after the write, failing unless that section holds every added line. GitHub has no conditional
body update, so an edit landing between that last read and the write is overwritten: a residual
this narrows but does not close. Neither subcommand can prove that a person approved the line; the
skill's AskUserQuestion step is that approval. A waiver's reason text is stored in the PR body as
written; beyond refusing an `@`, a link or a URL it is not screened, so redact a secret, token,
local path or personal information before approving it.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

GUARD = "gh-pr-review-wrapper"
MARKER_MAX_AGE = 60
MAX_BODY_BYTES = 262144
MAX_BODY_CHARS = 65536
MAX_TITLE_CHARS = 256
IS_WINDOWS = sys.platform == "win32"
PROBE_TIMEOUT = 30  # seconds, the marker's git rev-parse probe
CALL_TIMEOUT = 300  # seconds, the gh/git call itself (a paginated list can be slow)
UNSUPPORTED_URL = "unsupported-push-url"

OWNER_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*")
REPO_RE = re.compile(r"[A-Za-z0-9._-]+")
NUMBER_RE = re.compile(r"[1-9][0-9]{0,9}")
THREAD_RE = re.compile(r"PRRT_[A-Za-z0-9_-]+")
CURSOR_RE = re.compile(r"[A-Za-z0-9+/=_-]+")
STAMP_RE = re.compile(r"[0-9]{1,10}")
GITHUB_URL_PREFIX_RE = re.compile(
    r"^(?:https?://(?:[^@/]+@)?github\.com/|ssh://(?:[^@/]+@)?github\.com/|git@github\.com:)"
)

THREADS_QUERY = """
query($owner: String!, $name: String!, $number: Int!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 50, after: $cursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          isResolved
          path
          line
          comments(first: 1) {
            nodes { databaseId body author { login } }
          }
        }
      }
    }
  }
}
"""

# list-comments prints only what triage, dedup and the authorship check use, one JSON object per
# line: the full REST comment carries ~26 fields plus a 19-field user object (about 7x the bytes).
COMMENT_PROJECTION = (
    ".[] | {id, in_reply_to_id, user: .user.login, path, line, original_line, commit_id, "
    "created_at, html_url, body}"
)

RESOLVE_MUTATION = (
    "mutation($id: ID!) { resolveReviewThread(input: {threadId: $id}) "
    "{ thread { id isResolved } } }"
)

WRITE_COMMANDS = {
    "threads", "resolve", "reply", "trigger-comment", "issue-create", "confirm", "add-waiver",
}  # fmt: skip

# Copied from scripts/marketplace_ci/review.py (_WAIVER_LINE, _TRACKED_LINE, _CONFIRMATION_LINE,
# _TRACKED_CONFIRMATION_LINE, _HTML_COMMENT, _WAIVER_SECTION and _section_text's end rule);
# tests/marketplace_ci/test_git_review_api_script.py fails when they drift.
WAIVER_LINE = re.compile(
    r"^\s*[-*]\s+(?P<rule>\S(?:.*?\S)?)\s+(?P<path>\S+?):(?P<line>[0-9]{1,9})"
    r"(?:\s+@(?P<fp>[0-9a-f]{32}|-))?\s+[-–—]+\s+"
    r"(?P<kind>accepted|residual|deferred|refuted)(?![\w-])"
    r"(?:\s+#(?P<issue>[0-9]{1,9})(?![\w-]))?",
    re.IGNORECASE,
)
TRACKED_LINE = re.compile(
    r"^\s*[-*]\s+tracked\s+#(?P<issue>[0-9]{1,9})(?![\w-])\s*(?::.*)?$", re.IGNORECASE
)
CONFIRMATION_LINE = re.compile(
    r"^ {0,3}[-*]\s+confirmed\s+(?P<rule>\S(?:.*?\S)?)\s+(?P<path>\S+)\s+"
    r"@(?P<fp>[0-9a-f]{32}|-)\s*$",
    re.IGNORECASE,
)
TRACKED_CONFIRMATION_LINE = re.compile(
    r"^ {0,3}[-*]\s+confirmed\s+tracked\s+#(?P<issue>[1-9][0-9]{0,8})\s+(?P<path>\S+)\s*$",
    re.IGNORECASE,
)
HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
WAIVER_SECTION = re.compile(r"^##\s+Accepted Review Findings\s*$", re.IGNORECASE | re.MULTILINE)
SECTION_END = re.compile(r"^#{1,2}\s", re.MULTILINE)
MAX_REVIEW_LINES = 20
MAX_REVIEW_LINE_CHARS = 500
MAX_PR_BODY_CHARS = 65536  # GitHub's limit for a pull request body
CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


class BodyChanged(Exception):
    """The live pull request body changed, or a write did not land as sent."""


class UsageError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def _check(value: str, pattern: re.Pattern, what: str) -> str:
    if not pattern.fullmatch(value):
        raise UsageError(f"invalid {what}: {value!r}")
    return value


def _repo_slug(args) -> tuple[str, str]:
    owner = _check(args.owner, OWNER_RE, "--owner")
    repo = _check(args.repo, REPO_RE, "--repo")
    if repo in (".", ".."):
        raise UsageError(f"invalid --repo: {repo!r}")
    return owner, repo


def allowed_body_roots() -> list[str]:
    """Per-user roots a body file may live under (Claude Code's scratch).

    POSIX: <temp>/claude-<uid>. Windows: <temp>/claude, since the per-user temp directory is the
    boundary there and there is no uid; /tmp is not a root. The temp directory comes from
    tempfile.gettempdir() (TMPDIR, TEMP, TMP), so a caller that overrides those moves the root;
    with no owner check on Windows, that is a disclosed residual. On Windows the TEMP and TMP
    directories are roots too: gettempdir() reads TMPDIR first, but Claude Code's scratch tree
    follows TEMP/TMP, so a differing TMPDIR alone must not reject a valid scratchpad file.
    """
    if IS_WINDOWS:
        # The per-user temp directory is the Windows trust boundary (see the docstring: a caller
        # that overrides TMPDIR/TEMP/TMP moves the root, a disclosed residual). A body file must
        # still sit below <temp>/claude/.../scratchpad and pass the link and reparse checks.
        system_temp = tempfile.gettempdir()  # NOSONAR python:S5443 - accepted, see above
        temps = (system_temp, os.environ.get("TEMP"), os.environ.get("TMP"))
        roots = (os.path.join(os.path.realpath(temp), "claude") for temp in temps if temp)
        return list(dict.fromkeys(roots))
    if not hasattr(os, "getuid"):
        raise UsageError("--body-file needs a POSIX or Windows platform (owner checks)")
    temps = {os.path.realpath(tempfile.gettempdir()), os.path.realpath("/tmp")}
    return sorted(os.path.join(temp, f"claude-{os.getuid()}") for temp in temps)


def _drive_spelling(path: str) -> str:
    """Windows: drop an extended-length prefix before a drive letter, for comparison only.

    `realpath` keeps the prefix of a path that came in with it, which lifts MAX_PATH for the later
    open, so the path used for I/O stays as it is; only the strings compared for containment go
    through this. An extended UNC path has no drive letter and is left alone.
    """
    prefix = "\\\\?\\"
    if path.startswith(prefix) and path[len(prefix) + 1 : len(prefix) + 2] == ":":
        return path[len(prefix) :]
    return path


def _under(root: str, path: str) -> bool:
    """True when `path` is `root` or below it; a different drive or a UNC path is not below."""
    root, path = _drive_spelling(root), _drive_spelling(path)
    try:
        common = os.path.commonpath([root, path])
    except ValueError:  # Windows: different drives, or a UNC path mixed with a drive path
        return False
    return os.path.normcase(common) == os.path.normcase(root)


def _in_scratchpad(real: str, roots: list[str]) -> bool:
    """True when `real` sits under a root and below a directory named `scratchpad`."""
    for root in roots:
        if _under(root, real):
            relative = os.path.relpath(_drive_spelling(real), _drive_spelling(root))
            return "scratchpad" in relative.split(os.sep)[:-1]
    return False


def _is_reparse_point(info: os.stat_result) -> bool:
    """True for a Windows symlink, junction or other reparse point (from lstat/fstat attributes)."""
    return bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _reparse_point_below_root(real: str, roots: list[str]) -> bool:
    """True when `real` or a parent below its matching root is still a reparse point (Windows).

    `real` comes from realpath, which already follows a symlink or junction it can resolve, so
    this only fires for one realpath left in place (an unresolvable target, or another reparse
    tag). It also fails closed on an lstat error, or when the walk never meets the root.
    """
    for root in roots:
        if not _under(root, real):
            continue
        current = real
        root_key = os.path.normcase(_drive_spelling(root))
        while os.path.normcase(_drive_spelling(current)) != root_key:
            try:
                if _is_reparse_point(os.lstat(current)):
                    return True
            except OSError:
                return True
            parent = os.path.dirname(current)
            if parent == current:  # reached a filesystem root without meeting `root`: fail closed
                return True
            current = parent
        return False
    return False


def read_body(raw: str) -> bytes:
    """Return the body file's content, or raise UsageError.

    The path itself must not be a symlink. It is then resolved (so a symlinked parent directory
    cannot hide the real location), must sit below a `scratchpad` directory of the per-user
    scratch tree, and is opened with O_NOFOLLOW (POSIX) and checked with fstat on the opened
    descriptor (regular file, owned by the caller on POSIX, a single link so a hard link to a file
    elsewhere is refused). On Windows the given path's final component must not be a reparse point
    and none may remain in the resolved path below the root (a symlinked or junctioned parent is
    followed by the resolve, so it is accepted only while its target stays under a `scratchpad`
    directory of the root), and
    the owner check is replaced by the per-user temp directory. procfs-style files fail the
    location check. The opened descriptor must be the same file (device and inode, or the NTFS
    file index) that the checked path named just before the open; on Windows a missing file index
    (st_ino 0) is refused rather than skipped. Residuals: other sessions' files in the same
    scratch tree remain readable, and a concurrent process running as the same user could swap a
    parent directory between the resolve and the open (on Windows, which has no O_NOFOLLOW, also
    the final file, narrowed but not closed by the same-file comparison); such a process already
    holds the user's GitHub credentials, so that race is outside this check's threat model.
    """
    if os.path.islink(raw):
        raise UsageError(f"--body-file must not be a symlink: {raw!r}")
    if IS_WINDOWS:
        try:
            raw_is_reparse = _is_reparse_point(os.lstat(raw))
        except OSError:
            raw_is_reparse = False  # a missing file fails at the open below
        if raw_is_reparse:
            raise UsageError(f"--body-file must not be a symlink or junction: {raw!r}")
    real = os.path.realpath(raw)
    roots = allowed_body_roots()
    if not _in_scratchpad(real, roots):
        raise UsageError(
            f"--body-file must be in your scratchpad (<temp>/claude[-<uid>]/.../scratchpad): "
            f"{raw!r}"
        )
    if IS_WINDOWS and _reparse_point_below_root(real, roots):
        raise UsageError(
            f"--body-file's resolved path must not hold a symlink or junction: {raw!r}"
        )
    if not IS_WINDOWS and not hasattr(os, "O_NOFOLLOW"):
        raise UsageError("--body-file needs O_NOFOLLOW on this platform")
    # O_NOFOLLOW and O_NONBLOCK are POSIX-only; O_BINARY is Windows-only.
    flags = os.O_RDONLY
    for name in ("O_NOFOLLOW", "O_NONBLOCK", "O_BINARY"):
        flags |= getattr(os, name, 0)
    try:
        checked = os.lstat(real)
        fd = os.open(real, flags)
        try:
            info = os.fstat(fd)
        except OSError:
            os.close(fd)
            raise
    except OSError as exc:
        raise UsageError(f"cannot open --body-file {raw!r}: {exc.strerror}") from exc
    if IS_WINDOWS and not checked.st_ino:  # no file index: the same-file check cannot run
        os.close(fd)
        raise UsageError(f"--body-file's filesystem reports no file index: {raw!r}")
    if checked.st_ino and (checked.st_dev, checked.st_ino) != (info.st_dev, info.st_ino):
        os.close(fd)
        raise UsageError(f"--body-file changed between the check and the open: {raw!r}")
    owned = IS_WINDOWS or info.st_uid == os.getuid()  # Windows st_uid is always 0
    if not stat.S_ISREG(info.st_mode) or not owned or info.st_nlink != 1:
        os.close(fd)
        raise UsageError(f"--body-file is not a single-link regular file owned by you: {raw!r}")
    with os.fdopen(fd, "rb") as handle:
        data = handle.read(MAX_BODY_BYTES + 1)
    if len(data) > MAX_BODY_BYTES:
        raise UsageError(f"--body-file is larger than {MAX_BODY_BYTES} bytes")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise UsageError("--body-file is not valid UTF-8") from exc
    if not text.strip():
        raise UsageError("--body-file is empty")
    if len(text) > MAX_BODY_CHARS:
        raise UsageError(f"--body-file is longer than {MAX_BODY_CHARS} characters")
    return data


def _title(raw: str) -> str:
    if (
        not raw.strip()
        or len(raw) > MAX_TITLE_CHARS
        or any(ord(c) < 32 or ord(c) == 127 for c in raw)
    ):
        raise UsageError("invalid --title: must be 1-256 characters with no control characters")
    return raw


def _is_waiver_line(line: str) -> bool:
    """A waiver line CI reads in full: the form, then nothing or a `: <reason>`. A `deferred`
    line must name its issue: CI's read_waiver_section refuses one without it."""
    m = WAIVER_LINE.match(line)
    if m is None or (m["kind"].lower() == "deferred" and not m["issue"]):
        return False
    return line[m.end() :] == "" or line[m.end() :].startswith(":")


def review_lines(data: bytes, allowed) -> list[str]:
    """The body file's lines when every one is a line `allowed` accepts, else UsageError.

    Line ends are LF or CRLF; blank lines are dropped. At most MAX_REVIEW_LINES lines of at most
    MAX_REVIEW_LINE_CHARS characters, no control, format or line-separator character
    (`_hidden_char`, so CI cannot split one approved line into two), and no `<`, `` ` ``, `~` or
    `-->`, so a line can never open or close an HTML comment, a tag or a fence that hides or
    reshapes others.
    """
    lines = [line.rstrip("\r") for line in data.decode("utf-8").split("\n")]
    lines = [line for line in lines if line.strip()]
    if not lines or len(lines) > MAX_REVIEW_LINES:
        raise UsageError(f"--body-file must hold 1-{MAX_REVIEW_LINES} lines")
    for line in lines:
        if (
            len(line) > MAX_REVIEW_LINE_CHARS
            or CONTROL_CHARS.search(line)
            or _hidden_char(line)
            or any(c in line for c in "<`~")
            or "-->" in line
            or _notifies_or_links(line)
            or not allowed(line)
        ):
            raise UsageError(f"--body-file line is not in the required form: {line[:120]!r}")
    if len(set(lines)) != len(lines):
        raise UsageError("--body-file repeats a line")
    return lines


def _hidden_char(line: str) -> bool:
    """A character that splits a line where CI's `splitlines()` does (U+2028, U+2029, NEL and the
    other C0/C1 controls, a tab included) or that renders invisibly or reorders text (format
    characters such as U+200B or U+202E): categories Cc, Cf, Zl and Zp."""
    return any(unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") for c in line)


FINGERPRINT_TOKEN = re.compile(r"\s@(?:[0-9a-fA-F]{32}|-)(?=\s|$)")


def _notifies_or_links(line: str) -> bool:
    """Whether the line, once its own `@<fingerprint>` token is set aside, holds an `@` (a mention
    notifies someone), an image or link (`![`, `](`) or a URL (`://`), which GitHub renders or
    fetches when the line is posted."""
    rest = FINGERPRINT_TOKEN.sub(" ", line, count=1)
    return "@" in rest or "![" in rest or "](" in rest or "://" in rest


def _confirmation_allowed(line: str) -> bool:
    return bool(CONFIRMATION_LINE.match(line) or TRACKED_CONFIRMATION_LINE.match(line))


def _waiver_allowed(line: str) -> bool:
    return _is_waiver_line(line) or bool(TRACKED_LINE.match(line))


def _is_none(text: str) -> bool:
    return text.strip().lower().strip("-* .") == "none"


def section_lines(body: str) -> list[str] | None:
    """The section's lines as CI reads them (comments removed, blank and `None` lines dropped,
    each stripped), or None when the body has no such section."""
    stripped = HTML_COMMENT.sub("", body.replace("\r\n", "\n"))
    match = WAIVER_SECTION.search(stripped)
    if match is None:
        return None
    rest = stripped[match.end() :]
    end = SECTION_END.search(rest)
    section = rest[: end.start()] if end else rest
    # splitlines(), as CI's read_waiver_section does, so this check reads lines where CI does.
    return [t.strip() for t in section.splitlines() if t.strip() and not _is_none(t)]


def insert_waivers(body: str, lines: list[str]) -> tuple[str, list[str]]:
    """The body with `lines` appended to its `## Accepted Review Findings` section, and the lines
    actually added (a line already in the section is skipped). A lone `None` line outside a
    comment is removed there; nothing else in the body changes. Without a section, one is
    appended at the end. Raises UsageError when CI would not read the result as the old lines
    plus the new ones (a heading or `None` hidden in a comment, an unclosed comment)."""
    before = section_lines(body)
    present = set(before or [])
    added = [line for line in lines if line.strip() not in present]
    if not added:
        return body, []
    joined = "\n".join(added)
    spans = [m.span() for m in HTML_COMMENT.finditer(body)]

    def in_comment(start: int, end: int) -> bool:
        return any(s < end and start < e for s, e in spans)

    heading = next(
        (
            m
            for m in WAIVER_SECTION.finditer(body)
            if not in_comment(body.rfind("\n", 0, m.start()) + 1, m.end())
        ),
        None,
    )
    if heading is None:
        new = body.rstrip() + ("\n\n" if body.strip() else "") + "## Accepted Review Findings\n\n"
        new += joined + "\n"
    else:
        end = next(
            (m.start() for m in SECTION_END.finditer(body, heading.end())
             if not in_comment(m.start(), m.start() + 1)),
            len(body),
        )  # fmt: skip
        kept, offset = [], heading.end()
        for raw in body[heading.end() : end].splitlines(keepends=True):
            if not (_is_none(raw) and not in_comment(offset, offset + len(raw))):
                kept.append(raw)
            offset += len(raw)
        section = ("".join(kept).rstrip() or "\n") + "\n" + joined + "\n"
        if end < len(body):
            section += "\n"
        new = body[: heading.end()] + section + body[end:]
    if section_lines(new) != [*(before or []), *(t.strip() for t in added)]:
        raise UsageError(
            "the body's `## Accepted Review Findings` section cannot be edited safely "
            "(a comment hides part of it); edit it through the PR page instead"
        )
    if len(new) > MAX_PR_BODY_CHARS:
        raise UsageError(f"the new body would be longer than {MAX_PR_BODY_CHARS} characters")
    return new, added


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)

    def repo_flags(p, pr=True):
        p.add_argument("--owner", required=True)
        p.add_argument("--repo", required=True)
        if pr:
            p.add_argument("--pr", required=True)

    threads = sub.add_parser("threads")
    repo_flags(threads)
    threads.add_argument("--cursor")
    resolve = sub.add_parser("resolve")
    resolve.add_argument("--thread-id", required=True)
    reply = sub.add_parser("reply")
    repo_flags(reply)
    reply.add_argument("--comment-id", required=True)
    reply.add_argument("--body-file", required=True)
    trigger = sub.add_parser("trigger-comment")
    repo_flags(trigger)
    trigger.add_argument("--body-file", required=True)
    issue = sub.add_parser("issue-create")
    repo_flags(issue, pr=False)
    issue.add_argument("--title", required=True)
    issue.add_argument("--body-file", required=True)
    for name in ("confirm", "add-waiver"):
        lines = sub.add_parser(name)
        repo_flags(lines)
        lines.add_argument("--body-file", required=True)
    repo_flags(sub.add_parser("list-comments"))
    sub.add_parser("whoami")
    sub.add_parser("push-destinations")
    return parser


def build_call(args) -> tuple[list[str], bytes | None]:
    """Validate the parsed arguments; return the one argv they select and its stdin (if any)."""
    command = args.command
    if command == "whoami":
        return ["gh", "api", "user", "--jq", ".login"], None
    if command == "push-destinations":
        return ["git", "remote", "get-url", "--push", "--all", "origin"], None
    if command == "resolve":
        thread_id = _check(args.thread_id, THREAD_RE, "--thread-id")
        return [
            "gh", "api", "graphql", "-f", f"query={RESOLVE_MUTATION}", "-f", f"id={thread_id}",
        ], None  # fmt: skip

    owner, repo = _repo_slug(args)
    if command == "issue-create":
        title = _title(args.title)
        body = read_body(args.body_file)
        return [
            "gh", "issue", "create", "-R", f"{owner}/{repo}", "--title", title, "--body-file", "-",
        ], body  # fmt: skip

    pr = _check(args.pr, NUMBER_RE, "--pr")
    if command == "threads":
        cursor = ["-F", "cursor=null"]
        if args.cursor is not None:
            cursor = ["-f", f"cursor={_check(args.cursor, CURSOR_RE, '--cursor')}"]
        return [
            "gh", "api", "graphql",
            "-f", f"owner={owner}", "-f", f"name={repo}", "-F", f"number={pr}",
            *cursor, "-f", f"query={THREADS_QUERY}",
        ], None  # fmt: skip
    if command == "reply":
        comment_id = _check(args.comment_id, NUMBER_RE, "--comment-id")
        body = read_body(args.body_file)
        endpoint = f"repos/{owner}/{repo}/pulls/{pr}/comments/{comment_id}/replies"
        return ["gh", "api", endpoint, "-F", "body=@-", "--silent"], body
    if command == "trigger-comment":
        body = read_body(args.body_file)
        return ["gh", "pr", "comment", pr, "-R", f"{owner}/{repo}", "--body-file", "-"], body
    if command == "confirm":
        lines = review_lines(read_body(args.body_file), _confirmation_allowed)
        body = ("\n".join(lines) + "\n").encode("utf-8")
        return ["gh", "pr", "comment", pr, "-R", f"{owner}/{repo}", "--body-file", "-"], body
    if command == "add-waiver":
        lines = review_lines(read_body(args.body_file), _waiver_allowed)
        # The argv here is the read; main runs the rest of the sequence (add_waiver).
        return ["gh", "api", f"repos/{owner}/{repo}/pulls/{pr}"], "\n".join(lines).encode("utf-8")
    endpoint = f"repos/{owner}/{repo}/pulls/{pr}/comments"
    return ["gh", "api", endpoint, "--paginate", "--jq", COMMENT_PROJECTION], None


def consume_marker(run, now: float) -> None:
    """Require a fresh wrapper marker and delete it; raise UsageError if there is none."""
    try:
        probe = run(
            ["git", "rev-parse", "--git-dir"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            timeout=PROBE_TIMEOUT,
        )
    except subprocess.TimeoutExpired as exc:
        raise UsageError("git rev-parse timed out, so no marker can be checked") from exc
    if probe.returncode != 0 or not probe.stdout.strip():
        raise UsageError("not inside a git repository, so no marker can be checked")
    marker = Path(probe.stdout.strip()) / "git-kit-marker.txt"
    if marker.is_symlink() or not marker.is_file():
        raise UsageError(_missing_marker_message())
    if not _is_wrapper_marker(marker.read_text(errors="replace").split()):
        raise UsageError(_missing_marker_message())
    # Claim the marker with an atomic rename before trusting it: a concurrent caller loses the
    # rename, and a marker another guard wrote after the check above is restored, never deleted.
    claimed = marker.with_name(f"{marker.name}.claim.{os.getpid()}")
    try:
        os.rename(marker, claimed)
        fields = claimed.read_text(errors="replace").split()
    except OSError as exc:
        raise UsageError(f"could not consume the marker: {exc}") from exc
    if not _is_wrapper_marker(fields):
        try:
            os.link(claimed, marker)
        except OSError:
            pass
        claimed.unlink(missing_ok=True)
        raise UsageError(_missing_marker_message())
    try:
        claimed.unlink()
    except OSError as exc:
        raise UsageError(f"could not consume the marker: {exc}") from exc
    age = now - int(fields[1])
    if not 0 <= age <= MARKER_MAX_AGE:
        raise UsageError(f"the {GUARD} marker is stale or future-dated; write a fresh one")


def _is_wrapper_marker(fields: list[str]) -> bool:
    return len(fields) >= 2 and fields[0] == GUARD and bool(STAMP_RE.fullmatch(fields[1]))


def _missing_marker_message() -> str:
    return (
        f"no {GUARD} marker. Run `git-write-marker.sh {GUARD} <calling-skill>` in its "
        "own Bash call immediately before this one (the marker is single-use, 60 seconds)."
    )


def _push_slug(url: str) -> str | None:
    """`owner/repo` for a GitHub push URL, or None unless the whole remainder is exactly that.

    Only the recognized prefix, one trailing slash and a `.git` suffix are removed; a query,
    fragment, extra path segment or any other leftover makes the URL unsupported rather than echoed.
    """
    if not GITHUB_URL_PREFIX_RE.match(url):
        return None
    slug = GITHUB_URL_PREFIX_RE.sub("", url).rstrip("/").removesuffix(".git")
    owner, _, repo = slug.partition("/")
    if OWNER_RE.fullmatch(owner) and REPO_RE.fullmatch(repo) and repo not in (".", ".."):
        return slug
    return None


def _print_push_destinations(output: str) -> bool:
    """Print one `owner/repo` per push URL; True only if there was at least one and all parsed.

    A URL in an unsupported form prints a fixed marker instead of itself: it can carry credentials
    (in the userinfo, a query or a fragment), and the caller's comparison against the head
    repository fails on the marker anyway.
    """
    slugs = [_push_slug(line.strip()) for line in output.splitlines() if line.strip()]
    for slug in slugs:
        print(slug or UNSUPPORTED_URL)
    return bool(slugs) and all(slugs)


def _read_pr(run, read_argv: list[str]) -> dict:
    """The pull request's JSON, read live; raises BodyChanged when it cannot be read."""
    result = run(
        read_argv,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
        timeout=CALL_TIMEOUT,
    )
    if result.returncode != 0:
        sys.stderr.write(result.stderr)
        raise BodyChanged("could not read the pull request")
    try:
        pr = json.loads(result.stdout)
    except ValueError as exc:
        raise BodyChanged("the pull request read was not JSON") from exc
    if not isinstance(pr, dict) or not isinstance(pr.get("body") or "", str):
        raise BodyChanged("the pull request read has no body field")
    return pr


def add_waiver(run, read_argv: list[str], payload: bytes) -> int:
    """Read the body, add the lines, re-read, write, re-read (see the module docstring)."""
    lines = payload.decode("utf-8").split("\n")
    pr = _read_pr(run, read_argv)
    if pr.get("state") != "open":
        raise BodyChanged(f"the pull request is not open (state {pr.get('state')!r})")
    body = pr.get("body") or ""
    new, added = insert_waivers(body, lines)
    if not added:
        print("every line is already in the section; nothing sent")
        return 0
    again = _read_pr(run, read_argv)
    if again.get("state") != "open":
        raise BodyChanged(f"the pull request is no longer open (state {again.get('state')!r})")
    if (again.get("body") or "") != body:
        raise BodyChanged("the body changed while the edit was prepared; nothing sent, run again")
    write = run(
        ["gh", "api", "-X", "PATCH", read_argv[2], "-F", "body=@-", "--silent"],
        input=new.encode("utf-8"),
        check=False,
        timeout=CALL_TIMEOUT,
    )
    if write.returncode != 0:
        return write.returncode
    after = _read_pr(run, read_argv).get("body") or ""
    if after != new:
        # GitHub may store the body slightly differently (e.g. line endings); what matters is
        # whether the section CI reads now holds every added line.
        landed = set(section_lines(after) or [])
        if any(line.strip() not in landed for line in added):
            raise BodyChanged("the body read after the write lacks an added line; check it")
        print("note: the body read after the write differs from the one sent outside the lines")
    for line in added:
        print(f"added: {line}")
    return 0


def main(argv=None, *, run=subprocess.run, now=time.time) -> int:
    # gh's output and the added lines can hold any character; a piped stream defaults to the
    # locale codec (cp1252 on Windows), which would fail on one after a write already landed.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        args = build_parser().parse_args(argv)
        gh_argv, stdin = build_call(args)
        if args.command in WRITE_COMMANDS:
            consume_marker(run, now())
    except UsageError as exc:
        print(f"git-review-api.py: {exc}", file=sys.stderr)
        return 2
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    try:
        if args.command == "add-waiver":
            try:
                if stdin is None:  # build_call always returns the validated lines for add-waiver
                    raise UsageError("add-waiver received no lines")
                return add_waiver(run, gh_argv, stdin)
            except (BodyChanged, UsageError) as exc:
                print(f"git-review-api.py: {exc}", file=sys.stderr)
                return 1
        if args.command == "push-destinations":
            result = run(
                gh_argv,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
                timeout=CALL_TIMEOUT,
            )
            sys.stderr.write(result.stderr)
            if result.returncode != 0:
                return result.returncode
            return 0 if _print_push_destinations(result.stdout) else 1
        return run(gh_argv, input=stdin, check=False, timeout=CALL_TIMEOUT).returncode
    except FileNotFoundError:
        print(f"git-review-api.py: {gh_argv[0]} is not installed", file=sys.stderr)
        return 127
    except subprocess.TimeoutExpired:
        print(f"git-review-api.py: {gh_argv[0]} timed out after {CALL_TIMEOUT}s", file=sys.stderr)
        return 124


if __name__ == "__main__":
    sys.exit(main())
