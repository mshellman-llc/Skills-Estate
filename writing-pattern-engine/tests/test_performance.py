from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from pattern_engine.evaluator import Evaluator
from pattern_engine.loader import load_patterns
from pattern_engine.parser import ProseParser
from pattern_engine.session import SessionManager

FIXTURES_DIR = Path(__file__).parent / "fixtures"


class TestPerformance(unittest.TestCase):
    def test_ten_thousand_words_under_one_second(self) -> None:
        paragraph = (
            "The cluster operates five nodes across the primary datacenter. "
            "Telemetry arrives over gRPC every 100 milliseconds without packet loss. "
            "Memory utilization remains stable under 42 percent load.\n\n"
        )
        large_doc = paragraph * 250  # ~10,000 words
        patterns = load_patterns(FIXTURES_DIR)
        parser = ProseParser()

        with tempfile.TemporaryDirectory() as tmp:
            evaluator = Evaluator(patterns, SessionManager(Path(tmp) / "keeps.json"))
            start = time.perf_counter()
            units = parser.parse(large_doc)
            _ = evaluator.evaluate(units, "benchmark.md")
            elapsed = time.perf_counter() - start

        self.assertLess(elapsed, 1.0, f"Exceeded <1.0s budget: {elapsed:.4f}s")


if __name__ == "__main__":
    unittest.main()
