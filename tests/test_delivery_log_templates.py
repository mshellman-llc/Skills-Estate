"""track-delivery seeds a missing log from copies of start-delivery's templates (issue 232)."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'skills'


class LogTemplateTests(unittest.TestCase):
    def test_track_delivery_carries_start_delivery_templates_unchanged(self):
        for name in ('raid-log-template.md', 'decision-log-template.md'):
            self.assertEqual((ROOT / 'track-delivery/assets' / name).read_bytes(),
                             (ROOT / 'start-delivery/assets' / name).read_bytes(), name)

    def test_stewardship_reference_uses_the_template_statuses(self):
        text = (ROOT / 'track-delivery/references/log-stewardship.md').read_text()
        self.assertNotIn('Standing', text)
        self.assertIn('Proposed, Decided or Superseded', text)


if __name__ == '__main__':
    unittest.main()
