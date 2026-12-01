"""Observable candidate diagnostics and counterexamples across real input paths."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'tools/house-writing/scripts'
sys.path.insert(0, str(SCRIPTS))
from prose_check import check
from writing_check import authored_text

RULE = 'C24-formulaic-the-framing'


class FramingCandidateTests(unittest.TestCase):
    def candidates(self, text):
        return [f for f in check(text)[0] if f.rule == RULE]

    def test_prose_and_email(self):
        for text in [
            'The knot is that no one owns follow-up. The route is to assign an owner. The marker is a review date.',
            'The headline is that the review is complete. The lever is your approval of v3. The window is Friday.',
            'Our note says the promise is less waiting; the engine is routing.',
        ]:
            with self.subTest(text=text):
                findings = self.candidates(text)
                self.assertEqual(len(findings), 1)
                self.assertEqual(findings[0].severity, 'WARN')
                self.assertIn('review candidates', findings[0].message)

    def test_labels_names_headings_captions_and_unknown_vocabulary(self):
        for text in [
            '# The Bet\nPilot intake routing.\n# The Call\nDiscovery notes.',
            '**The Problem**\nMissing owner.\n**The Move:** Assign an owner.',
            'THE Workspace - shared files\nTHE Project - pilot',
            'The Spark: A request arrives.\nThe Relay: A coordinator assigns it.',
            'The Surveyor\nThe Cartographer\nThe Researcher',
            'The Origami\nThe Lantern\nThe Kaleidoscope',
            '| The Bet | Pilot |\n| The Call | Discovery |',
            '[The Bet](pilot.md)\n[The Call](notes.md)',
            '# The Bet\n' + 'Ordinary supporting content.\n' * 80 + '# The Call',
        ]:
            with self.subTest(text=text[:90]):
                self.assertEqual(len(self.candidates(text)), 1)

    def test_ordinary_grammar_specific_headings_names_and_identifiers(self):
        for text in [
            'The analyst checked the figures. The editor corrected the caption.',
            'The cat is black. The dog is brown. The bird is blue.',
            'The first trial used saline. The second trial used water.',
            'The time to listen is now. The time to act is now.',
            'The Witness speaks first. The Messenger answers.',
            'The Atlantic published an article about The Hague.',
            'The cost of delayed approvals\nThe role of intake routing',
            'The Bet\nThe Bet\nThe Bet',
            'The project owner approved v3; Priya has v2. Keep DEC-014.',
            'The v2\nThe v3\nThe DEC-014',
            '| The source says | The check grades form | The backlog is noise |',
            '“The Bet. The Call. The Win.”',
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.candidates(text), [])

    def test_ambiguous_titles_are_candidates_not_automatic_errors(self):
        # Identical labels can be intentional character names. Text alone cannot
        # establish authorial purpose. Preserve them and request contextual review.
        finding = self.candidates('The Witness\nThe Messenger\nThe Keeper')[0]
        self.assertEqual(finding.severity, 'WARN')
        self.assertIn('not a verdict', finding.message)
        self.assertIn('exact quotations', finding.message)

    def test_authored_quotes_and_code_wrappers_cannot_hide_a_pattern(self):
        for text in ['> The Bet\n> The Call', '```text\nThe Bet\nThe Call\n```',
                     '`The Bet`\n`The Call`', '"The Bet"\n"The Call"']:
            self.assertTrue(self.candidates(text))

    def test_wrapped_prose_nonbreaking_spaces_and_nested_markdown(self):
        for text in ['The knot\nis missing ownership. The route\u00a0is assigning an owner.',
                     '> ## The Bet\n> ## The Call',
                     '# The bottom\u00a0line\n# The big\tpicture',
                     'The big\npicture is routing. The bottom\u00a0line is approval.']:
            with self.subTest(text=text):
                self.assertTrue(self.candidates(text))

    def test_rich_text_headings_keep_their_label_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            html = root/'headings.html'
            html.write_text('<h2>The <em>Bet</em></h2><p>Pilot routing.</p>'
                            '<h2>The <strong>Call</strong></h2><p>Discovery notes.</p>')
            nav = root/'nav.html'
            nav.write_text('<nav><a>The <em>Bet</em></a><a>The <strong>Call</strong></a></nav>')
            paths = [html, nav]
            for suffix, member, unit in [('docx', 'word/document.xml', 'p'),
                                        ('pptx', 'ppt/slides/slide1.xml', 'p'),
                                        ('xlsx', 'xl/sharedStrings.xml', 'si')]:
                path = root/('headings.'+suffix)
                with zipfile.ZipFile(path, 'w') as archive:
                    archive.writestr(member, '<root>'+''.join(
                        f'<{unit}><r><t>The </t></r><r><t>{word}</t></r></{unit}>'
                        for word in ['Bet', 'Call'])+'</root>')
                paths.append(path)
            for path in paths:
                with self.subTest(path=path.name):
                    extracted = authored_text(path)
                    self.assertTrue(self.candidates(extracted))
                    # The dedicated C24 view must not change existing rules.
                    with_view = [f.as_dict() for f in check(extracted)[0] if f.rule != RULE]
                    del extracted.framing_text
                    without_view = [f.as_dict() for f in check(extracted)[0] if f.rule != RULE]
                    self.assertEqual(with_view, without_view)
            html.write_text('<p>The <em>analyst</em> checked the figures.</p>'
                            '<p>The <strong>editor</strong> corrected the caption.</p>')
            self.assertFalse(self.candidates(authored_text(html)))

    def test_structured_and_document_extraction(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            fixtures = {
                'labels.json': json.dumps({'cards': [{'title': 'The Bet'}, {'title': 'The Call'}]}),
                'page.html': '<nav><a>The Bet</a><a>The Call</a></nav>',
                'ui.js': 'const cards = ["The Bet", "The Call"];',
                'labels.csv': 'label\nThe Bet\nThe Call\n',
                'notes.py': 'labels = ["The Bet", "The Call"]',
            }
            for name, body in fixtures.items():
                path = root / name; path.write_text(body)
                with self.subTest(name=name):
                    self.assertTrue(self.candidates(authored_text(path)))
            for suffix, member in [('docx', 'word/document.xml'), ('pptx', 'ppt/slides/slide1.xml'),
                                   ('xlsx', 'xl/sharedStrings.xml')]:
                path = root / ('labels.' + suffix)
                with zipfile.ZipFile(path, 'w') as z:
                    z.writestr(member, '<root><t>The Bet</t><t>The Call</t></root>')
                self.assertTrue(self.candidates(authored_text(path)))

    def test_legacy_entrypoints_and_source_preservation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'labels.md'
            path.write_text('# The Bet\n# The Call\nKeep v2, v3 and DEC-014 exactly.\n')
            original = hashlib.sha256(path.read_bytes()).hexdigest()
            for script, args in [('writing_check.py', ['--json']), ('prose_check.py', ['--json'])]:
                run = subprocess.run([sys.executable, str(SCRIPTS/script), *args, str(path)],
                                     capture_output=True, text=True)
                self.assertEqual(run.returncode, 1, run.stderr)
                self.assertIn(RULE, run.stdout)
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), original)

if __name__ == '__main__':
    unittest.main()
