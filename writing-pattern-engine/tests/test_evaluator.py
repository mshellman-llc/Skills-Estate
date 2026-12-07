from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from pattern_engine.evaluator import Evaluator
from pattern_engine.models import EnforcementLevel, Pattern, ProseUnit, UnitType
from pattern_engine.session import SessionManager


class TestEvaluator(unittest.TestCase):
    def test_device_level_allows_one_and_flags_cluster(self) -> None:
        triad_pat = Pattern(
            name="triad-structure",
            group="prose",
            level=EnforcementLevel.DEVICE,
            finder="triad",
            finder_args={"window": 10, "max_allowed": 1},
            what_it_is="Three parallel items",
            why_it_reads_as_ai="Default rhythm",
            allowed_when="Real domain list",
            examples=(),
        )
        units_single = [
            ProseUnit(
                UnitType.SENTENCE,
                "We value speed, clarity, and rigor.",
                1,
                0,
                UnitType.PARAGRAPH,
                0,
                True,
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            session = SessionManager(Path(tmp) / "keeps.json")
            ev = Evaluator([triad_pat], session_manager=session)
            self.assertEqual(len(ev.evaluate(units_single, "doc.md").blocking_hits), 0)

            units_clustered = [
                ProseUnit(
                    UnitType.SENTENCE,
                    "We value speed, clarity, and rigor.",
                    1,
                    0,
                    UnitType.PARAGRAPH,
                    0,
                    True,
                ),
                ProseUnit(
                    UnitType.SENTENCE,
                    "The team built, tested, and shipped the service.",
                    3,
                    0,
                    UnitType.PARAGRAPH,
                    1,
                    True,
                ),
            ]
            result = ev.evaluate(units_clustered, "doc.md")
            self.assertEqual(len(result.blocking_hits), 1)
            self.assertEqual(result.blocking_hits[0].line_number, 3)

    def test_describe_and_judge_never_block(self) -> None:
        judge_pat = Pattern(
            name="title-tail",
            group="prose",
            level=EnforcementLevel.JUDGE,
            finder="title-tail",
            finder_args={},
            what_it_is="Heading check",
            why_it_reads_as_ai="Teaser colon",
            allowed_when="Descriptive",
            examples=(),
        )
        units = [ProseUnit(UnitType.HEADING, "Deploy: A New Era", 1, 0)]
        with tempfile.TemporaryDirectory() as tmp:
            ev = Evaluator([judge_pat], session_manager=SessionManager(Path(tmp) / "keeps.json"))
            res = ev.evaluate(units, "doc.md")
            self.assertEqual(len(res.blocking_hits), 0)
            self.assertTrue(len(res.judge_items) >= 1)


if __name__ == "__main__":
    unittest.main()
