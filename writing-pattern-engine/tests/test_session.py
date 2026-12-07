from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from pattern_engine.session import SessionManager


class TestSessionManager(unittest.TestCase):
    def test_allows_one_keep_per_pattern_per_file_and_blocks_second(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mgr = SessionManager(Path(tmp) / "keeps.json")
            mgr.add_keep("draft.md", 10, "triad-structure", "Three statutory tiers.")
            self.assertTrue(mgr.is_kept("draft.md", 10, "triad-structure"))

            with self.assertRaises(ValueError):
                mgr.add_keep("draft.md", 22, "triad-structure", "Second triad attempt.")

    def test_rewrite_loop_breaker_unblocks_after_two_attempts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mgr = SessionManager(Path(tmp) / "keeps.json")
            self.assertFalse(mgr.record_rewrite_attempt("draft.md", 14))
            self.assertFalse(mgr.record_rewrite_attempt("draft.md", 14))
            # Third check / >2 attempts triggers breaker
            self.assertTrue(mgr.is_loop_broken("draft.md", 14))


if __name__ == "__main__":
    unittest.main()
