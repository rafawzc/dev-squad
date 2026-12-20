"""Tests for hooks/compact_output.py (run: uv run --with pytest pytest tests)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "hooks" / "compact_output.py"
spec = importlib.util.spec_from_file_location("compact_output", SCRIPT)
assert spec and spec.loader
co = importlib.util.module_from_spec(spec)
spec.loader.exec_module(co)


def test_strips_ansi_codes() -> None:
    assert co.compact("\x1b[32mPASSED\x1b[0m test_a") == "PASSED test_a"


def test_keeps_only_last_carriage_return_redraw() -> None:
    assert co.compact("10%\r50%\r100% done") == "100% done"


def test_collapses_repeated_lines() -> None:
    out = co.compact("same\nsame\nsame\nother").split("\n")
    assert out == ["same", "[ds: line above repeated 2 more times]", "other"]


def test_short_output_is_unchanged() -> None:
    text = "\n".join(f"line {i}" for i in range(co.MAX_LINES))
    assert co.compact(text) == text


def test_long_output_keeps_head_tail_and_middle_errors() -> None:
    lines = [f"ok {i}" for i in range(500)]
    lines[200] = "E   AssertionError: expected 1"
    lines[300] = "Traceback (most recent call last):"
    out = co.compact("\n".join(lines), "/tmp/x.log").split("\n")

    assert out[: co.HEAD_LINES] == lines[: co.HEAD_LINES]
    assert out[-co.TAIL_LINES :] == lines[-co.TAIL_LINES :]
    assert "E   AssertionError: expected 1" in out
    assert "Traceback (most recent call last):" in out
    assert "ok 250" not in out
    assert any("/tmp/x.log" in line for line in out)
    assert len(out) < 110


def test_very_long_line_is_truncated() -> None:
    out = co.compact("x" * 1000)
    assert out.startswith("x" * co.MAX_LINE_CHARS)
    assert "+600 chars" in out


def test_noisy_commands_are_detected() -> None:
    assert co.is_noisy("uv run pytest -q tests")
    assert co.is_noisy("CI=1 pnpm install")
    assert co.is_noisy("docker compose up -d")


def test_other_and_compound_commands_are_ignored() -> None:
    assert not co.is_noisy("cat README.md")
    assert not co.is_noisy("git status")
    assert not co.is_noisy("uv run pytest | tail")
    assert not co.is_noisy("cd x && pytest")
    assert not co.is_noisy("DS_RAW=1 uv run pytest")
    assert not co.is_noisy("pytest 'unterminated")


def _run_hook(payload: dict[str, object]) -> str:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "hook"],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def test_hook_rewrites_noisy_command_and_keeps_other_fields() -> None:
    out = json.loads(
        _run_hook(
            {
                "tool_name": "Bash",
                "tool_input": {"command": "uv run pytest", "timeout": 5000},
            }
        )
    )
    spec_out = out["hookSpecificOutput"]
    assert spec_out["hookEventName"] == "PreToolUse"
    assert "permissionDecision" not in spec_out
    assert spec_out["updatedInput"]["timeout"] == 5000
    assert "uv run pytest" in spec_out["updatedInput"]["command"]
    assert "pipefail" in spec_out["updatedInput"]["command"]


def test_hook_leaves_other_commands_and_bad_input_alone() -> None:
    assert _run_hook({"tool_name": "Bash", "tool_input": {"command": "ls"}}) == ""
    assert _run_hook({"tool_name": "Read", "tool_input": {}}) == ""
    assert (
        _run_hook(
            {
                "tool_name": "Bash",
                "tool_input": {"command": "pytest", "run_in_background": True},
            }
        )
        == ""
    )


def test_rewritten_command_keeps_exit_status() -> None:
    command = co.rewrite("exit 3", str(SCRIPT))
    result = subprocess.run(["bash", "-c", command], check=False, capture_output=True)
    assert result.returncode == 3
