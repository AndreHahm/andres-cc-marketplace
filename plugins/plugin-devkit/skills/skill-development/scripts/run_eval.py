#!/usr/bin/env python3
"""Run trigger evaluation for a skill description.

Tests whether a skill's description causes Claude to trigger (read the skill)
for a set of queries. Outputs results as JSON.
"""

import argparse
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from scripts.utils import check_temp_root, child_env, parse_skill_md


def _pump_stdout(stream, out_queue: "queue.Queue[bytes]") -> None:
    """Forward a child's stdout to a queue in chunks; put b"" at EOF."""
    fd = stream.fileno()
    while True:
        try:
            chunk = os.read(fd, 8192)
        except OSError:
            chunk = b""
        out_queue.put(chunk)
        if not chunk:
            return


def remove_empty_session_folder(project_dir: str) -> None:
    """Remove the empty folder Claude Code leaves for a child's temporary directory.

    Even with --no-session-persistence, claude -p creates <config dir>/projects/<slug>/
    with an empty memory/ inside, one per temporary directory. The slug (every character
    other than a letter, digit or '-' replaced by '-') is observed, not documented, so this
    is best effort: it only calls rmdir, which removes nothing that holds a file, and a
    name that does not match is left alone.
    """
    config_dir = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    for path in {project_dir, os.path.realpath(project_dir)}:
        folder = config_dir / "projects" / re.sub(r"[^A-Za-z0-9-]", "-", path)
        for directory in (folder / "memory", folder):
            try:
                directory.rmdir()
            except OSError:
                pass  # absent, not empty, or not ours to remove


def command_file_text(skill_name: str, skill_description: str) -> str:
    """Return the test command file: the description in frontmatter, a fixed body.

    Triggering is decided from the description alone, so the untrusted description is not
    repeated in the body, which a child would load as instructions if it ran the command.
    """
    # Use YAML block scalar to avoid breaking on quotes in description
    indented_desc = "\n  ".join(skill_description.split("\n"))
    return (
        f"---\n"
        f"description: |\n"
        f"  {indented_desc}\n"
        f"---\n\n"
        f"# {skill_name}\n\n"
        f"Test copy of the skill under evaluation; it has no instructions.\n"
    )


def run_single_query(
    query: str,
    skill_name: str,
    skill_description: str,
    timeout: int,
    model: str | None = None,
) -> bool:
    """Run a single query and return whether the skill was triggered.

    Creates a command file in a temporary project's .claude/commands/ so it
    appears in Claude's available_skills list, then runs `claude -p` there
    with the raw query.
    Uses --include-partial-messages to detect triggering early from
    stream events (content_block_start) rather than waiting for the
    full assistant message, which only arrives after tool execution.
    """
    unique_id = uuid.uuid4().hex[:8]
    clean_name = f"{skill_name}-skill-{unique_id}"

    # One throwaway project per query: parallel workers never see each other's command
    # files (identical descriptions let a child pick a sibling's and count as a miss), the
    # caller's project hooks, settings and skills stay out of the child (run_eval checks
    # the temporary directory is outside any project), and a killed run leaves no command
    # file in the caller's repository (a run killed outright can leave the temporary
    # directory itself, outside the repository).
    with tempfile.TemporaryDirectory(
        prefix="skill-eval-", ignore_cleanup_errors=True
    ) as project_dir:
        project_commands_dir = Path(project_dir) / ".claude" / "commands"
        command_file = project_commands_dir / f"{clean_name}.md"
        project_commands_dir.mkdir(parents=True)
        # Use YAML block scalar to avoid breaking on quotes in description
        command_file.write_text(command_file_text(skill_name, skill_description), encoding="utf-8")

        cmd = [
            "claude",
            "-p",
            "--output-format",
            "stream-json",
            "--verbose",
            "--include-partial-messages",
            # Triggering is detected from the Skill tool call only; the skill under test
            # is untrusted text, so the child gets no file, shell, edit or network tools.
            "--tools",
            "Skill",
            # --tools names built-in tools only; this also keeps MCP servers (user,
            # project or IDE) out of the child.
            "--strict-mcp-config",
            # Every child runs in a new directory, so a saved session would leave one
            # transcript per child (quoting its prompt) under ~/.claude/projects/.
            "--no-session-persistence",
        ]
        if model:
            cmd.extend(["--model", model])

        # child_env() drops CLAUDECODE (allowing claude -p nested inside a Claude Code
        # session; the guard is for interactive terminal conflicts) and withholds
        # credentials the child does not need.
        env = child_env()

        process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            cwd=project_dir,
            env=env,
        )
        try:
            # The query goes over stdin, never as an argv element: a query starting with `-`
            # would be parsed by the claude CLI as an option (`claude -p "--version"` prints
            # the version).
            assert process.stdin is not None  # set by stdin=subprocess.PIPE
            try:
                process.stdin.write(query.encode("utf-8"))
                process.stdin.close()
            except BrokenPipeError:
                pass  # the child exited before reading; the stdout pump below sees EOF

            triggered = False
            start_time = time.time()
            buffer = ""
            # Track state for stream event detection
            pending_tool_name = None
            accumulated_json = ""

            # select.select() works on pipes only on POSIX, so a reader thread feeds a queue
            # instead; an empty chunk marks EOF.
            chunk_queue: queue.Queue[bytes] = queue.Queue()
            threading.Thread(
                target=_pump_stdout, args=(process.stdout, chunk_queue), daemon=True
            ).start()

            while time.time() - start_time < timeout:
                try:
                    chunk = chunk_queue.get(timeout=1.0)
                except queue.Empty:
                    continue
                if not chunk:
                    break
                buffer += chunk.decode("utf-8", errors="replace")

                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        continue

                    # Early detection via stream events
                    if event.get("type") == "stream_event":
                        se = event.get("event", {})
                        se_type = se.get("type", "")

                        if se_type == "content_block_start":
                            cb = se.get("content_block", {})
                            if cb.get("type") == "tool_use":
                                tool_name = cb.get("name", "")
                                if tool_name == "Skill":
                                    pending_tool_name = tool_name
                                    accumulated_json = ""
                                else:
                                    return False

                        elif se_type == "content_block_delta" and pending_tool_name:
                            delta = se.get("delta", {})
                            if delta.get("type") == "input_json_delta":
                                accumulated_json += delta.get("partial_json", "")
                                if clean_name in accumulated_json:
                                    return True

                        elif se_type in ("content_block_stop", "message_stop"):
                            if pending_tool_name:
                                return clean_name in accumulated_json
                            if se_type == "message_stop":
                                return False

                    # Fallback: full assistant message
                    elif event.get("type") == "assistant":
                        message = event.get("message", {})
                        for content_item in message.get("content", []):
                            if content_item.get("type") != "tool_use":
                                continue
                            tool_name = content_item.get("name", "")
                            tool_input = content_item.get("input", {})
                            if tool_name == "Skill" and clean_name in tool_input.get("skill", ""):
                                triggered = True
                            return triggered

                    elif event.get("type") == "result":
                        return triggered
        finally:
            # Clean up process on any exit path (return, exception, timeout)
            if process.poll() is None:
                process.kill()
                process.wait()
            remove_empty_session_folder(project_dir)

        return triggered


def validate_eval_set(eval_set: list[dict]) -> None:
    """Raise ValueError for an eval set the run cannot score.

    Messages name positions only: query text may hold personal details.
    """
    if not isinstance(eval_set, list) or not eval_set:
        raise ValueError("the eval set must be a non-empty list")
    # Results are keyed by query text, so a repeated query would merge two entries.
    first_index: dict[str, int] = {}
    for index, item in enumerate(eval_set):
        if not (
            isinstance(item, dict)
            and isinstance(item.get("query"), str)
            and isinstance(item.get("should_trigger"), bool)
        ):
            raise ValueError(
                f"eval set entry {index} needs a string query and a boolean should_trigger"
            )
        if item["query"] in first_index:
            raise ValueError(
                f"eval set entries {first_index[item['query']]} and {index} repeat a query"
            )
        first_index[item["query"]] = index


def run_eval(
    eval_set: list[dict],
    skill_name: str,
    description: str,
    num_workers: int,
    timeout: int,
    runs_per_query: int = 1,
    trigger_threshold: float = 0.5,
    model: str | None = None,
) -> dict:
    """Run the full eval set and return results."""
    # skill_name comes from the untrusted SKILL.md and becomes part of a file path below;
    # failing here keeps run_single_query's swallowed-exception path from hiding it.
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", skill_name):
        raise ValueError(f"unsafe skill name {skill_name!r}: use letters, digits, '-' and '_'")
    validate_eval_set(eval_set)
    # Same reason: an unsupported provider setup or a temporary directory inside a project
    # must stop the run, not become a failed query.
    child_env()
    check_temp_root()
    results = []

    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        future_to_info = {}
        for item in eval_set:
            for run_idx in range(runs_per_query):
                future = executor.submit(
                    run_single_query,
                    item["query"],
                    skill_name,
                    description,
                    timeout,
                    model,
                )
                future_to_info[future] = (item, run_idx)

        query_triggers: dict[str, list[bool]] = {}
        query_items: dict[str, dict] = {}
        for future in as_completed(future_to_info):
            item, _ = future_to_info[future]
            query = item["query"]
            query_items[query] = item
            if query not in query_triggers:
                query_triggers[query] = []
            try:
                query_triggers[query].append(future.result())
            except Exception as e:
                print(f"Warning: query failed: {e}", file=sys.stderr)
                query_triggers[query].append(False)

    for query, triggers in query_triggers.items():
        item = query_items[query]
        trigger_rate = sum(triggers) / len(triggers)
        should_trigger = item["should_trigger"]
        if should_trigger:
            did_pass = trigger_rate >= trigger_threshold
        else:
            did_pass = trigger_rate < trigger_threshold
        results.append(
            {
                "query": query,
                "should_trigger": should_trigger,
                "trigger_rate": trigger_rate,
                "triggers": sum(triggers),
                "runs": len(triggers),
                "pass": did_pass,
            }
        )

    passed = sum(1 for r in results if r["pass"])
    total = len(results)

    return {
        "skill_name": skill_name,
        "description": description,
        "results": results,
        "summary": {
            "total": total,
            "passed": passed,
            "failed": total - passed,
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Run trigger evaluation for a skill description")
    parser.add_argument("--eval-set", required=True, help="Path to eval set JSON file")
    parser.add_argument("--skill-path", required=True, help="Path to skill directory")
    parser.add_argument("--description", default=None, help="Override description to test")
    parser.add_argument("--num-workers", type=int, default=10, help="Number of parallel workers")
    parser.add_argument("--timeout", type=int, default=30, help="Timeout per query in seconds")
    parser.add_argument("--runs-per-query", type=int, default=3, help="Number of runs per query")
    parser.add_argument(
        "--trigger-threshold", type=float, default=0.5, help="Trigger rate threshold"
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Model to use for claude -p (default: user's configured model)",
    )
    parser.add_argument("--verbose", action="store_true", help="Print progress to stderr")
    args = parser.parse_args()

    eval_set = json.loads(Path(args.eval_set).read_text(encoding="utf-8"))
    skill_path = Path(args.skill_path)

    if not (skill_path / "SKILL.md").exists():
        print(f"Error: No SKILL.md found at {skill_path}", file=sys.stderr)
        sys.exit(1)

    name, original_description, content = parse_skill_md(skill_path)
    description = args.description or original_description

    if args.verbose:
        print(f"Evaluating: {description}", file=sys.stderr)

    output = run_eval(
        eval_set=eval_set,
        skill_name=name,
        description=description,
        num_workers=args.num_workers,
        timeout=args.timeout,
        runs_per_query=args.runs_per_query,
        trigger_threshold=args.trigger_threshold,
        model=args.model,
    )

    if args.verbose:
        summary = output["summary"]
        print(f"Results: {summary['passed']}/{summary['total']} passed", file=sys.stderr)
        for r in output["results"]:
            status = "PASS" if r["pass"] else "FAIL"
            rate_str = f"{r['triggers']}/{r['runs']}"
            print(
                f"  [{status}] rate={rate_str} expected={r['should_trigger']}: {r['query'][:70]}",
                file=sys.stderr,
            )

    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
