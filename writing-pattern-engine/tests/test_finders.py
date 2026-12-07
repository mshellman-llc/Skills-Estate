from __future__ import annotations

import unittest

from pattern_engine.finders.lexical import phrase
from pattern_engine.finders.structural import closing_verdict, question_close, title_tail
from pattern_engine.finders.syntactic import contrast_reframe, trailing_ing, triad
from pattern_engine.models import EnforcementLevel, Pattern, ProseUnit, UnitType


def _make_pattern(name: str, finder: str, **args: object) -> Pattern:
    return Pattern(
        name=name,
        group="prose",
        level=EnforcementLevel.FLAG,
        finder=finder,
        finder_args=dict(args),
        what_it_is="test",
        why_it_reads_as_ai="test",
        allowed_when="test",
        examples=(),
    )


class TestFinders(unittest.TestCase):
    def test_closing_verdict_positive_and_guardrails(self) -> None:
        pattern = _make_pattern("closing-verdict", "closing-verdict", max_words=10)
        units = [
            ProseUnit(
                UnitType.SENTENCE, "We migrated the database.", 1, 0, UnitType.PARAGRAPH, 0, False
            ),
            ProseUnit(
                UnitType.SENTENCE,
                "This marks a pivotal milestone for our strategy.",
                2,
                0,
                UnitType.PARAGRAPH,
                0,
                True,
            ),
            ProseUnit(
                UnitType.SENTENCE,
                "Target cutover is 2026-12-15 under DevOps.",
                4,
                0,
                UnitType.PARAGRAPH,
                1,
                True,
            ),
        ]
        hits = closing_verdict(units, pattern)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].line_number, 2)

    def test_triad_catches_parallel_three_part_list(self) -> None:
        pattern = _make_pattern("triad-structure", "triad")
        unit = ProseUnit(
            UnitType.SENTENCE,
            "The system streamlines workflows, enhances security, and drives efficiency.",
            5,
            0,
            UnitType.PARAGRAPH,
        )
        hits = triad([unit], pattern)
        self.assertEqual(len(hits), 1)

    def test_contrast_reframe_catches_not_x_but_y(self) -> None:
        pattern = _make_pattern("contrast-reframe", "contrast-reframe")
        bad = ProseUnit(
            UnitType.SENTENCE,
            "It is not just a tool, but a paradigm shift.",
            6,
            0,
            UnitType.PARAGRAPH,
        )
        good = ProseUnit(
            UnitType.SENTENCE, "The server listens on port 8080.", 7, 0, UnitType.PARAGRAPH
        )
        hits = contrast_reframe([bad, good], pattern)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].line_number, 6)

    def test_trailing_ing_catches_dangling_participle(self) -> None:
        pattern = _make_pattern("trailing-ing", "trailing-ing")
        bad = ProseUnit(
            UnitType.SENTENCE,
            "We upgraded the router, ensuring seamless connectivity.",
            8,
            0,
            UnitType.PARAGRAPH,
        )
        hits = trailing_ing([bad], pattern)
        self.assertEqual(len(hits), 1)

    def test_title_tail_and_question_close(self) -> None:
        t_pat = _make_pattern("title-tail", "title-tail")
        h_bad = ProseUnit(UnitType.HEADING, "Infrastructure: A Pivotal Journey", 1, 0)
        h_good = ProseUnit(UnitType.HEADING, "Infrastructure architecture", 2, 0)
        self.assertEqual(len(title_tail([h_bad, h_good], t_pat)), 1)

        q_pat = _make_pattern("question-close", "question-close")
        q_bad = ProseUnit(
            UnitType.SENTENCE,
            "Ready to transform your workflow?",
            9,
            0,
            UnitType.PARAGRAPH,
            0,
            True,
        )
        self.assertEqual(len(question_close([q_bad], q_pat)), 1)

    def test_phrase_word_boundary_finder(self) -> None:
        p_pat = _make_pattern("delve-lexical", "phrase", terms=["delve", "tapestry"])
        u_bad = ProseUnit(
            UnitType.SENTENCE, "Let us delve into the details.", 10, 0, UnitType.PARAGRAPH
        )
        u_good = ProseUnit(
            UnitType.SENTENCE, "We inspected the configuration.", 11, 0, UnitType.PARAGRAPH
        )
        hits = phrase([u_bad, u_good], p_pat)
        self.assertEqual(len(hits), 1)


if __name__ == "__main__":
    unittest.main()
