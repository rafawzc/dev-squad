#!/usr/bin/env python3
"""Token-saving output filter for Claude Code's Bash tool.

Two modes:

* ``hook`` (default): PreToolUse hook. Reads the hook JSON from stdin and, when
  the command is a single known-noisy command (tests, linters, installs,
  builds), rewrites it so its output is piped through ``filter`` mode. Any other
  command is left untouched. The hook never grants permissions: it only returns
  ``updatedInput``, so the normal permission rules still apply.
* ``filter``: reads command output from stdin and prints a compact version:
  ANSI codes and progress redraws removed, repeated lines collapsed, long output
  cut to head + tail. Error lines from the cut middle are always kept, and the
  full output is saved to a log file whose path is printed.

Opt out per command by adding ``DS_RAW=1`` in front of it, or globally with the
environment variable ``DS_COMPACT=0``.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
import tempfile
import time
from pathlib import Path

MAX_LINES = 120
HEAD_LINES = 25
TAIL_LINES = 70
MAX_KEPT_ERROR_LINES = 80
MAX_LINE_CHARS = 400

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07]*\x07")
ERROR_RE = re.compile(
    r"error|exception|traceback|fail|fatal|panic|assert|warning|^E\s|"
    r"^\s*File \"|^\s*at |✗|✘|×",
    re.IGNORECASE,
)
# Anything that makes the command more than one simple command.
COMPOUND_RE = re.compile(r"[;&|<>`\n]|\$\(")
ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")

# First words (after env assignments) whose output is worth compacting.
NOISY_PREFIXES: tuple[tuple[str, ...], ...] = (
    ("pytest",),
    ("uv", "run", "pytest"),
    ("uv", "run", "mypy"),
    ("uv", "run", "ruff"),
    ("uv", "sync"),
    ("uv", "pip", "install"),
    ("python", "-m", "pytest"),
    ("python3", "-m", "pytest"),
    ("mypy",),
    ("ruff",),
    ("pip", "install"),
    ("npm", "install"),
    ("npm", "ci"),
    ("npm", "test"),
    ("npm", "run"),
    ("pnpm", "install"),
    ("pnpm", "test"),
    ("pnpm", "lint"),
    ("pnpm", "typecheck"),
    ("pnpm", "build"),
    ("pnpm", "run"),
    ("npx", "vitest"),
    ("npx", "playwright"),
    ("npx", "tsc"),
    ("go", "test"),
    ("go", "build"),
    ("go", "vet"),
    ("cargo", "build"),
    ("cargo", "test"),
    ("docker", "build"),
    ("docker", "compose", "build"),
    ("docker", "compose", "up"),
    ("docker", "compose", "pull"),
    ("make",),
)


# ---------------------------------------------------------------- filter mode


def clean_line(line: str) -> str:
    """Strip ANSI codes, keep only the final redraw of a \\r line, cap length."""
    line = ANSI_RE.sub("", line)
    if "\r" in line:
        line = line.rstrip("\r").rsplit("\r", 1)[-1]
    line = line.rstrip()
    if len(line) > MAX_LINE_CHARS:
        line = f"{line[:MAX_LINE_CHARS]} … [+{len(line) - MAX_LINE_CHARS} chars]"
    return line


def collapse_repeats(lines: list[str]) -> list[str]:
    """Collapse runs of identical consecutive lines into one line plus a count."""
    result: list[str] = []
    index = 0
    while index < len(lines):
        run_end = index
        while run_end + 1 < len(lines) and lines[run_end + 1] == lines[index]:
            run_end += 1
        result.append(lines[index])
        repeats = run_end - index
        if repeats > 0:
            result.append(f"[ds: line above repeated {repeats} more times]")
        index = run_end + 1
    return result


def cut_middle(lines: list[str], log_path: str | None) -> list[str]:
    """Keep head and tail; from the middle keep only error-looking lines."""
    if len(lines) <= MAX_LINES:
        return lines
    head = lines[:HEAD_LINES]
    tail = lines[-TAIL_LINES:]
    middle = lines[HEAD_LINES:-TAIL_LINES]
    errors = [line for line in middle if ERROR_RE.search(line)]
    kept_errors = errors[:MAX_KEPT_ERROR_LINES]
    where = f" full output: {log_path}" if log_path else ""
    note = (
        f"[ds: {len(middle)} lines cut, {len(kept_errors)} error lines kept"
        f"{' (more were cut)' if len(errors) > len(kept_errors) else ''};{where}]"
    )
    return [*head, note, *kept_errors, "[ds: end of cut]", *tail]


def compact(text: str, log_path: str | None = None) -> str:
    """Return the compact form of a command's output."""
    lines = [clean_line(line) for line in text.split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return "\n".join(cut_middle(collapse_repeats(lines), log_path))


def save_log(text: str) -> str | None:
    """Save the raw output so nothing is lost; return the path or None."""
    try:
        base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
        log_dir = base / "ds-output"
        log_dir.mkdir(parents=True, exist_ok=True)
        fd, path = tempfile.mkstemp(
            prefix=time.strftime("%Y%m%d-%H%M%S-"), suffix=".log", dir=log_dir
        )
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path
    except OSError:
        return None


def run_filter() -> int:
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    needs_log = raw.count("\n") > MAX_LINES
    log_path = save_log(raw) if needs_log else None
    sys.stdout.write(compact(raw, log_path))
    sys.stdout.write("\n")
    return 0


# ------------------------------------------------------------------ hook mode


def command_words(command: str) -> list[str] | None:
    """Words of a single simple command without leading env assignments."""
    if COMPOUND_RE.search(command):
        return None
    try:
        words = shlex.split(command)
    except ValueError:
        return None
    while words and ENV_ASSIGN_RE.match(words[0]):
        if words[0].startswith("DS_RAW="):
            return None
        words = words[1:]
    return words


def is_noisy(command: str) -> bool:
    words = command_words(command)
    if not words:
        return False
    return any(tuple(words[: len(prefix)]) == prefix for prefix in NOISY_PREFIXES)


def rewrite(command: str, script: str) -> str:
    """Pipe the command through the filter, keeping its exit status."""
    filter_cmd = f"{shlex.quote(sys.executable)} {shlex.quote(script)} filter"
    return f"set -o pipefail\n{{ {command}\n}} 2>&1 | {filter_cmd}"


def run_hook() -> int:
    if os.environ.get("DS_COMPACT") == "0":
        return 0
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return 0
    if payload.get("tool_name") != "Bash":
        return 0
    tool_input = payload.get("tool_input") or {}
    command = tool_input.get("command")
    if not isinstance(command, str) or tool_input.get("run_in_background"):
        return 0
    if not is_noisy(command):
        return 0
    updated = {**tool_input, "command": rewrite(command, os.path.abspath(__file__))}
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "updatedInput": updated,
        }
    }
    json.dump(output, sys.stdout)
    return 0


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) > 1 else "hook"
    if mode == "filter":
        return run_filter()
    if mode == "hook":
        return run_hook()
    sys.stderr.write(f"unknown mode: {mode}\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
