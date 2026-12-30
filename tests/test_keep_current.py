"""keep_current.py reads each tool's plugin list and finds what lags behind main."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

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


    def test_codex_checks_only_the_estate_before_and_after_upgrade(self):
        report = {'actions': [], 'errors': []}
        current = CODEX_LIST.replace('0.4.30', '0.4.35')
        with patch.object(keep_current, 'tool', return_value='codex'), patch.object(
                keep_current, 'sh', side_effect=[(0, CODEX_LIST, ''), (0, '', ''), (0, current, '')]) as run:
            keep_current.keep_codex('0.4.35', report, False)
        listing = ['codex', 'plugin', 'list', '--marketplace', 'skills-estate']
        self.assertEqual([c.args[0] for c in run.call_args_list], [
            listing, ['codex', 'plugin', 'marketplace', 'upgrade', 'skills-estate'], listing])
        self.assertFalse(report['codex']['behind'])
        self.assertFalse(report['errors'])

    def test_inventory_failures_and_disappearing_plugins_are_visible(self):
        for response, parser in [((1, '', 'offline'), keep_current.codex_plugins),
                                 ((0, 'unknown', ''), keep_current.claude_plugins),
                                 ((0, '[]', ''), keep_current.claude_plugins)]:
            report = {'errors': []}
            with patch.object(keep_current, 'sh', return_value=response):
                self.assertIsNone(keep_current.inventory(['cli'], parser, report, ['previous']))
                self.assertTrue(report['errors'])

    def test_quiet_runs_keep_one_state_and_dry_run_leaves_it_intact(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(keep_current, 'tool', return_value=None), \
                patch.object(keep_current, 'refresh_source', return_value=('sha', 'v')), \
                patch.object(keep_current, 'published', return_value='v') as target, \
                patch.object(keep_current, 'keep_managed') as managed, patch('builtins.print') as output:
            state = Path(tmp) / 'state.json'
            self.assertEqual(keep_current.run_once(Path(tmp), state), 0)
            output.assert_not_called()
            saved = state.read_bytes()
            self.assertTrue(json.loads(saved)['current'])
            target.return_value = 'older'
            managed.reset_mock()
            self.assertEqual(keep_current.run_once(Path(tmp), state, True), 1)
            output.assert_called_once()
            managed.assert_not_called()
            self.assertEqual(saved, state.read_bytes())


class ManagedUpdateTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.home = Path(root.name)
        home = patch.object(keep_current, 'HOME', self.home)
        home.start()
        self.addCleanup(home.stop)
        self.report = {'actions': [], 'errors': []}
        self.active = self.home / '.local/state/skills-estate/active.json'
        self.active.parent.mkdir(parents=True)
        self.active.write_text(json.dumps({'release_id': 'a' * 64}))
        (self.home / '.config/skills-estate/repository').mkdir(parents=True)
        self.receipt = self.home / '.local/share/skills-estate/releases' / ('a' * 64) / 'release.json'
        self.receipt.parent.mkdir(parents=True)
        self.set_revision('original')

    def set_revision(self, revision):
        self.receipt.write_text(json.dumps({'provenance': {'source_commit': revision}}))

    def test_current_dry_and_absent_skip_install(self):
        with patch.object(keep_current, 'sh') as run:
            keep_current.keep_managed(self.home, 'original', self.report, False)
            self.assertFalse(self.report['managed']['behind'])
            keep_current.keep_managed(self.home, 'next', self.report, True)
            self.assertTrue(self.report['managed']['behind'])
            self.active.unlink()
            keep_current.keep_managed(self.home, 'next', self.report, False)
            run.assert_not_called()

    def test_success_requires_active_receipt(self):
        def install(args, **kwargs):
            self.assertIn('update', args)
            self.assertIn('--repository', args)
            self.set_revision('next')
            return 0, '', ''
        with patch.object(keep_current, 'tool', return_value='uv'), patch.object(keep_current, 'sh', install):
            keep_current.keep_managed(self.home, 'next', self.report, False)
            self.assertFalse(self.report['managed']['behind'])
            self.assertEqual(self.report['errors'], [])

    def test_stale_receipt_after_command_remains_behind(self):
        with patch.object(keep_current, 'tool', return_value='uv'), patch.object(keep_current, 'sh', return_value=(0, '', '')):
            keep_current.keep_managed(self.home, 'next', self.report, False)
            self.assertTrue(self.report['managed']['behind'])
            self.assertTrue(self.report['errors'])


if __name__ == '__main__':
    unittest.main()
