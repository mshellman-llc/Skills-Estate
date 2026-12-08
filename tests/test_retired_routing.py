"""Retirement removes selection; a retired name cannot come back as an alias, mode or route."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import catalog
import plugins
from portable import assemble, runtime_closure


class RetiredRoutingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for directory in ('config', 'agents'):
            shutil.copytree(ROOT / directory, self.root / directory)
        # Selection validation only needs source entrypoint identities.
        for source in (ROOT / 'skills').glob('*/SKILL.md'):
            target = self.root / 'skills' / source.parent.name / 'SKILL.md'
            target.parent.mkdir(parents=True)
            target.write_bytes(source.read_bytes())

    def retire_editor(self):
        """Register a retired editor that may not return even as a mode, as writing-diagnostics was
        until it was removed from source (Hub decision 447)."""
        file = self.root / 'config/retired-entrypoints.json'
        policy = json.loads(file.read_text())
        policy['entries']['old-editor'] = {'successor': 'writing', 'retained_runtime': 'old-editor-runtime',
                                           'reason': 'Synthetic retirement for this test.'}
        file.write_text(json.dumps(policy))
        self.write_catalog(lambda r: r.setdefault('internal', []).append('old-editor-runtime'))
        runtime = self.root / 'skills/old-editor-runtime/SKILL.md'
        runtime.parent.mkdir(parents=True)
        runtime.write_text('---\nname: old-editor-runtime\ndescription: Synthetic internal runtime.\n---\n')

    def write_catalog(self, change):
        file = self.root / 'config/skill-catalog.json'
        record = json.loads(file.read_text())
        change(record)
        file.write_text(json.dumps(record))

    def test_retired_maintenance_modes_route_through_their_installed_owner(self):
        item = catalog.entries(ROOT)['maintain-skills-estate']
        self.assertEqual(set(item['modes'].values()),
                         {'author-estate-skill', 'release-skill-package'})
        settings = plugins.config(ROOT)
        self.assertEqual(plugins.router_modules(ROOT, settings['bundles']['estate-governance']),
                         ['maintain-skills-estate', 'load-project-context', 'capture-knowledge', 'check-knowledge-hub',
                          'reconcile-knowledge'])
        for old in item['modes'].values():
            self.assertNotIn(old, catalog.entries(ROOT))

    def test_public_alias_or_mode_cannot_revive_retired_editor(self):
        self.retire_editor()
        catalog.entries(self.root)
        original = (self.root / 'config/skill-catalog.json').read_bytes()
        for alias in ('old-editor', 'new-editor'):
            (self.root / 'config/skill-catalog.json').write_bytes(original)
            self.write_catalog(lambda r: r['entries'].update({alias: {'source': 'old-editor-runtime'}}))
            with self.assertRaisesRegex(ValueError, 'Retired workflow'):
                catalog.entries(self.root)
        (self.root / 'config/skill-catalog.json').write_bytes(original)
        self.write_catalog(lambda r: r['entries']['writing'].update({'modes': {'old editor': 'old-editor-runtime'}}))
        with self.assertRaisesRegex(ValueError, 'Retired workflow'):
            catalog.entries(self.root)

    def test_router_and_additional_routes_cannot_revive_retired_editor(self):
        self.retire_editor()
        router = self.root / 'agents/writing-router.md'
        router.write_text(router.read_text().replace('- `writing`', '- `old-editor`'))
        with self.assertRaisesRegex(ValueError, 'Router selects retired'):
            catalog.entries(self.root)
        router.write_bytes((ROOT / 'agents/writing-router.md').read_bytes())
        file = self.root / 'config/plugin-bundles.json'
        data = json.loads(file.read_text())
        data['bundles']['estate-quality']['additional_routes'] = ['old-editor']
        file.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, 'Router selects retired'):
            plugins.config(self.root)

    def test_successor_runtime_and_catalog_are_required(self):
        self.retire_editor()
        self.write_catalog(lambda r: r['entries'].pop('writing'))
        with self.assertRaisesRegex(ValueError, 'preserve its successor'):
            catalog.entries(self.root)
        (self.root / 'config/skill-catalog.json').unlink()
        with self.assertRaisesRegex(ValueError, 'explicit skill catalog'):
            catalog.entries(self.root)

    def test_legacy_bundler_cannot_export_retired_source_or_bypass_catalog(self):
        script = ROOT / 'skills/maintain-skills-estate/scripts/build_bundles.py'
        output = self.root / 'legacy-output'
        refused = subprocess.run([sys.executable, str(script), '--source', str(ROOT / 'skills'),
                                  '--out', str(output), '--skill', 'writing-diagnostics', '--no-gate'],
                                 capture_output=True, text=True)
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn('task catalog', refused.stderr)
        self.assertFalse(output.exists())
        isolated = self.root / 'non-estate/legacy-skills/writing-diagnostics'
        isolated.mkdir(parents=True)
        (isolated / 'SKILL.md').write_text('---\nname: writing-diagnostics\ndescription: Removed internal runtime.\n---\n')
        (isolated / 'skill.yaml').write_text('schema_version: 1\nname: writing-diagnostics\nstatus: internal\n')
        skipped = subprocess.run([sys.executable, str(script), '--source', str(isolated.parent),
                                  '--out', str(output), '--skill', 'writing-diagnostics', '--no-gate'],
                                 capture_output=True, text=True)
        self.assertEqual(skipped.returncode, 0, skipped.stdout + skipped.stderr)
        self.assertIn('status internal', skipped.stdout)
        self.assertFalse(output.exists())

    def test_removed_engine_is_absent_and_successor_carries_check(self):
        self.assertNotIn('writing-diagnostics', catalog.entries(ROOT))
        self.assertFalse((ROOT / 'skills/writing-diagnostics').exists())
        package = self.root / 'isolated/writing'
        assemble(ROOT, 'writing', package, runtime_closure(ROOT, 'writing'))
        self.assertEqual([p.relative_to(package).as_posix() for p in package.rglob('SKILL.md')], ['SKILL.md'])
        self.assertFalse((package / '_runtime/writing-diagnostics').exists())
        self.assertTrue((package / 'scripts/route_check.py').is_file())
        self.assertFalse((package / 'scripts/check.py').exists())
        before = self.root / 'before.md'
        before.write_text('The contract covers 12 accounts.\n')
        draft = self.root / 'draft.md'
        draft.write_text('The contract covers 15 accounts.\n')
        scanner = ROOT / 'skills/build-interactive-proposal/scripts/rewrite_scan.py'
        figures = subprocess.run([sys.executable, str(scanner), '--tie-out', str(before), str(draft)],
                                 cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(figures.returncode, 0, 'A changed commercial figure must be detected')

if __name__ == '__main__':
    unittest.main()
