"""develop-product reference guidance: built-state evidence and the shared page rendering."""
from pathlib import Path
import unittest

REFS = Path(__file__).resolve().parents[1] / 'skills' / 'develop-product'


def text(name):
    return (REFS / name).read_text(encoding='utf-8')


class DevelopProductGuidance(unittest.TestCase):
    def test_not_built_claim_needs_code_or_test_evidence(self):
        # Parcelo docs/plan.md says the export screen is parked; the inventory lists export-modal.tsx.
        state = text('references/records.md').split('## State rules', 1)[1].split('\n## ', 1)[0]
        self.assertIn('"not built" or "missing"', state)
        self.assertIn('cite code, a test, or a search of the code', state)
        self.assertIn('planning document', state)
        self.assertIn('cannot set built state', state)

    def test_shared_rendering_drops_internal_labels(self):
        stage = text('references/stages.md').split('## 5.', 1)[1].split('\n## ', 1)[0]
        shared = stage.split('**Shared rendering:**', 1)[1].split('\n\n', 1)[0]
        for phrase in ('record IDs', 'source codes', 'decision and implementation labels', 'Markdown as the full record'):
            self.assertIn(phrase, shared)

    def test_writing_gate_routes_to_the_writing_skill_not_retired_checkers(self):
        skill = text('SKILL.md')
        self.assertIn('Apply `writing`', skill)
        self.assertNotIn('check.py', skill)
        self.assertNotIn('writing-diagnostics', skill)
        self.assertNotIn('review-writing', skill)


if __name__ == '__main__':
    unittest.main()
