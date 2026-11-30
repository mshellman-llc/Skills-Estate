#!/usr/bin/env python3
"""Self-test for guide_plan.py on a synthetic checkout."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guide_plan  # noqa: E402

COUNT = [0]


def build(root, with_record=True, stale=False, runs=()):
    skill = root / 'skills' / 'sort-receipts'
    skill.mkdir(parents=True)
    body = '---\nname: sort-receipts\ndescription: Sort receipts.\n---\n\nSort them.\n'
    (skill / 'SKILL.md').write_text(body, encoding='utf-8')
    digest = hashlib.sha256(body.encode()).hexdigest()
    if with_record:
        record = {'what': 'Sort receipts by month.', 'when': 'Month end.', 'inputs': 'Receipts.',
                  'outputs': 'A sorted folder.', 'example': 'Sort the March receipts.',
                  'overview': 'It reads and files.', 'expect': 'It stops on a duplicate.', 'value': 'Less hunting.',
                  'preparation': {'where': '', 'missing': ''}, 'preparationSkills': [],
                  'reviewedEntrypointSha256': '0' * 64 if stale else digest}
        (root / 'config').mkdir()
        (root / 'config' / 'skill-guide.json').write_text(
            json.dumps({'format': 1, 'skills': {'sort-receipts': record}}), encoding='utf-8')
    show = root / 'showcase' / 'sort-receipts'
    show.mkdir(parents=True)
    for name, source in runs:
        (show / f'{name}.md').write_text(
            f'---\nskill: sort-receipts\ntitle: {name}\nsource: {source}\ndate: 2026-01-05\n'
            f'skillSha256: {digest}\n---\n\n## Request\n\nSort.\n\n## Output\n\nDone.\n', encoding='utf-8')


def check(label, condition, failures):
    COUNT[0] += 1
    print(('ok   ' if condition else 'FAIL ') + label)
    if not condition:
        failures.append(label)


def main():
    failures = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / 'a'
        build(root, runs=(('b-sample', 'fictional'), ('a-real', 'real-owned')))
        result = guide_plan.collect(root, 'sort-receipts')
        lines = result['plan']
        check('plan has nine lines', len(lines) == 9, failures)
        check('every line starts as include', all(line['decision'] == 'include' for line in lines), failures)
        check('four sections always appear', [l['section'] for l in lines if l['always']] ==
              ['What the skill does', 'What it needs', 'Using the skill', 'What you receive'], failures)
        check('real run is chosen before a sample', lines[6]['note'].startswith('real-owned run'), failures)
        check('record is current', result['record_current'], failures)
        check('empty record field is raised as a question', 'ask the owner' in lines[8]['note'], failures)
        check('review hash is not echoed', 'reviewedEntrypointSha256' not in result['record'], failures)
        text = guide_plan.render(result)
        check('rendered plan ends with the reply line', text.endswith('change a line by number.'), failures)

        root = Path(tmp) / 'b'
        build(root, stale=True, runs=(('only', 'fictional'),))
        result = guide_plan.collect(root, 'sort-receipts')
        check('stale record is reported', 'changed after its guide record' in guide_plan.render(result), failures)
        check('sample run is labeled', 'a sample' in result['plan'][6]['note'], failures)

        root = Path(tmp) / 'c'
        build(root, with_record=False)
        result = guide_plan.collect(root, 'sort-receipts')
        check('missing record is reported', 'No guide record exists' in guide_plan.render(result), failures)
        check('missing run asks the owner', 'no recorded run' in result['plan'][6]['note'], failures)
        try:
            guide_plan.collect(root, 'absent-skill')
            check('unknown skill is refused', False, failures)
        except SystemExit:
            check('unknown skill is refused', True, failures)
    print(f'{COUNT[0] - len(failures)} of {COUNT[0]} checks passed')
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
