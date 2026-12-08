"""keep_current.py reads each tool's plugin list and finds what lags behind main."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import keep_current  # noqa: E402

CODEX_LIST = """Marketplace `skills-estate`
/Users/x/.codex/.tmp/marketplaces/skills-estate/.claude-plugin/marketplace.json
estate-career@skills-estate       installed, disabled  0.4.30   /x/plugins/estate-career
estate-writing@skills-estate      installed, enabled   0.4.35   /x/plugins/estate-writing
estate-salesforce@skills-estate   not installed                 /x/plugins/estate-salesforce
hercules-real-estate@openai-curated-remote   not installed   1.0.0   plugin_asdk_app_1
"""


class KeepCurrent(unittest.TestCase):
    def test_reads_claude_code_plugins_and_skips_other_marketplaces(self):
        text = json.dumps([
            {'id': 'estate-writing@skills-estate', 'version': '0.4.22', 'scope': 'user'},
            {'id': 'estate-career@skills-estate', 'version': '0.4.35'},
            {'id': 'figma@claude-plugins-official', 'version': '2.0.0', 'scope': 'user'},
        ])
        found = keep_current.claude_plugins(text)
        self.assertEqual(found, [('estate-writing@skills-estate', '0.4.22', 'user'),
                                 ('estate-career@skills-estate', '0.4.35', 'user')])
        self.assertEqual(keep_current.lagging(found, '0.4.35'), [('estate-writing@skills-estate', '0.4.22', 'user')])

    def test_bad_claude_output_reads_as_nothing_installed(self):
        self.assertEqual(keep_current.claude_plugins('not json'), [])

    def test_reads_installed_codex_plugins_only(self):
        found = keep_current.codex_plugins(CODEX_LIST)
        self.assertEqual(found, [('estate-career@skills-estate', '0.4.30'), ('estate-writing@skills-estate', '0.4.35')])
        self.assertEqual(keep_current.lagging(found, '0.4.35'), [('estate-career@skills-estate', '0.4.30')])

    def test_targets_the_published_plugin_version_not_the_bundle_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)
            meta = source / 'plugins' / 'estate-writing' / '.claude-plugin'
            meta.mkdir(parents=True)
            (meta / 'plugin.json').write_text(json.dumps({'name': 'estate-writing', 'version': '0.4.35'}))
            target = lambda pid: keep_current.published(source, pid)  # noqa: E731
            self.assertEqual(target('estate-writing@skills-estate'), '0.4.35')
            self.assertIsNone(target('estate-gone@skills-estate'))
            found = [('estate-writing@skills-estate', '0.4.35'), ('estate-gone@skills-estate', '0.1.0')]
            self.assertEqual(keep_current.lagging(found, target), [])
            self.assertEqual(keep_current.lagging([('estate-writing@skills-estate', '0.4.30')], target),
                             [('estate-writing@skills-estate', '0.4.30')])


if __name__ == '__main__':
    unittest.main()
