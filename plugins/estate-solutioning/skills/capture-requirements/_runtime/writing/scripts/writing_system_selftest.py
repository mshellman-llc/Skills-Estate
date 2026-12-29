#!/usr/bin/env python3
"""Self-test for writing_system.py instructions against a temporary home folder."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / 'writing_system.py'
SOURCE = ('# Working with Megan\n\n## Act\n\nAct on the current request.\n'
          '<!-- only: codex -->\nStart every Codex chat in its project folder.\n<!-- /only -->\n')


class InstructionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.ctx = root / '05-ai-context'
        (self.ctx / 'writing').mkdir(parents=True)
        (self.ctx / 'instructions.md').write_text(SOURCE)
        self.home = root / 'home'
        (self.home / '.claude').mkdir(parents=True)
        (self.home / '.claude' / 'CLAUDE.md').write_text(
            '<!-- MEGAN-OS:BEGIN -->\nOld rules.\n<!-- MEGAN-OS:END -->\n\n# Local notes\n\nKeep me.\n')
        self.agent = root / 'agent'
        self.env = dict(os.environ, WRITING_HOME=str(self.ctx / 'writing'), WRITING_AGENT_HOME=str(self.agent))

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, *args, env=None):
        return subprocess.run([sys.executable, str(TOOL), 'instructions', '--home', str(self.home), *args],
                              capture_output=True, text=True, env=env or self.env, timeout=60)

    def test_rotates_only_generated_backups_after_install(self):
        backups = self.agent / 'backups'
        backups.mkdir(parents=True)
        for n in ('claude-code-20250101T000000Z.md','claude-code-20250102T000000Z.md',
                  'codex-20250101T000000Z.md','claude-code-owner.md'):
            (backups / n).write_text('prior instructions')
        r = self.run_tool('--install', '--json')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((backups / 'claude-code-20250101T000000Z.md').exists())
        self.assertTrue((backups / 'claude-code-20250102T000000Z.md').exists())
        self.assertTrue((backups / 'codex-20250101T000000Z.md').exists())
        self.assertTrue((backups / 'claude-code-owner.md').exists())

    def test_report_without_install_changes_nothing(self):
        before = (self.home / '.claude' / 'CLAUDE.md').read_text()
        out = self.run_tool('--json')
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertFalse(json.loads(out.stdout)['ok'])
        self.assertEqual(before, (self.home / '.claude' / 'CLAUDE.md').read_text())

    def test_install_replaces_the_block_and_keeps_other_text(self):
        out = self.run_tool('--install', '--json')
        self.assertEqual(out.returncode, 0, out.stderr)
        claude = (self.home / '.claude' / 'CLAUDE.md').read_text()
        self.assertNotIn('Old rules.', claude)
        self.assertNotIn('MEGAN-OS', claude)
        self.assertNotIn('Start every Codex chat', claude)
        self.assertTrue(claude.startswith('<!-- MEGAN-AI-CONTEXT:BEGIN -->'))
        self.assertIn('# Local notes\n\nKeep me.', claude)
        self.assertIn('Start every Codex chat', (self.home / '.codex' / 'AGENTS.md').read_text())
        backups = sorted((self.agent / 'backups').glob('*.md'))
        self.assertTrue(any('Old rules.' in b.read_text() for b in backups))
        self.assertFalse(list((self.agent / 'backups').glob('*.json')))
        again = json.loads(self.run_tool('--install', '--json').stdout)
        self.assertFalse(any('backup' in row for row in again['hosts'].values()))
        self.assertEqual(claude, (self.home / '.claude' / 'CLAUDE.md').read_text())

    def test_backups_go_under_the_named_home(self):
        env = {k: v for k, v in self.env.items() if k != 'WRITING_AGENT_HOME'}
        out = self.run_tool('--install', '--json', env=env)
        self.assertEqual(out.returncode, 0, out.stderr)
        backup = json.loads(out.stdout)['hosts']['claude-code']['backup']
        self.assertTrue(backup.startswith(str(self.home / '.agents' / 'writing' / 'backups')), backup)

    def test_unknown_host_block_is_refused(self):
        (self.ctx / 'instructions.md').write_text('Shared.\n<!-- only: chatgpt -->x<!-- /only -->\n')
        out = self.run_tool()
        self.assertNotEqual(out.returncode, 0)
        self.assertIn('unknown hosts: chatgpt', out.stderr)


if __name__ == '__main__':
    unittest.main()
