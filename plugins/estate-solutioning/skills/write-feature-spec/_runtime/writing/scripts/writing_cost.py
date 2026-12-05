#!/usr/bin/env python3
"""Count what the writing system cost over a date range, from local files only.

    writing_system.py cost --since 2026-11-16 --until 2026-11-29

Prints one JSON record with five parts:

    hits       pattern hits in hits.jsonl by source (reply, file, publish, gate) and the top five rules
    gate       session state files touched in the range: sessions with a gate hold, holds per file,
               files released unreviewed, file nudges, and publishes denied (from hits.jsonl)
    reviewers  review-policy.json entries whose reviewer, writer or review folder dates fall in the range:
               reviewer launches, rounds used and failed starts
    claude     Claude Code transcripts under ~/.claude/projects, searched recursively so subagent
               transcripts in their own files count: input, output and cache tokens per week, the
               share spent by subagents, and Agent tool launches
    codex      Codex sessions under ~/.codex/sessions: tokens per week from token_count events, skipping
               an event that repeats the session's previous running total

Dates are inclusive. Transcript and file times are read in UTC; hits.jsonl keeps the hook's local date. Weeks start on Monday. WRITING_AGENT_HOME moves the hook's
files; CLAUDE_PROJECTS_DIR and CODEX_SESSIONS_DIR move the transcript folders. Each part names
what it could not read in its own "gaps" list. Standard library only.
"""
import collections
import datetime as dt
import glob
import json
import os
from pathlib import Path

AGENT_TOOLS = {'Agent', 'Task'}   # Claude Code's subagent launch tool, under its current and earlier name


def agent_home():
    return Path(os.environ.get('WRITING_AGENT_HOME') or Path.home() / '.agents' / 'writing').expanduser()


def claude_root():
    return Path(os.environ.get('CLAUDE_PROJECTS_DIR') or Path.home() / '.claude' / 'projects').expanduser()


def codex_root():
    return Path(os.environ.get('CODEX_SESSIONS_DIR') or Path.home() / '.codex' / 'sessions').expanduser()


def day(value):
    """The UTC date of an ISO timestamp, or None."""
    try:
        return dt.datetime.fromisoformat(str(value).replace('Z', '+00:00')).astimezone(dt.timezone.utc).date()
    except (TypeError, ValueError):
        return None


def mtime_day(path):
    try:
        return dt.datetime.fromtimestamp(Path(path).stat().st_mtime, dt.timezone.utc).date()
    except OSError:
        return None


def week_of(date):
    return (date - dt.timedelta(days=date.weekday())).isoformat()


def read_jsonl(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def hits_part(home, since, until):
    path = home / 'hits.jsonl'
    if not path.is_file():
        return {'gaps': [f'{path} is missing']}
    by_source, rules, denied = collections.Counter(), collections.Counter(), collections.Counter()
    for row in read_jsonl(path):
        d = str(row.get('d', ''))
        if not since.isoformat() <= d <= until.isoformat():
            continue
        src = row.get('src', 'unknown')
        by_source[src] += 1
        rules[row.get('rule', 'unknown')] += 1
        if src == 'publish' and row.get('rule') == 'publish-without-review':
            denied['without_review'] += 1
        if src == 'publish-unresolved':
            denied['unresolved'] += 1
    return {'total': sum(by_source.values()), 'by_source': dict(by_source.most_common()),
            'top_rules': [{'rule': r, 'count': n} for r, n in rules.most_common(5)],
            'publishes_denied': {'without_review': denied['without_review'], 'unresolved': denied['unresolved']},
            'gaps': []}


def gate_part(home, since, until):
    folder = home / 'state'
    if not folder.is_dir():
        return {'gaps': [f'{folder} is missing']}
    active = held = replies = nudge_sessions = unreadable = 0
    holds_per_file, released, nudged_files = collections.Counter(), set(), 0
    for path in sorted(folder.glob('*.json')):
        when = mtime_day(path)
        if when is None or not since <= when <= until:
            continue
        try:
            state = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            unreadable += 1
            continue
        if not isinstance(state, dict) or 'checked_at' in state:
            continue   # keep-current.json and other non-session state
        blocks = state.get('gate_blocks') or {}
        nags = state.get('nags') or {}
        if not (any(blocks.values()) or nags or state.get('reply_blocks') or state.get('released_unreviewed')):
            continue   # a session the hook saw with nothing to hold
        active += 1
        held += any(blocks.values())
        for name, count in blocks.items():
            holds_per_file[name] += int(count or 0)
        released.update(state.get('released_unreviewed') or [])
        replies += bool(state.get('reply_blocks'))
        if nags:
            nudge_sessions += 1
            nudged_files += len(nags)
    gaps = ['session state carries no dates; a session counts in the range its state file was last written']
    if unreadable:
        gaps.append(f'{unreadable} state file(s) could not be read')
    holds = sum(holds_per_file.values())
    return {'sessions_with_activity': active, 'sessions_with_gate_hold': held, 'gate_holds': holds,
            'files_held': len(holds_per_file),
            'holds_per_file': round(holds / len(holds_per_file), 2) if holds_per_file else 0,
            'files_released_unreviewed': len(released),
            'file_nudges': {'files': nudged_files, 'sessions': nudge_sessions},
            'sessions_with_reply_block': replies, 'gaps': gaps}


def session_days(root):
    """First transcript day of every Claude Code session, keyed by session ID (the transcript file stem)."""
    out = {}
    for path in root.rglob('*.jsonl'):
        if path.parent.name == 'subagents':
            continue
        first = mtime_day(path)
        try:
            with open(path, encoding='utf-8', errors='replace') as f:
                for line in f:
                    if '"timestamp"' in line:
                        first = day(json.loads(line).get('timestamp')) or first
                        break
        except (OSError, ValueError):
            pass
        out[path.stem] = first
    return out


def reviewers_part(home, since, until, days):
    path = home / 'review-policy.json'
    if not path.is_file():
        return {'gaps': [f'{path} is missing']}
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        return {'gaps': [f'{path} could not be read: {exc}']}
    counted = undated = launches = rounds = failed = resumes = external = 0
    for entry in data.values():
        if not isinstance(entry, dict):
            continue
        when = days.get(str(entry.get('reviewer_session')))
        if when is None:
            when = min((days[w] for w in entry.get('writers') or [] if days.get(w)), default=None)
        if when is None:
            stamps = [mtime_day(r.get('directory', '')) for r in entry.get('rounds', [])]
            when = min((s for s in stamps if s), default=None)
        if when is None:
            undated += 1
            continue
        if not since <= when <= until:
            continue
        counted += 1
        external += entry.get('audience') == 'external'
        launches += int(entry.get('launches') or 0)
        resumes += int(entry.get('resumes') or 0)
        failed += int(entry.get('failed_starts') or 0)
        rounds += len(entry.get('rounds') or [])
    gaps = ['the review ledger carries no dates; an entry is dated by its reviewer transcript, '
            'else by its writer transcript, else by its review folder']
    if undated:
        gaps.append(f'{undated} ledger entries had no date and were left out' if undated > 1
                    else '1 ledger entry had no date and was left out')
    return {'artifacts': counted, 'external': external, 'reviewer_launches': launches,
            'follow_ups': resumes, 'rounds_used': rounds, 'failed_starts': failed, 'gaps': gaps}


def empty_tokens():
    return {'input': 0, 'output': 0, 'cache_write': 0, 'cache_read': 0}


def claude_part(root, since, until):
    if not root.is_dir():
        return {'gaps': [f'{root} is missing']}
    start = dt.datetime.combine(since, dt.time(), dt.timezone.utc).timestamp()
    weeks = collections.defaultdict(lambda: {'main': empty_tokens(), 'subagent': empty_tokens()})
    seen, launches, files = set(), set(), 0
    for path in root.rglob('*.jsonl'):
        try:
            if path.stat().st_mtime < start:
                continue   # last written before the range opened
        except OSError:
            continue
        files += 1
        in_subagent_file = path.parent.name == 'subagents'
        for row in read_jsonl(path):
            if row.get('type') != 'assistant':
                continue
            when = day(row.get('timestamp'))
            if when is None or not since <= when <= until:
                continue
            message = row.get('message') or {}
            for block in message.get('content') or []:
                if isinstance(block, dict) and block.get('type') == 'tool_use' and block.get('name') in AGENT_TOOLS:
                    launches.add(block.get('id') or (path.name, row.get('uuid')))
            usage = message.get('usage')
            key = message.get('id') or row.get('requestId') or row.get('uuid')
            if not usage or key in seen:
                continue   # one API response is written as several rows that repeat its usage
            seen.add(key)
            side = 'subagent' if in_subagent_file or row.get('isSidechain') else 'main'
            bucket = weeks[week_of(when)][side]
            bucket['input'] += int(usage.get('input_tokens') or 0)
            bucket['output'] += int(usage.get('output_tokens') or 0)
            bucket['cache_write'] += int(usage.get('cache_creation_input_tokens') or 0)
            bucket['cache_read'] += int(usage.get('cache_read_input_tokens') or 0)
    per_week, totals = [], {'main': empty_tokens(), 'subagent': empty_tokens()}
    for week in sorted(weeks):
        row = {'week': week}
        for side in ('main', 'subagent'):
            row[side] = weeks[week][side]
            for k, v in weeks[week][side].items():
                totals[side][k] += v
        row['subagent_share'] = share(weeks[week])
        per_week.append(row)
    gaps = [] if per_week else ['no transcript activity in the range; older transcripts may have been removed']
    return {'transcripts_read': files, 'responses': len(seen), 'agent_launches': len(launches),
            'per_week': per_week, 'totals': totals, 'subagent_share': share(totals),
            'share_basis': 'all tokens: input, output, cache write and cache read', 'gaps': gaps}


def share(sides):
    total = {side: sum(sides[side].values()) for side in ('main', 'subagent')}
    whole = total['main'] + total['subagent']
    return round(total['subagent'] / whole, 4) if whole else 0


def codex_part(root, since, until):
    if not root.is_dir():
        return {'gaps': [f'{root} is missing']}
    weeks = collections.defaultdict(lambda: {'input_uncached': 0, 'cached_input': 0, 'output': 0, 'reasoning': 0})
    files = events = 0
    repeats = 0
    for path in sorted(root.rglob('*.jsonl')):
        files += 1
        previous = None
        for row in read_jsonl(path):
            payload = row.get('payload') or {}
            if row.get('type') != 'event_msg' or payload.get('type') != 'token_count':
                continue
            info = payload.get('info') or {}
            total, last = info.get('total_token_usage'), info.get('last_token_usage') or {}
            repeated = total is not None and total == previous
            previous = total if total is not None else previous
            when = day(row.get('timestamp'))
            if when is None or not last or not since <= when <= until:
                continue
            if repeated:
                repeats += 1
                continue   # Codex re-emits the last turn's usage when the session total has not moved
            events += 1
            bucket = weeks[week_of(when)]
            cached = int(last.get('cached_input_tokens') or 0)
            bucket['input_uncached'] += max(0, int(last.get('input_tokens') or 0) - cached)
            bucket['cached_input'] += cached
            bucket['output'] += int(last.get('output_tokens') or 0)
            bucket['reasoning'] += int(last.get('reasoning_output_tokens') or 0)
    per_week = [dict(week=w, **weeks[w]) for w in sorted(weeks)]
    gaps = ['Codex logs do not mark subagent turns, so no subagent share is reported',
            'Codex reasoning tokens are part of output and are shown for reference']
    if not events:
        gaps.append('no token_count events in the range')
    return {'sessions_read': files, 'token_events': events, 'repeated_events_skipped': repeats,
            'per_week': per_week, 'gaps': gaps}


def report(since, until):
    home = agent_home()
    root = claude_root()
    days = session_days(root) if root.is_dir() else {}
    return {'since': since.isoformat(), 'until': until.isoformat(), 'generated': dt.date.today().isoformat(),
            'agent_home': str(home),
            'hits': hits_part(home, since, until),
            'gate': gate_part(home, since, until),
            'reviewers': reviewers_part(home, since, until, days),
            'claude': claude_part(root, since, until),
            'codex': codex_part(codex_root(), since, until)}


def parse_day(flag, value):
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        raise SystemExit(f'{flag} needs a date as YYYY-MM-DD, not {value!r}')


def run(args):
    until = (parse_day('--until', args.until) if args.until is not None
             else dt.date.today() - dt.timedelta(days=1))
    since = parse_day('--since', args.since) if args.since is not None else until - dt.timedelta(days=6)
    if since > until:
        raise SystemExit('--since must not be after --until')
    record = report(since, until)
    text = json.dumps(record, indent=1)
    outs = [Path(args.out).expanduser()] if args.out else []
    if getattr(args, 'out_dir', None):
        outs.append(Path(args.out_dir).expanduser() / f'{since.isoformat()}-writing-cost-week.json')
    for out in outs:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + '\n', encoding='utf-8')
    print(text)
    return 0
