"""Owner rules win over template formatting: the checks and skills a proof run tripped on.

Each test reproduces a fictional case from issues 129, 131, 132, 133, 135 and 136.
"""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BRAND_CHECK = ROOT / 'skills/brand-renderer/scripts/brand_check.py'

def brand_check(path):
    # Run outside the checkout so the packaged neutral profile applies.
    return subprocess.run([sys.executable, str(BRAND_CHECK), str(path)], capture_output=True, text=True,
                          cwd=path.parent, timeout=60)


def workbook(path, fill, font='Arial'):
    """A minimal two-cell workbook whose header cell uses one fill and font."""
    ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    styles = (f'<styleSheet xmlns="{ns}"><fonts count="2"><font><name val="Arial"/></font>'
              f'<font><b val="1"/><color rgb="FF111111"/><name val="{font}"/></font></fonts>'
              f'<fills count="3"><fill><patternFill/></fill><fill><patternFill patternType="gray125"/></fill>'
              f'<fill><patternFill patternType="solid"><fgColor rgb="FF{fill}"/></patternFill></fill></fills>'
              f'<borders count="1"><border/></borders><cellXfs count="2"><xf fontId="0" fillId="0" borderId="0"/>'
              f'<xf fontId="1" fillId="2" borderId="0"/></cellXfs>'
              f'<colors><indexedColors><rgbColor rgb="00FF0000"/></indexedColors></colors></styleSheet>')
    sheet = (f'<worksheet xmlns="{ns}"><sheetData><row r="1"><c r="A1" s="1" t="inlineStr"><is><t>Requirement</t></is></c>'
             f'</row><row r="2"><c r="A2" t="inlineStr"><is><t>Show pickup time</t></is></c></row></sheetData></worksheet>')
    with zipfile.ZipFile(path, 'w') as archive:
        archive.writestr('xl/styles.xml', styles)
        archive.writestr('xl/worksheets/sheet1.xml', sheet)
    return path


class BrandCheckOwnerRules(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='owner-brand-')
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def test_palette_shown_as_page_text_is_content(self):
        # Issue 132: a Northwind Tools explorer documents its draft palette in a table.
        page = self.base / 'palette.html'
        page.write_text('<!doctype html><html><head><style>body{color:#111111;background:#FFFFFF}</style></head>'
                        '<body><h1>Draft palette</h1><table><tr><th>Role</th><th>Value</th></tr>'
                        '<tr><td>Primary</td><td>#2A4B7C</td></tr></table><pre>--primary: #2A4B7C;</pre>'
                        '</body></html>')
        result = brand_check(page)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_styles_and_svg_paint_still_fail_off_palette(self):
        for body in ('<p style="color:#2A4B7C">Pickup</p>', '<svg><rect fill="#2A4B7C" width="4" height="4"/></svg>',
                     '<style>.x{color:#2A4B7C}</style><p>Pickup</p>'):
            with self.subTest(body=body):
                page = self.base / 'styled.html'
                page.write_text('<!doctype html><html><body>' + body + '</body></html>')
                result = brand_check(page)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn('OFF_PALETTE', result.stdout)

    def test_workbook_fills_and_fonts_are_checked(self):
        # Issue 135: a Crumb and Co requirements workbook with no confirmed brand.
        neutral = brand_check(workbook(self.base / 'requirements.xlsx', 'F5F5F5'))
        self.assertEqual(neutral.returncode, 0, neutral.stdout)
        self.assertNotIn('UNSUPPORTED', neutral.stdout)
        navy = brand_check(workbook(self.base / 'navy.xlsx', '1F4E79'))
        self.assertEqual(navy.returncode, 1, navy.stdout)
        self.assertIn('#1f4e79', navy.stdout)
        font = brand_check(workbook(self.base / 'font.xlsx', 'F5F5F5', font='Comic Sans MS'))
        self.assertEqual(font.returncode, 0, font.stdout)
        self.assertIn('OFFICE_FONT', font.stdout)


class SkillTextOwnerRules(unittest.TestCase):
    def read(self, relative):
        return (ROOT / relative).read_text(encoding='utf-8')

    def test_shared_workflow_lets_owner_rules_win(self):
        text = self.read('policies/workflow.md')
        self.assertIn("the owner's rules win", text)
        for form in ('a table for a monospace block', 'a separate record of sources',
                     'plain indentation for bold labels', 'quality record'):
            self.assertIn(form, text)

    def test_capture_requirements_follows_host_and_neutral_profile(self):
        # Issue 135: Claude Code has neither the question tool nor the Artifacts panel.
        skill = self.read('skills/capture-requirements/SKILL.md')
        self.assertNotIn('\U0001F4CE', skill)
        self.assertNotIn('**Business Need:**', skill)
        self.assertNotIn('Use `ask_user_input_v0`', skill)
        self.assertIn('plain text with numbered options', skill)
        self.assertIn('Claude Code', skill)
        self.assertNotIn('blue/white', skill)
        workbook_format = self.read('skills/capture-requirements/references/excel-workbook-format.md')
        self.assertNotIn('1F4E79', workbook_format)
        self.assertIn('neutral profile', workbook_format)

    def test_architecture_reference_accepts_table_schema_and_source_record(self):
        # Issue 136: Harbor Tide's owner bans monospace and keeps sources out of finished copy.
        templates = self.read('skills/write-architecture-reference/references/architecture-templates.md')
        checklist = templates.split('## Pre-ship checklist', 1)[1]
        self.assertIn('separate record of sources', checklist)
        self.assertIn('schema block or as a table', checklist)
        self.assertIn('| Table | Keys | Isolation key | Invariant |', templates)

    def test_explorer_review_runs_in_the_building_session(self):
        # The owner's rule: no reviewer agents unless the user asks for one.
        review = self.read('skills/build-interactive-explorer/references/deliverable-review.md')
        skill = self.read('skills/build-interactive-explorer/SKILL.md')
        for text in (review, skill):
            self.assertIn('only when the user asks for one', text)
            for retired in ('second reviewer', 'both reviewers', 'its own reviewer', 'gate pending'):
                self.assertNotIn(retired, text)
        section = review.split('## Record the review', 1)[1].split('\n## ', 1)[0]
        self.assertIn('compare its text with the controlling sources', section)


if __name__ == '__main__':
    unittest.main()
