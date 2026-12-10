#!/usr/bin/env python3
"""Collect one skill's guide record and recorded runs, and print the five-line plan for its guide page."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SECTIONS = (
    ('What goes in', ('inputs',)),
    ('What comes out', ('outputs',)),
    ('What the output shows', ('value',)),
    ('Use it on your work', ('example', 'requires', 'preparation')),
    ('Works with', ('preparationSkills',)),
)
EXAMPLE_LINE = 'What comes out'
RUN_ORDER = {'real-owned': 0, 'real-redacted': 1, 'fictional': 2}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def front_matter(text):
    match = re.match(r'---\n(.*?)\n---\n', text, re.S)
    fields = {}
    if match:
        for line in match.group(1).splitlines():
            key, sep, value = line.partition(':')
            if sep:
                fields[key.strip()] = value.strip()
    return fields


def has_value(record, key):
    value = record.get(key)
    if isinstance(value, dict):
        return any(bool(item) for item in value.values())
    return bool(value)


def collect(repo, skill):
    repo = Path(repo)
    entry = repo / 'skills' / skill / 'SKILL.md'
    if not entry.is_file():
        raise SystemExit(f'No skill file at {entry}')
    current = sha256(entry)
    guide_path = repo / 'config' / 'skill-guide.json'
    record = {}
    if guide_path.is_file():
        record = json.loads(guide_path.read_text(encoding='utf-8')).get('skills', {}).get(skill, {})
    runs = []
    for path in sorted((repo / 'showcase' / skill).glob('*.md')):
        fields = front_matter(path.read_text(encoding='utf-8'))
        runs.append({
            'path': str(path.relative_to(repo)),
            'title': fields.get('title', ''),
            'source': fields.get('source', 'unknown'),
            'date': fields.get('date', ''),
            'approvedBy': fields.get('approvedBy', ''),
            'current': fields.get('skillSha256') == current,
        })
    runs.sort(key=lambda run: (RUN_ORDER.get(run['source'], 3), run['path']))
    reviewed = record.get('reviewedEntrypointSha256')
    return {
        'skill': skill,
        'skill_sha256': current,
        'has_record': bool(record),
        'record_current': bool(record) and reviewed == current,
        'record': {key: value for key, value in record.items() if key != 'reviewedEntrypointSha256'},
        'runs': runs,
        'plan': plan(record, runs),
    }


def plan(record, runs):
    lines = []
    for number, (name, keys) in enumerate(SECTIONS, 1):
        found = [key for key in keys if has_value(record, key)]
        line = {'number': number, 'part': name, 'record_fields': found, 'note': ''}
        if name == EXAMPLE_LINE:
            line['note'] = example_note(runs)
        elif not found:
            line['note'] = 'no guide record field; read SKILL.md or ask the owner'
        lines.append(line)
    return lines


def example_note(runs):
    """Where the example comes from. The owner's own project work is looked for first, outside this script."""
    if not runs:
        return "no recorded run; look in the owner's project records, then ask"
    run = runs[0]
    note = f"{run['source']} run: {run['path']}"
    if run['source'] == 'fictional':
        note += " (a sample; look in the owner's project records first)"
    if not run['current']:
        note += ' (recorded on an older skill file)'
    return note


def render(result):
    out = [f"Guide page for {result['skill']}", '']
    if not result['has_record']:
        out += ['No guide record exists. Plan from SKILL.md alone.', '']
    elif not result['record_current']:
        out += ['The skill file changed after its guide record was reviewed. Check each field against SKILL.md.', '']
    for line in result['plan']:
        note = f"   {line['note']}" if line['note'] else ''
        out.append(f"{line['number']}. {line['part']:<22}{note}")
    out += ['', 'Reply "go", or change a line by number.']
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True, help='Checkout that holds skills/, config/ and showcase/')
    parser.add_argument('--skill', required=True, help='Skill identifier, the folder name under skills/')
    parser.add_argument('--json', action='store_true', help='Print the record, runs and plan as JSON')
    args = parser.parse_args(argv)
    result = collect(args.repo, args.skill)
    print(json.dumps(result, indent=2) if args.json else render(result))
    return 0


if __name__ == '__main__':
    sys.exit(main())
