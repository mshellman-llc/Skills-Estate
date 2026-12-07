from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestCLI(unittest.TestCase):
    def test_check_clean_draft_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_state:
            env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "PATTERN_ENGINE_STATE_DIR": tmp_state}
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pattern_engine.cli",
                    "check",
                    str(FIXTURES_DIR / "draft-clean.md"),
                    "--patterns-dir",
                    str(FIXTURES_DIR),
                    "--json",
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertEqual(payload["hit_count"], 0)

    def test_check_dirty_draft_exits_one_with_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_state:
            env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "PATTERN_ENGINE_STATE_DIR": tmp_state}
            proc = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pattern_engine.cli",
                    "check",
                    str(FIXTURES_DIR / "draft-dirty.md"),
                    "--patterns-dir",
                    str(FIXTURES_DIR),
                    "--json",
                ],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(proc.returncode, 1, proc.stderr)
            payload = json.loads(proc.stdout)
            self.assertGreater(payload["hit_count"], 0)


if __name__ == "__main__":
    unittest.main()
