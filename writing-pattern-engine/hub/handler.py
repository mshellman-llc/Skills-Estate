"""Local Hub MCP bridge invoking pattern_engine.cli on the Mac host."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ENGINE_ROOT = Path(__file__).resolve().parent.parent


def handle_check_writing(
    text: str, file_path: str = "cloud-draft.md", app: str = "claude-ai"
) -> dict[str, Any]:
    """Run pattern_engine.cli check against stdin and return structured JSON."""
    proc = subprocess.run(
        [sys.executable, "-m", "pattern_engine.cli", "check", "--stdin", "--app", app, "--json"],
        input=text,
        capture_output=True,
        text=True,
        cwd=ENGINE_ROOT,
    )
    if proc.returncode == 2:
        return {
            "ok": False,
            "error": "Engine unavailable: BeastMode drive not mounted or patterns dir missing.",
            "details": proc.stderr.strip(),
        }
    try:
        payload: dict[str, Any] = json.loads(proc.stdout)
    except json.JSONDecodeError:
        payload = {"raw_output": proc.stdout, "stderr": proc.stderr}
    payload["passed"] = proc.returncode == 0
    payload["file_path"] = file_path
    return payload


def handle_flag_pattern(line: str, pattern: str, fix: str = "cut") -> dict[str, Any]:
    """Run pattern_engine.cli flag to record a correction and commit to BeastMode Git."""
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pattern_engine.cli",
            "flag",
            "--line",
            line,
            "--pattern",
            pattern,
            "--fix",
            fix,
        ],
        capture_output=True,
        text=True,
        cwd=ENGINE_ROOT,
    )
    return {
        "ok": proc.returncode == 0,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }
