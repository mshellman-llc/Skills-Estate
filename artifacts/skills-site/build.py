#!/usr/bin/env python3
"""Build the Skills Estate map page from a Skills-Estate checkout and the LiveLaughCode design system files.

Usage: python3 build.py [--repo PATH] [--llc DIR] [--target estate] [--out index.html]

--repo    a Skills-Estate checkout (default: the checkout this file sits in)
--llc     a folder holding tokens.css, bundle.css, meridian.css, bundle.js, the Instrument Sans
          font files and react.production.min.js / react-dom.production.min.js (React 18 UMD).
          Engrace-ItalicVF.woff2 is used when present; without it the wordmark falls back to a
          local Engrace install. Default: vendor/ beside this file.
--target  apply config/skills-publication.json for that website (estate or portfolio).
          Without it every skill, workflow and plugin in the catalog is shown.
--app     the page script (default: app.js beside this file)
"""
import argparse, base64, datetime, json, os, re, subprocess, sys
from html import escape as html_escape

ap = argparse.ArgumentParser()
HERE = os.path.dirname(os.path.abspath(__file__))
ap.add_argument('--repo', default=os.path.normpath(os.path.join(HERE, '..', '..')))
ap.add_argument('--llc', default=os.path.join(HERE, 'vendor'))
ap.add_argument('--target', choices=['estate', 'portfolio'])
ap.add_argument('--downloads-base', default='', help='hosted public SKILL.md download directory')
ap.add_argument('--app', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'app.js'))
ap.add_argument('--out', default=os.path.join(HERE, 'index.html'))
ap.add_argument('--page-url', default='', help='address the Copy link button uses; empty means the address the page is served from')
a = ap.parse_args()

R = a.repo
idx = json.load(open(os.path.join(R, 'artifacts/skills-map/index.json')))
wfs = json.load(open(os.path.join(R, 'artifacts/skills-map/workflows.json')))

def git(*args):
    try:
        return subprocess.check_output(['git', '-C', R] + list(args), text=True).strip()
    except Exception:
        return ''

head = git('rev-parse', 'HEAD') or idx.get('baseCommit', '')
head_date = git('log', '-1', '--format=%cI') or idx.get('generatedAt', '')

# Fail loudly when the catalog no longer matches the skills folder on main.
skills_dir = os.path.join(R, 'skills')
on_disk = {d for d in os.listdir(skills_dir) if os.path.exists(os.path.join(skills_dir, d, 'SKILL.md'))}
in_index = {s['id'] for s in idx['skills']}
drift = sorted(on_disk ^ in_index)

all_ids = {s['id'] for s in idx['skills']}
public_map = a.target == 'portfolio'
hidden = []
if a.target:
    # Show only what the owner published for this website; excluded records never enter the page.
    sys.path.insert(0, os.path.join(R, 'artifacts', 'skills-map'))
    import publication
    proj, omitted = publication.project(idx, publication.load(os.path.join(R, 'config', 'skills-publication.json')), a.target, wfs)
    hidden = sorted(in_index - {s['id'] for s in proj['skills']})
    idx = dict(idx, skills=proj['skills'], pluginInventory=[{'id': p['id'], 'description': p['description']} for p in proj['plugins']])
    wfs = proj['workflows']

fams = idx['families']
ids = {s['id'] for s in idx['skills']}

KIND = {'task': 'Task package', 'mode': 'Task mode', 'support': 'Supporting module'}
CONNECTOR_NAMES = {'claude-docs': 'Claude Docs', 'google-drive': 'Google Drive', 'github': 'GitHub', 'salesforce': 'Salesforce', 'jira': 'Jira',
                   'slack': 'Slack', 'gmail': 'Gmail', 'granola': 'Granola', 'linear': 'Linear', 'notion': 'Notion',
                   'asana': 'Asana', 'google-sheets': 'Google Sheets', 'google-calendar': 'Google Calendar',
                   'figma': 'Figma', 'supabase': 'Supabase', 'railway': 'Railway', 'confluence': 'Confluence'}

def cname(c):
    if c in ids:
        return {'skill': c}
    if c in all_ids:
        return None
    return {'text': CONNECTOR_NAMES.get(c, c.replace('-', ' ').capitalize())}

def clean(t):
    return re.sub(r'\s+', ' ', (t or '')).strip()

skills = []
for s in idx['skills']:
    g, p, role = s['guide'], s['profile'], s['catalogRole']
    prep = g.get('preparation') or {}
    conn = p.get('connectors') or {}
    modes_of = [m['task'] for m in role.get('modes', []) if m.get('task')]
    mode_names = [m['mode'] for m in role.get('modes', []) if m.get('mode')]
    rec = {
        'id': s['id'], 'title': s['title'], 'family': fams[s['family']]['id'],
        'kind': role['kind'],
        'plugin': (p.get('plugins') or [None])[0],
        'what': clean(g.get('what')), 'when': clean(g.get('when')), 'inputs': clean(g.get('inputs')),
        'outputs': clean(g.get('outputs')), 'example': clean(g.get('example')),
        'overview': clean(g.get('overview') or g.get('expect')),
        'where': clean(prep.get('where')), 'missing': clean(prep.get('missing')),
        'requires': clean(g.get('requires')), 'setup': '' if public_map else clean(p.get('setup')),
        'prepSkills': [x for x in (g.get('preparationSkills') or []) if isinstance(x, str) and x in ids],
        'needs': [item for c in conn.get('required', []) if (item := cname(c))],
        'optional': [item for c in conn.get('optional', []) if (item := cname(c))],
        'modeOf': [x for x in modes_of if x in ids], 'modeName': mode_names[0] if mode_names else '',
        'usedBy': [x for x in p.get('usedBy', []) if x in ids],
        'uses': sorted({x for x in (p.get('calls', []) + p.get('dependsOn', [])) if x in ids and x != s['id']}),
        'examples': 0 if public_map else len(s.get('examples') or []),
        'src': '' if public_map else 'https://github.com/mshellman-llc/Skills-Estate/blob/' + head + '/' + s['sourcePath'],
        'downloadUrl': a.downloads_base.rstrip('/') + '/' + s['id'] if public_map and a.downloads_base and s.get('downloadAllowed') and re.fullmatch(r'skills/[a-z0-9-]+/SKILL[.]md', s['sourcePath']) else '',
    }
    skills.append({k: v for k, v in rec.items() if v not in ('', [], None)})

# Modes a task offers, for the task's own panel.
by_id = {s['id']: s for s in skills}
for s in skills:
    for t in s.get('modeOf', []):
        by_id[t].setdefault('modes', []).append(s['id'])

workflows = []
for w in wfs:
    steps = [{'skill': st['skill'], 'why': clean(st.get('why'))} for st in w['steps'] if st['skill'] in ids]
    workflows.append({'id': w['id'], 'kind': w['audience'], 'title': w['title'], 'desc': clean(w.get('desc')),
                      'prompt': clean(w.get('prompt')), 'inputs': clean(w.get('inputs')), 'outcome': clean(w.get('outcome')),
                      'note': clean(w.get('note')), 'steps': steps})

plugins = []
for pl in idx['pluginInventory']:
    members = [s['id'] for s in skills if s.get('plugin') == pl['id']]
    plugins.append({'id': pl['id'], 'desc': clean(pl.get('description')), 'skills': members})

# The public page opens on six columns, one block per skill. suites.json says where each skill sits and which words find it.
here = os.path.dirname(os.path.abspath(a.app))
suites_file = json.load(open(os.path.join(here, 'suites.json')))


def suites_for_page():
    # A new skill lands in its family's column until someone files it, so the build never drops one.
    task_ids = [s['id'] for s in skills if s['kind'] == 'task']
    placed = [i for su in suites_file['suites'] for part in su['parts'] for i in part['skills']]
    if len(placed) != len(set(placed)):
        raise SystemExit('suites.json lists a skill twice: ' + ', '.join(sorted({i for i in placed if placed.count(i) > 1})))
    out = []
    for su in suites_file['suites']:
        parts = [{'title': p['title'], 'skills': [i for i in p['skills'] if i in task_ids]} for p in su['parts']]
        rest = [i for i in task_ids if i not in placed and by_id[i]['family'] in su['families']]
        if rest:
            parts.append({'title': 'More', 'skills': rest})
        out.append({**{k: su[k] for k in ('id', 'title', 'color', 'line', 'families', 'jobs')}, 'parts': [p for p in parts if p['skills']]})
    return out


def pairs_for_page():
    # Skills go together when a job runs one after the other, when one skill's instructions name the other, or when suites.json pairs them.
    task_ids = [s['id'] for s in skills if s['kind'] == 'task']
    shared, near = set(suites_file['shared']), {i: [] for i in task_ids}
    def pair(x, y):
        if x in near and y in near and x != y and not {x, y} & shared:
            near[x].append(y) if y not in near[x] else None
            near[y].append(x) if x not in near[y] else None
    for w in workflows:
        for one, two in zip(w['steps'], w['steps'][1:]):
            pair(one['skill'], two['skill'])
    for x, y in suites_file['pairs']:
        pair(x, y)
    for i in task_ids:
        text = open(os.path.join(R, 'skills', i, 'SKILL.md')).read()
        for j in task_ids:
            if '`' + j + '`' in text and j not in ('review-deliverable', 'writing', 'manage-consulting-knowledge', 'maintain-skills-estate'):
                pair(i, j)
    return {i: v[:3] for i, v in near.items()}


data = {
    'sourceCommit': head, 'publicMap': public_map, 'target': a.target or 'workspace',
    'commit': head[:7], 'commitUrl': '' if public_map else 'https://github.com/mshellman-llc/Skills-Estate/commit/' + head,
    'date': head_date[:10],
    'families': [{'id': f['id'], 'title': f['title'], 'desc': clean(f.get('description'))} for f in fams if not public_map or any(s['family'] == f['id'] for s in skills)],
    'skills': skills, 'workflows': workflows, 'plugins': plugins,
    'pageUrl': a.page_url,
    **({'suites': suites_for_page(), 'pairs': pairs_for_page(), 'search': {k: [i for i in v if i in ids] for k, v in suites_file['search'].items()}} if public_map else {}),
    'icons': json.load(open(os.path.join(os.path.dirname(os.path.abspath(a.app)), 'icons.json'))),
    'counts': {k: sum(1 for s in skills if s['kind'] == k) for k in KIND},
}

L = a.llc
def rd(n, mode='r'):
    with open(os.path.join(L, n), mode) as f:
        return f.read()

def font_uri(n):
    return 'data:font/woff2;base64,' + base64.b64encode(rd(n, 'rb')).decode()

tokens = rd('tokens.css')
for n in ['instrument-sans-latin-400-normal.woff2', 'instrument-sans-latin-500-normal.woff2',
          'instrument-sans-latin-600-normal.woff2', 'Engrace-ItalicVF.woff2']:
    path = os.path.join(L, n)
    tokens = tokens.replace('url("fonts/%s")' % n, 'url("%s")' % font_uri(n) if os.path.exists(path) else 'local("Engrace")')

def safe(js):
    return js.replace('</script', '<\\/script').replace('<!--', '\\x3C!--')

def safe_css(css):
    return css.replace('</style', '<\\/style')

payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/').replace('<!--', '<\\!--')

engrace = os.path.join(L, 'Engrace-ItalicVF.woff2')
meridian_css = safe_css(re.sub(r'@import url\([^)]*\);?', '', rd('meridian.css')))
bundle_css = safe_css(rd('bundle.css').replace('url("../fonts/Engrace-ItalicVF.woff2")', 'url("%s")' % font_uri('Engrace-ItalicVF.woff2') if os.path.exists(engrace) else 'local("Engrace")'))
page_css = safe_css(open(os.path.join(os.path.dirname(os.path.abspath(a.app)), 'page.css')).read())
scripts = ''.join('<script>%s</script>\n' % safe(t) for t in (rd('react.production.min.js'), rd('react-dom.production.min.js'), rd('bundle.js'), open(a.app).read()))
tokens_css = safe_css(tokens)

def plain_list():
    # Without JavaScript the page still lists every skill by column.
    if not public_map:
        return '<p>This page needs JavaScript to list the skills.</p>'
    e = html_escape
    return '<main class="sp-plain"><h1>Skills Estate</h1>' + ''.join(
        '<h2>%s</h2><p>%s</p><ul>%s</ul>' % (e(su['title']), e(su['line']), ''.join('<li><strong>%s</strong>: %s</li>' % (e(by_id[i]['title']), e(by_id[i]['what'])) for p in su['parts'] for i in p['skills']))
        for su in data['suites']) + '</main>'


html = f'''<!DOCTYPE html>
<html lang="en-US" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Skills Estate map</title>
<style>{tokens_css}</style>
<style>{meridian_css}</style>
<style>{bundle_css}</style>
<style>{page_css}</style>
</head>
<body>
<div id="root" class="mer-app"></div>
<noscript>{plain_list()}</noscript>
<script id="estate-data" type="application/json">{payload}</script>
{scripts}</body>
</html>
'''
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
open(a.out, 'w').write(html)
print(json.dumps({'out': a.out, 'bytes': len(html.encode()), 'commit': head[:7], 'skills': len(skills),
                  'workflows': len(workflows), 'plugins': len(plugins), 'counts': data['counts'], 'target': a.target, 'hidden': hidden, 'drift': drift}))
if drift:
    sys.exit('Catalog drift: index.json and skills/ disagree on ' + ', '.join(drift))
