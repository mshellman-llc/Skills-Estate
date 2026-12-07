from __future__ import annotations

import unittest

from pattern_engine.models import UnitType
from pattern_engine.parser import ProseParser


class TestProseParser(unittest.TestCase):
    def setUp(self) -> None:
        self.parser = ProseParser()

    def test_strips_frontmatter_code_fences_and_blockquotes(self) -> None:
        content = (
            "---\n"
            "title: Draft\n"
            "---\n\n"
            "# Real Heading\n\n"
            "First paragraph sentence.\n\n"
            "```python\n"
            "def fake_sentence():\n"
            "    return 'This marks a pivotal milestone.'\n"
            "```\n\n"
            "> Quoted line that should be skipped.\n\n"
            "Second paragraph sentence.\n"
        )
        units = self.parser.parse(content)
        texts = [u.text for u in units]
        self.assertIn("Real Heading", texts)
        self.assertIn("First paragraph sentence.", texts)
        self.assertIn("Second paragraph sentence.", texts)
        self.assertNotIn("title: Draft", texts)
        self.assertFalse(any("fake_sentence" in t for t in texts))
        self.assertFalse(any("Quoted line" in t for t in texts))

    def test_abbreviation_and_decimal_sentence_splitting(self) -> None:
        content = "We deployed e.g. Redis 7.2 vs. Memcached. Latency dropped by 14.5%."
        units = self.parser.parse(content)
        sentences = [u.text for u in units if u.unit_type == UnitType.SENTENCE]
        self.assertEqual(len(sentences), 2)
        self.assertEqual(sentences[0], "We deployed e.g. Redis 7.2 vs. Memcached.")
        self.assertEqual(sentences[1], "Latency dropped by 14.5%.")

    def test_marks_last_sentence_in_paragraph(self) -> None:
        content = "Sentence one. Sentence two.\n\nOnly sentence."
        units = self.parser.parse(content)
        sentences = [u for u in units if u.unit_type == UnitType.SENTENCE]
        self.assertEqual(len(sentences), 3)
        self.assertFalse(sentences[0].is_block_last)
        self.assertTrue(sentences[1].is_block_last)
        self.assertTrue(sentences[2].is_block_last)

    def test_normalizes_markdown_links_and_inline_formatting(self) -> None:
        content = (
            "Read the [architecture guide](https://example.com) for **exact** `latency` numbers."
        )
        units = self.parser.parse(content)
        sentences = [u.text for u in units if u.unit_type == UnitType.SENTENCE]
        self.assertEqual(sentences[0], "Read the architecture guide for exact latency numbers.")


if __name__ == "__main__":
    unittest.main()
