import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import portable  # noqa: E402

NAME = 'manage-consulting-knowledge'


class KnowledgeHubBundleTests(unittest.TestCase):
    def test_manifest_declares_the_modules_its_workflow_requires(self):
        text = (ROOT / 'skills' / NAME / 'skill.yaml').read_text()
        self.assertIn('calls:\n- evidence-core\n- ingest-transcript', text)

    def test_runtime_closure_carries_evidence_core_and_ingest_transcript(self):
        closure = portable.runtime_closure(ROOT, NAME)
        self.assertIn('evidence-core', closure)
        self.assertIn('ingest-transcript', closure)

    def test_standalone_package_ships_the_ledger_gate(self):
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / 'package'
            portable.assemble(ROOT, NAME, destination, portable.runtime_closure(ROOT, NAME))
            self.assertTrue((destination / '_runtime/evidence-core/scripts/ledger_events.py').is_file())
            self.assertTrue((destination / '_runtime/ingest-transcript/WORKFLOW.md').is_file())


if __name__ == '__main__':
    unittest.main()
