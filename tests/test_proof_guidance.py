"""Reference guidance that proof runs found missing stays in the skills' linked references."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return re.sub(r'\s+', ' ', (ROOT / path).read_text(encoding='utf-8')).lower()


class ProofGuidanceTests(unittest.TestCase):
    def test_choosing_a_method_covers_a_long_list_with_no_data(self):
        text = read('skills/prioritize-work/references/choosing-a-method.md')
        self.assertIn('no reach', text)
        self.assertIn('past ice\'s comfortable size', text)
        self.assertIn('cut the list into groups', text)

    def test_session_design_resets_state_between_participants(self):
        text = read('skills/plan-usability-study/references/session-design.md')
        for phrase in ('reset', 'browser profile', 'cookies', 'seeded'):
            self.assertIn(phrase, text)
        self.assertRegex(text, r'dates, names and counts')

    def test_audit_checks_repairs_against_recorded_decisions(self):
        text = read('skills/audit-accessibility/references/audit-coverage.md')
        self.assertIn('recorded decisions', text)
        self.assertIn('security rules', text)
        self.assertIn('compliant alternative', text)
        self.assertIn('owner to amend', text)


if __name__ == '__main__':
    unittest.main()
