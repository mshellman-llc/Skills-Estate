#!/usr/bin/env python3
"""Pull a repository's GitHub issues with their blocking links, for the github-json adapter.

  python3 github_pull.py --repo OWNER/NAME --out issues.json [--state all]

It reads the issues through `gh api` (REST), skips pull requests, and adds
`blocked_by`, the numbers of the issues that block each one, from GitHub's
issue dependencies. `gh issue list --json` cannot return those links, so use
this pull when the critical path matters. It needs the GitHub CLI signed in
with read access to the repository, and makes one extra request per issue
that GitHub reports as blocked.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def gh(path, paginate=False):
    command = ['gh', 'api', path] + (['--paginate', '--slurp'] if paginate else [])
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode:
        sys.exit(f'gh api {path} failed: {result.stderr.strip()}')
    data = json.loads(result.stdout or 'null')
    if paginate and isinstance(data, list) and data and isinstance(data[0], list):
        data = [item for page in data for item in page]
    return data


def blocked_by(repo, issue, fetch=gh):
    summary = issue.get('issue_dependencies_summary')
    if isinstance(summary, dict) and not summary.get('total_blocked_by', summary.get('blocked_by')):
        return []
    found = fetch(f'repos/{repo}/issues/{issue["number"]}/dependencies/blocked_by') or []
    return sorted({other['number'] for other in found if isinstance(other, dict) and other.get('number')})


def pull(repo, state='all', fetch=gh):
    issues = fetch(f'repos/{repo}/issues?state={state}&per_page=100', paginate=True)
    out = []
    for issue in issues or []:
        if 'pull_request' in issue:
            continue
        issue = dict(issue, blocked_by=blocked_by(repo, issue, fetch))
        out.append(issue)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--repo', required=True, help='OWNER/NAME')
    parser.add_argument('--out', required=True, help='file to write the issue array to')
    parser.add_argument('--state', default='all', choices=('all', 'open', 'closed'))
    args = parser.parse_args()
    issues = pull(args.repo, args.state)
    Path(args.out).write_text(json.dumps(issues, indent=1) + '\n')
    links = sum(len(i['blocked_by']) for i in issues)
    print(f'{len(issues)} issues, {links} blocking links, written to {args.out}')


if __name__ == '__main__':
    main()
