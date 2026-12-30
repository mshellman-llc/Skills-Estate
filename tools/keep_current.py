#!/usr/bin/env python3
"""Keep this computer's Skills Estate tools on the version published on GitHub main.

    keep_current.py run      [--source DIR] [--state FILE] [--dry]
    keep_current.py install  [--interval SECONDS] [--source DIR] [--state FILE]
    keep_current.py status   [--state FILE]

run refreshes a shallow clone of main that this tool owns (default ~/.agents/estate-main)
and brings installed tools up to that version, touching only what lags:

- the Skills Estate plugins installed in Claude Code, with `claude plugin update`
- the Skills Estate plugins installed in Codex, with `codex plugin marketplace upgrade`
- existing standalone Codex skills through the verified release updater

The standalone updater uses uv with Python 3.12 and the checked-in test dependencies.
It writes what it found and did to ~/.agents/estate/keep-current.json and exits 1
when anything is still behind or a step failed. Only changes and failures go to the log.
--dry refreshes the source clone and prints the full report without installing or replacing state.

install writes a LaunchAgent that runs `run` from the clone at login and every hour, so the
job itself stays on main. Claude Code and Codex apply an updated plugin when a session restarts.
Never edit the clone; it is reset to main on every run.

Standard library only.
"""
import argparse
import datetime as dt
from functools import lru_cache
import json
import tempfile
import os
import plistlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

REMOTE = 'https://github.com/mshellman-llc/Skills-Estate.git'
MARKETPLACE = 'skills-estate'
LABEL = 'com.mshellman.estate-keep-current'
HOME = Path.home()
DEFAULT_SOURCE = HOME / '.agents' / 'estate-main'
DEFAULT_STATE = HOME / '.agents' / 'estate' / 'keep-current.json'
PATH_DIRS = [str(HOME / '.local' / 'bin'), '/opt/homebrew/bin', '/usr/local/bin', '/usr/bin', '/bin']


def sh(args, cwd=None, timeout=600):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, '', str(exc)
    return r.returncode, (r.stdout or '').strip(), (r.stderr or '').strip()


def refresh_source(source):
    """Clone or reset the owned clone to main. Returns (commit, plugin version)."""
    if not (source / '.git').is_dir():
        source.parent.mkdir(parents=True, exist_ok=True)
        code, _, err = sh(['git', 'clone', '-q', '--depth', '1', '--branch', 'main', REMOTE, str(source)])
        if code:
            raise RuntimeError('git clone failed: ' + err)
    else:
        for step in (['git', 'fetch', '-q', '--depth', '1', 'origin', 'main'],
                     ['git', 'reset', '-q', '--hard', 'FETCH_HEAD']):
            code, _, err = sh(step, cwd=source)
            if code:
                raise RuntimeError(' '.join(step[:2]) + ' failed: ' + err)
    _, commit, _ = sh(['git', 'rev-parse', 'HEAD'], cwd=source)
    version = json.loads((source / 'config' / 'plugin-bundles.json').read_text(encoding='utf-8'))['version']
    return commit, version


def claude_plugins(text):
    """Skills Estate plugins in `claude plugin list --json`, as (id, version, scope)."""
    try:
        items = json.loads(text)
    except ValueError:
        return []
    return [(i['id'], i.get('version'), i.get('scope') or 'user') for i in items
            if isinstance(i, dict) and str(i.get('id', '')).endswith('@' + MARKETPLACE)]


def codex_plugins(text):
    """Installed Skills Estate plugins in `codex plugin list`, as (id, version)."""
    out = []
    for line in text.splitlines():
        m = re.match(r'^(\S+@' + re.escape(MARKETPLACE) + r')\s+installed\b[^0-9]*?(\d+\.\d+\.\d+)', line)
        if m:
            out.append((m.group(1), m.group(2)))
    return out


def published(source, plugin_id):
    """Version of a plugin as published in the clone. The publish workflow writes it a few
    minutes after a merge, so it can trail config/plugin-bundles.json for that long."""
    name = plugin_id.split('@')[0]
    for rel in ('.claude-plugin/plugin.json', 'plugin.json'):
        try:
            return json.loads((source / 'plugins' / name / rel).read_text(encoding='utf-8'))['version']
        except (OSError, ValueError, KeyError):
            continue
    return None


def lagging(found, version):
    """Plugins whose installed version differs from the target. version is one string, or a
    function from plugin id to the published version (None means not published; skipped)."""
    target = version if callable(version) else (lambda _id: version)
    return [p for p in found if (wanted := target(p[0])) is not None and p[1] != wanted]


def tool(name):
    return shutil.which(name, path=os.pathsep.join(PATH_DIRS + [os.environ.get('PATH', '')]))


def inventory(command, parser, report, previous=None):
    code, out, err = sh(command)
    try:
        if code or not out:
            raise ValueError(err or 'empty response')
        if parser is claude_plugins and not isinstance(json.loads(out), list):
            raise ValueError('expected a plugin list')
        found = parser(out)
        if parser is codex_plugins and not found and 'Marketplace' not in out:
            raise ValueError('unexpected plugin list')
        if previous and set(previous) - {row[0] for row in found}:
            raise ValueError('updated plugins missing from verification')
        return found
    except ValueError as exc:
        report['errors'].append(f'{Path(command[0]).name} plugin list failed: {exc}')
        return None


def keep_claude(version, report, dry):
    claude = tool('claude')
    if not claude:
        report['claude_code'] = {'missing': True}
        return
    found = inventory([claude, 'plugin', 'list', '--json'], claude_plugins, report)
    if found is None:
        return
    entry = report['claude_code'] = {'before': {p: v for p, v, _ in found}}
    lag = lagging(found, version)
    if lag and not dry:
        code, _, err = sh([claude, 'plugin', 'marketplace', 'update', MARKETPLACE])
        if code:
            report['errors'].append('claude marketplace update: ' + err)
        for pid, _, scope in lag:
            code, out, err = sh([claude, 'plugin', 'update', pid, '-s', scope, '--json'], timeout=300)
            if code:
                report['errors'].append(f'claude plugin update {pid}: {err or out}')
        found = inventory([claude, 'plugin', 'list', '--json'], claude_plugins, report, entry['before'])
        if found is None:
            return
        before = entry['before']
        report['actions'] += [f'Claude Code: {p} {before.get(p)} to {v}' for p, v, _ in found if before.get(p) != v]
    entry['after'] = {p: v for p, v, _ in found}
    entry['behind'] = [p for p, _, _ in lagging(found, version)]


def keep_codex(version, report, dry):
    codex = tool('codex')
    if not codex:
        report['codex'] = {'missing': True}
        return
    # An unscoped list also waits on unrelated remote marketplaces.
    listing = [codex, 'plugin', 'list', '--marketplace', MARKETPLACE]
    found = inventory(listing, codex_plugins, report)
    if found is None:
        return
    entry = report['codex'] = {'before': dict(found)}
    if lagging(found, version) and not dry:
        for _ in range(2):  # Codex's own clone gives up after 30 seconds; one retry covers a slow fetch
            code, out, err = sh([codex, 'plugin', 'marketplace', 'upgrade', MARKETPLACE], timeout=300)
            if not code:
                break
        if code:
            report['errors'].append('codex marketplace upgrade: ' + (err or out))
        else:
            report['actions'].append('Codex: upgraded the skills-estate marketplace')
        found = inventory(listing, codex_plugins, report, entry['before'])
        if found is None:
            return
    entry['after'] = dict(found)
    entry['behind'] = [p for p, _ in lagging(found, version)]


def managed_revision(active):
    release = json.loads(active.read_text(encoding='utf-8'))['release_id']
    if not re.fullmatch('[a-f0-9]{64}', release):
        raise ValueError('Invalid managed release ID')
    receipt = HOME / '.local/share/skills-estate/releases' / release / 'release.json'
    return json.loads(receipt.read_text(encoding='utf-8'))['provenance']['source_commit']


def keep_managed(source, commit, report, dry):
    """Refresh an existing managed installation without touching the authoring checkout."""
    active = HOME / '.local/state/skills-estate/active.json'
    if not active.exists():
        return
    entry = report['managed'] = {'behind': True}
    try:
        before = managed_revision(active)
        entry.update(before=before, after=before, behind=before != commit)
        if dry or before == commit:
            return
        repo = (HOME / '.config/skills-estate/repository').resolve(strict=True)
        uv = tool('uv')
        if not uv:
            raise ValueError('The managed updater needs uv')
        code, _, _ = sh([uv, 'run', '--no-project', '--python', '3.12',
                         '--with-requirements', 'requirements-test.txt', 'python',
                         'tools/estate.py', 'update', '--repository', str(repo)], cwd=source, timeout=1800)
        after = managed_revision(active)
        entry.update(after=after, behind=after != commit)
        if code or after != commit:
            report['errors'].append('Check the latest managed update receipt under ~/.local/state/skills-estate.')
        else:
            report['actions'].append(f'Codex standalone skills updated to {after[:12]}')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        report['errors'].append(f'Managed Codex skills could not update. {exc}')


def write_state(state, report):
    state.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=state.parent, delete=False, encoding='utf-8') as tmp:
        json.dump(report, tmp, indent=1)
        tmp.write('\n')
    os.replace(tmp.name, state)


def run_once(source, state, dry=False):
    report = {'checked_at': dt.datetime.now().astimezone().isoformat(timespec='seconds'),
              'dry': dry, 'actions': [], 'errors': []}
    try:
        commit, version = refresh_source(source)
    except (RuntimeError, OSError, ValueError, KeyError) as exc:
        report['errors'].append(str(exc))
        report['current'] = False
    else:
        @lru_cache(maxsize=None)
        def target(plugin_id):
            return published(source, plugin_id)

        deployed = target('estate-writing@' + MARKETPLACE)
        report.update(main_commit=commit, main_version=version, published_version=deployed)
        keep_claude(target, report, dry)
        keep_codex(target, report, dry)
        if deployed == version:
            keep_managed(source, commit, report, dry)
        else:
            report['waiting_for_publication'] = True
        report['current'] = (not report['errors'] and deployed == version
                             and not any(report.get(host, {}).get('behind')
                                         for host in ('managed', 'claude_code', 'codex')))
    if dry:
        print(json.dumps(report, indent=1))
    else:
        write_state(state, report)
        if report['actions'] or not report['current']:
            print(json.dumps({key: report.get(key) for key in
                              ('checked_at', 'main_version', 'current', 'actions', 'errors', 'waiting_for_publication')}))
    return 0 if report['current'] else 1


def install(interval, source, state):
    refresh_source(source)
    logs = state.parent
    logs.mkdir(parents=True, exist_ok=True)
    agent = {
        'Label': LABEL,
        'ProgramArguments': ['/usr/bin/python3', str(source / 'tools' / 'keep_current.py'), 'run',
                             '--source', str(source), '--state', str(state)],
        'EnvironmentVariables': {'PATH': os.pathsep.join(PATH_DIRS), 'HOME': str(HOME)},
        'RunAtLoad': True,
        'StartInterval': interval,
        'StandardOutPath': str(logs / 'keep-current.out'),
        'StandardErrorPath': str(logs / 'keep-current.err'),
    }
    plist = HOME / 'Library' / 'LaunchAgents' / f'{LABEL}.plist'
    plist.parent.mkdir(parents=True, exist_ok=True)
    plist.write_bytes(plistlib.dumps(agent))
    domain = f'gui/{os.getuid()}'
    sh(['launchctl', 'bootout', domain, str(plist)])
    code, _, err = sh(['launchctl', 'bootstrap', domain, str(plist)])
    if code:
        raise SystemExit('launchctl bootstrap failed: ' + err)
    print(json.dumps({'installed': str(plist), 'runs_every_seconds': interval, 'runs': str(source)}, indent=1))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('run', 'install', 'status'):
        p = sub.add_parser(name)
        p.add_argument('--state', type=Path, default=DEFAULT_STATE)
        if name != 'status':
            p.add_argument('--source', type=Path, default=DEFAULT_SOURCE)
        if name == 'run':
            p.add_argument('--dry', action='store_true')
        if name == 'install':
            p.add_argument('--interval', type=int, default=3600)
    args = ap.parse_args(argv)
    if args.cmd == 'run':
        return run_once(args.source.expanduser(), args.state.expanduser(), args.dry)
    if args.cmd == 'install':
        return install(args.interval, args.source.expanduser(), args.state.expanduser())
    if not args.state.is_file():
        print('no run recorded yet')
        return 1
    print(args.state.read_text(encoding='utf-8'), end='')
    return 0 if json.loads(args.state.read_text(encoding='utf-8')).get('current') else 1


if __name__ == '__main__':
    sys.exit(main())
