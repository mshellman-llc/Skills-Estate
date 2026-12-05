#!/usr/bin/env python3
"""Self-test for writing_system.py cost against temporary hook, Claude Code and Codex folders."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = HERE / 'writing_system.py'
IN_RANGE = time.mktime((2026, 11, 18, 12, 0, 0, 0, 0, -1))
OUT_OF_RANGE = time.mktime((2026, 11, 2, 12, 0, 0, 0, 0, -1))


def jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(r) + '\n' for r in rows))
    return path


def assistant(stamp, msg_id, usage, sidechain=False, tools=()):
    content = [{'type': 'tool_use', 'id': t, 'name': 'Agent', 'input': {}} for t in tools]
    return {'type': 'assistant', 'timestamp': stamp, 'isSidechain': sidechain,
            'message': {'id': msg_id, 'usage': usage, 'content': content}}


class CostTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.agent, self.claude, self.codex = root / 'agent', root / 'claude', root / 'codex'
        jsonl(self.agent / 'hits.jsonl', [
            {'d': '2026-11-17', 'src': 'reply', 'rule': 'list-bold-label'},
            {'d': '2026-11-17', 'src': 'reply', 'rule': 'list-bold-label'},
            {'d': '2026-11-18', 'src': 'file', 'rule': 'rigor-claim'},
            {'d': '2026-11-18', 'src': 'publish', 'rule': 'publish-without-review'},
            {'d': '2026-11-19', 'src': 'publish-unresolved', 'rule': 'publish-unresolved'},
            {'d': '2026-11-19', 'src': 'gate', 'rule': 'gate-unreviewed'},
            {'d': '2026-11-30', 'src': 'reply', 'rule': 'list-bold-label'},
        ])
        state = self.agent / 'state'
        state.mkdir()
        files = {
            'a.json': {'gate_blocks': {'/x/brief.md': 2, '/x/deck.md': 1}, 'released_unreviewed': ['/x/brief.md'],
                       'nags': {'/x/PROGRESS.md': 3}},
            'b.json': {'gate_blocks': {}, 'reply_blocks': 1},
            'c.json': {'gate_blocks': {}},
            'old.json': {'gate_blocks': {'/x/old.md': 2}},
            'keep-current.json': {'checked_at': 'x', 'current': True},
        }
        for name, data in files.items():
            path = state / name
            path.write_text(json.dumps(data))
            stamp = OUT_OF_RANGE if name == 'old.json' else IN_RANGE
            os.utime(path, (stamp, stamp))
        session = self.claude / 'proj' / 'main-session.jsonl'
        usage = {'input_tokens': 10, 'output_tokens': 100, 'cache_creation_input_tokens': 1000,
                 'cache_read_input_tokens': 10000}
        jsonl(session, [
            assistant('2026-11-18T10:00:00Z', 'm1', usage, tools=['t1']),
            assistant('2026-11-18T10:00:01Z', 'm1', usage),           # the same response, written twice
            assistant('2026-11-24T10:00:00Z', 'm2', usage),
            assistant('2026-12-01T10:00:00Z', 'm3', usage),           # after the range
        ])
        jsonl(self.claude / 'proj' / 'main-session' / 'subagents' / 'agent-1.jsonl', [
            assistant('2026-11-18T10:05:00Z', 's1', usage, sidechain=True)])
        (self.agent / 'review-policy.json').write_text(json.dumps({
            '/x/brief.md': {'audience': 'external', 'rounds': [{'round': 1}, {'round': 2}],
                            'writers': ['main-session'], 'reviewer_session': 'gone', 'launches': 1,
                            'resumes': 1, 'failed_starts': 1},
            '/x/undated.md': {'audience': 'external', 'rounds': [], 'writers': ['unknown'],
                              'reviewer_session': 'gone', 'launches': 1, 'resumes': 0}}))
        token = {'type': 'event_msg', 'timestamp': '2026-11-20T00:00:00Z',
                 'payload': {'type': 'token_count', 'info': {'last_token_usage': {
                     'input_tokens': 500, 'cached_input_tokens': 400, 'output_tokens': 50,
                     'reasoning_output_tokens': 20}}}}
        token['payload']['info']['total_token_usage'] = {'input_tokens': 500}
        second = json.loads(json.dumps(token))
        second['payload']['info']['total_token_usage'] = {'input_tokens': 1000}
        repeat = json.loads(json.dumps(second))   # Codex repeats the event when the running total has not moved
        jsonl(self.codex / '2026' / '11' / '20' / 'rollout.jsonl', [token, second, repeat])

    def tearDown(self):
        self.tmp.cleanup()

    def run_cost(self, *extra):
        env = dict(os.environ, WRITING_AGENT_HOME=str(self.agent), CLAUDE_PROJECTS_DIR=str(self.claude),
                   CODEX_SESSIONS_DIR=str(self.codex))
        done = subprocess.run([sys.executable, str(TOOL), 'cost', '--since', '2026-11-16', '--until', '2026-11-29',
                               *extra], capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_hits_count_only_the_range(self):
        hits = self.run_cost()['hits']
        self.assertEqual(hits['total'], 6)
        self.assertEqual(hits['by_source'], {'reply': 2, 'file': 1, 'publish': 1, 'publish-unresolved': 1, 'gate': 1})
        self.assertEqual(hits['top_rules'][0], {'rule': 'list-bold-label', 'count': 2})
        self.assertEqual(hits['publishes_denied'], {'without_review': 1, 'unresolved': 1})

    def test_gate_counts_active_sessions_holds_and_releases(self):
        gate = self.run_cost()['gate']
        self.assertEqual(gate['sessions_with_activity'], 2)
        self.assertEqual(gate['sessions_with_gate_hold'], 1)
        self.assertEqual(gate['gate_holds'], 3)
        self.assertEqual(gate['holds_per_file'], 1.5)
        self.assertEqual(gate['files_released_unreviewed'], 1)
        self.assertEqual(gate['file_nudges'], {'files': 1, 'sessions': 1})
        self.assertEqual(gate['sessions_with_reply_block'], 1)

    def test_reviewers_are_dated_by_their_writer_session(self):
        reviewers = self.run_cost()['reviewers']
        self.assertEqual((reviewers['artifacts'], reviewers['reviewer_launches'], reviewers['rounds_used'],
                          reviewers['failed_starts'], reviewers['follow_ups']), (1, 1, 2, 1, 1))
        self.assertIn('1 ledger entry had no date and was left out', reviewers['gaps'])

    def test_claude_tokens_by_week_with_subagent_share_and_launches(self):
        claude = self.run_cost()['claude']
        self.assertEqual(claude['responses'], 3)
        self.assertEqual(claude['agent_launches'], 1)
        weeks = {w['week']: w for w in claude['per_week']}
        self.assertEqual(sorted(weeks), ['2026-11-16', '2026-11-23'])
        self.assertEqual(weeks['2026-11-16']['main']['output'], 100)
        self.assertEqual(weeks['2026-11-16']['subagent']['cache_read'], 10000)
        self.assertEqual(claude['subagent_share'], round(1 / 3, 4))

    def test_codex_tokens_split_cached_input(self):
        codex = self.run_cost()['codex']
        self.assertEqual(codex['token_events'], 2)
        self.assertEqual(codex['repeated_events_skipped'], 1)
        self.assertEqual(codex['per_week'], [{'week': '2026-11-16', 'input_uncached': 200, 'cached_input': 800,
                                              'output': 100, 'reasoning': 40}])

    def test_out_writes_the_same_record(self):
        out = Path(self.tmp.name) / 'reports' / 'week.json'
        record = self.run_cost('--out', str(out))
        self.assertEqual(json.loads(out.read_text()), record)

    def test_bad_or_empty_dates_get_a_clean_error(self):
        for value in ('2026-13-01', ''):
            done = subprocess.run([sys.executable, str(TOOL), 'cost', '--since', value, '--until', '2026-11-29'],
                                  capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 1)
            self.assertIn('--since needs a date as YYYY-MM-DD', done.stderr)
            self.assertNotIn('Traceback', done.stderr)

    def test_out_dir_names_the_file_by_its_first_day(self):
        folder = Path(self.tmp.name) / 'weeks'
        self.run_cost('--out-dir', str(folder))
        self.assertTrue((folder / '2026-11-16-writing-cost-week.json').is_file())

    def test_weekly_agent_runs_cost_on_monday_morning(self):
        sys.path.insert(0, str(HERE))
        import install_local
        self.assertIn('writing_cost.py', install_local.FILES)
        body = install_local.install_cost(self.tmp.name, dry=True)['body']
        self.assertIn('<key>Weekday</key><integer>1</integer><key>Hour</key><integer>7</integer>', body)
        self.assertIn('<string>cost</string>', body)
        self.assertIn('<string>--out-dir</string>', body)

    def test_missing_folders_are_named_as_gaps(self):
        env = dict(os.environ, WRITING_AGENT_HOME=str(Path(self.tmp.name) / 'none'),
                   CLAUDE_PROJECTS_DIR=str(Path(self.tmp.name) / 'none'), CODEX_SESSIONS_DIR=str(Path(self.tmp.name) / 'none'))
        done = subprocess.run([sys.executable, str(TOOL), 'cost', '--since', '2026-11-16', '--until', '2026-11-29'],
                              capture_output=True, text=True, env=env, timeout=60)
        record = json.loads(done.stdout)
        for part in ('hits', 'gate', 'reviewers', 'claude', 'codex'):
            self.assertTrue(record[part]['gaps'], part)


if __name__ == '__main__':
    unittest.main()
