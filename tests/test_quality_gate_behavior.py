"""Exercise quality-record refusals through the packaged command."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from portable import assemble


class QualityRecordTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.package = self.base / 'review-deliverable'
        assemble(ROOT, 'review-deliverable', self.package, [])
        self.record = {
            'artifact': {'id': 'synthetic-memo', 'type': 'memo'},
            'controls_selected': ['source-check'],
            'checks': [{'control': 'source-check', 'verdict': 'pass',
                        'citation': 'Synthetic source, line 1'}],
            'release': {'released': True},
            'hub_update': {'status': 'not_applicable'},
        }

    def invoke(self, record):
        path = self.base / 'record.json'
        path.write_text(json.dumps(record), encoding='utf-8')
        result = subprocess.run(
            [sys.executable, str(self.package / 'scripts/quality_gate.py'), str(path), '--json'],
            cwd=self.package, capture_output=True, text=True)
        self.assertNotIn('Traceback', result.stderr)
        return result, json.loads(result.stdout)

    def test_boolean_release_and_honest_blocked_record(self):
        result, verdict = self.invoke(self.record)
        self.assertEqual(result.returncode, 0)
        self.assertTrue(verdict['released'])
        self.record['release']['released'] = False
        self.record['checks'][0]['verdict'] = 'blocked'
        result, verdict = self.invoke(self.record)
        self.assertEqual(result.returncode, 0)
        self.assertTrue(verdict['valid'])
        self.assertFalse(verdict['released'])
        self.assertTrue(verdict['blockers'])

    def test_release_is_never_inferred_from_truthiness(self):
        for value in ['false', 'true', 0, 1, [], {}, None]:
            with self.subTest(value=value):
                record = copy.deepcopy(self.record)
                record['release']['released'] = value
                result, verdict = self.invoke(record)
                self.assertEqual(result.returncode, 1)
                self.assertFalse(verdict['released'])
                self.assertFalse(verdict['valid'])

    def test_malformed_nested_values_return_structured_refusals(self):
        changes = [
            ('release', {}), ('release', 'approved'),
            ('controls_selected', 'source-check'), ('controls_selected', [[]]),
            ('controls_selected', []), ('controls_selected', ['source-check', 'source-check']),
            ('controls_selected', ['unperformed-check']),
            ('assertions', {'kind': 'financial_figure'}), ('assertions', 'financial_figure'),
            ('assertions', [None]), ('assertions', [{'kind': []}]),
            ('checks', [None]), ('checks', [{'control': [], 'verdict': 'pass'}]),
            ('checks', [{'control': 'source-check', 'verdict': {}}]),
            ('hub_update', {'status': []}), ('hub_update', {'status': ' '}),
            ('artifact', {'client_prose': 'false'}),
            ('artifact', {'brand_render': 0}), ('artifact', {'narrative_final': []}),
        ]
        for key, value in changes:
            with self.subTest(key=key, value=value):
                record = copy.deepcopy(self.record)
                record[key] = value
                result, verdict = self.invoke(record)
                self.assertEqual(result.returncode, 1)
                self.assertFalse(verdict['valid'])
                self.assertFalse(verdict['released'])
                self.assertTrue(verdict['findings'])

    def test_unsupported_financial_claim_and_uncited_pass_still_refuse(self):
        record = copy.deepcopy(self.record)
        record['assertions'] = [{'kind': 'financial_figure', 'supported_by': 'missing'}]
        result, verdict = self.invoke(record)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(verdict['released'])
        self.assertIn('fail-closed', {f['code'] for f in verdict['findings']})
        record = copy.deepcopy(self.record)
        record['checks'][0]['citation'] = ''
        result, verdict = self.invoke(record)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(verdict['released'])
        self.assertIn('uncited-pass', {f['code'] for f in verdict['findings']})

    def final_narrative(self):
        record = copy.deepcopy(self.record)
        record['artifact'].update(path='memo.md', client_prose=True, narrative_final=True)
        record['controls_selected'] = ['writing']
        record['checks'] = [{'control': 'writing', 'verdict': 'pass', 'citation': 'Synthetic memo, every line'}]
        return record

    def test_unknown_assertion_kinds_are_refused_before_release(self):
        for kind in ['approval', 'financial-figure', 'approval_status ', 'unsupported']:
            with self.subTest(kind=kind):
                record = copy.deepcopy(self.record)
                record['assertions'] = [{'kind': kind, 'supported_by': 'missing'}]
                result, verdict = self.invoke(record)
                self.assertEqual(result.returncode, 1)
                self.assertFalse(verdict['released'])
                self.assertIn('assertion-kind', {f['code'] for f in verdict['findings']})
        for kind in ['narrative', 'other']:
            record['assertions'] = [{'kind': kind}]
            result, verdict = self.invoke(record)
            self.assertTrue(verdict['released'], verdict)
        record['assertions'] = [{'kind': 'approval_status', 'supported_by': 'missing'}]
        result, verdict = self.invoke(record)
        self.assertFalse(verdict['released'])
        self.assertIn('fail-closed', {f['code'] for f in verdict['findings']})

    def test_styled_capable_paths_need_explicit_review_applicability(self):
        for suffix in ['.html', '.HTM', '.pptx', '.docx', '.xlsx', '.pdf']:
            with self.subTest(suffix=suffix):
                record = copy.deepcopy(self.record)
                record['artifact']['path'] = 'artifact' + suffix
                result, verdict = self.invoke(record)
                self.assertFalse(verdict['released'])
                self.assertIn('brand-applicability', {f['code'] for f in verdict['findings']})
                record['artifact']['brand_render'] = True
                result, verdict = self.invoke(record)
                self.assertFalse(verdict['released'])
                self.assertIn('unrouted-control', {f['code'] for f in verdict['findings']})
                record['artifact']['brand_render'] = False
                result, verdict = self.invoke(record)
                self.assertTrue(verdict['released'], verdict)

    def test_final_narrative_needs_a_writing_check_that_ran(self):
        result, verdict = self.invoke(self.final_narrative())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(verdict['released'])
        record = self.final_narrative()
        record['checks'][0] = {'control': 'writing', 'verdict': 'not_applicable'}
        result, verdict = self.invoke(record)
        self.assertFalse(verdict['released'])
        self.assertIn('prose-check-missing', {f['code'] for f in verdict['findings']})
        record['checks'][0] = {'control': 'writing', 'verdict': 'blocked', 'citation': 'engine unreachable'}
        record['release'] = {'released': False}
        result, verdict = self.invoke(record)
        self.assertFalse(verdict['released'])
        self.assertNotIn('prose-check-missing', {f['code'] for f in verdict['findings']})

    def test_nested_quality_runtime_releases_a_final_narrative(self):
        self.package = self.base / 'map-journey'
        assemble(ROOT, 'map-journey', self.package, [])
        gate = self.package / '_runtime/review-deliverable/scripts/quality_gate.py'
        record_path = self.base / 'nested-record.json'
        record_path.write_text(json.dumps(self.final_narrative()))
        result = subprocess.run([sys.executable, str(gate), str(record_path), '--json'],
                                capture_output=True, text=True, cwd=self.base)
        self.assertNotIn('Traceback', result.stderr)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)['released'])

if __name__ == '__main__':
    unittest.main()
