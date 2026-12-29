#!/usr/bin/env python3
"""Build the owner's Claude Code and Codex instruction files from one source.

    writing_system.py instructions [--rules-dir DIR] [--source FILE] [--install] [--home DIR] [--json]

The source is instructions.md beside the rules folder. Text between
<!-- only: claude-code --> and <!-- /only --> goes to Claude Code alone, and
<!-- only: codex --> to Codex alone. Each host gets one block between
<!-- MEGAN-AI-CONTEXT:BEGIN --> and <!-- MEGAN-AI-CONTEXT:END -->, with a stamp
naming the sha256 of the source.

Without --install the command reports whether ~/.claude/CLAUDE.md and
~/.codex/AGENTS.md match the source. With --install it replaces that block in
each home file, or the older <!-- MEGAN-OS:BEGIN --> block when the new one is
absent, keeps every line outside it and saves the previous file in
~/.agents/writing/backups.

Standard library only.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
from pathlib import Path

INSTRUCTION_HOSTS = {'claude-code': '.claude/CLAUDE.md', 'codex': '.codex/AGENTS.md'}
BLOCK = 'MEGAN-AI-CONTEXT'
LEGACY_BLOCKS = ('MEGAN-OS',)
ONLY = re.compile(r'<!-- only: ([a-z-]+) -->(.*?)<!-- /only -->', re.S)
STAMP = re.compile(r'sources sha256 ([0-9a-f]{12})')
INSTRUCTION_STAMP = re.compile(r'^<!-- Built by writing_system\.py.*?-->\n', re.M)


def rules_home(arg):
    if arg:
        return Path(arg).expanduser()
    if os.environ.get('WRITING_HOME'):
        return Path(os.environ['WRITING_HOME']).expanduser()
    pointer = Path(os.environ.get('WRITING_POINTER') or Path.home() / '.agents' / 'writing' / 'home')
    if pointer.is_file():
        return Path(pointer.read_text(encoding='utf-8').strip()).expanduser()
    sys.exit('no rules folder: pass --rules-dir or --source, or set WRITING_HOME')


def source_sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def stamp(digest, source):
    return (f'Built by writing_system.py on {dt.date.today().isoformat()} from {source.name}; '
            f'sources sha256 {digest}. Edit the source and build again; never edit this copy by hand.')


def render_instructions(text, host):
    """The source text as one host reads it: its own only-blocks kept, the other host's removed."""
    if host not in INSTRUCTION_HOSTS:
        raise ValueError(f'unknown host {host}')
    unknown = {m.group(1) for m in ONLY.finditer(text)} - set(INSTRUCTION_HOSTS)
    if unknown:
        raise ValueError('only-blocks name unknown hosts: ' + ', '.join(sorted(unknown)))
    return ONLY.sub(lambda m: m.group(2) if m.group(1) == host else '', text).strip('\n') + '\n'


def instruction_block(body, digest, source):
    return (f'<!-- {BLOCK}:BEGIN -->\n<!-- {stamp(digest, source)} -->\n'
            + body.rstrip('\n') + f'\n<!-- {BLOCK}:END -->\n')


def block_span(text, name):
    begin, end = f'<!-- {name}:BEGIN -->', f'<!-- {name}:END -->'
    if text.count(begin) != 1 or text.count(end) != 1:
        return None
    start, stop = text.index(begin), text.index(end) + len(end)
    if stop < start:
        return None
    if text[stop:stop + 1] == '\n':
        stop += 1
    return start, stop


def merged_home_file(existing, block):
    """The home file with its instruction block replaced, or the block put first when it has none."""
    for name in (BLOCK, *LEGACY_BLOCKS):
        span = block_span(existing, name)
        if span:
            text = existing[:span[0]] + block + existing[span[1]:]
            for legacy in LEGACY_BLOCKS:   # one block only: drop an older one left beside the new block
                other = block_span(text, legacy) if legacy != name else None
                if other:
                    text = text[:other[0]] + text[other[1]:]
            return text
    return block + ('\n' + existing if existing.strip() else '')


def strip_block(text):
    """The body of an installed instruction block, without markers and stamp."""
    for name in (BLOCK, *LEGACY_BLOCKS):
        span = block_span(text, name)
        if span:
            inner = text[span[0]:span[1]]
            inner = inner.split('-->', 1)[1].rsplit(f'<!-- {name}:END -->', 1)[0]
            return INSTRUCTION_STAMP.sub('', inner.lstrip('\n'), count=1).strip('\n') + '\n'
    return None


def wanted_file(existing, body, digest, source):
    current = block_span(existing, BLOCK)
    found = STAMP.search(existing[current[0]:current[1]]) if current else None
    if found and found.group(1) == digest and strip_block(existing) == body:
        return existing   # same source and body; only the build date would change
    return merged_home_file(existing, instruction_block(body, digest, source))


def install(target, wanted, existing, backups, host):
    backups.mkdir(parents=True, exist_ok=True)
    backup = backups / f'{host}-{dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")}.md'
    if target.is_file():
        backup.write_bytes(target.read_bytes())
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + '.writing-tmp')
    tmp.write_text(wanted, encoding='utf-8')
    if target.is_file():
        os.chmod(tmp, target.stat().st_mode & 0o777)
    tmp.replace(target)
    # Keep the last two recovery points per host after a successful replacement.
    saved = sorted(p for p in backups.glob(f'{host}-*.md')
                   if re.fullmatch(rf'{re.escape(host)}-[0-9]{{8}}T[0-9]{{6}}Z\.md', p.name)
                   and p.is_file() and not p.is_symlink())
    for prior in saved[:-2]:
        prior.unlink(missing_ok=True)
    return str(backup) if existing else None


def instructions(args):
    source = Path(args.source).expanduser() if args.source else rules_home(args.rules_dir).parent / 'instructions.md'
    if not source.is_file():
        sys.exit(f'{source} does not exist')
    target_home = Path(args.home).expanduser() if args.home else Path.home()
    agent = Path(os.environ['WRITING_AGENT_HOME']) if os.environ.get('WRITING_AGENT_HOME') else target_home / '.agents' / 'writing'
    text, digest = source.read_text(encoding='utf-8'), source_sha(source)
    report = {'source': str(source), 'hosts': {}, 'installed': bool(args.install)}
    for host, home_rel in INSTRUCTION_HOSTS.items():
        target = target_home / home_rel
        existing = target.read_text(encoding='utf-8') if target.is_file() else ''
        wanted = wanted_file(existing, render_instructions(text, host), digest, source)
        row = {'home_file': str(target), 'matches': existing == wanted}
        if args.install and existing != wanted:
            row.update(matches=True, backup=install(target, wanted, existing, agent / 'backups', host))
        report['hosts'][host] = row
    report['ok'] = all(r['matches'] for r in report['hosts'].values())
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        for host, row in report['hosts'].items():
            state = 'installed' if 'backup' in row else ('matches' if row['matches'] else 'differs; run with --install')
            print(f'{host}: {row["home_file"]} {state}')
    return 0 if report['ok'] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('instructions')
    p.add_argument('--rules-dir')
    p.add_argument('--source', help='the instruction source; default instructions.md beside the rules folder')
    p.add_argument('--install', action='store_true', help='write the home files, keeping a backup')
    p.add_argument('--home', help='home folder for the installed files; default the current user')
    p.add_argument('--json', action='store_true')
    args = ap.parse_args(argv)
    try:
        return instructions(args)
    except ValueError as exc:
        sys.exit(str(exc))


if __name__ == '__main__':
    sys.exit(main())
