/* Skills Estate map. Every control and record below is a window.LLC component; page.css only lays them out. */
(function () {
  var D = JSON.parse(document.getElementById('estate-data').textContent);
  var L = window.LLC, R = window.React, h = R.createElement;
  var useState = R.useState, useEffect = R.useEffect, useMemo = R.useMemo, useRef = R.useRef;

  var SK = {}, WF = {}, PL = {}, FAM = {};
  D.skills.forEach(function (s) { SK[s.id] = s; });
  D.workflows.forEach(function (w) { WF[w.id] = w; });
  D.plugins.forEach(function (p) { PL[p.id] = p; });
  D.families.forEach(function (f) { FAM[f.id] = f; });
  var byTitle = {}; D.skills.forEach(function (s) { byTitle[s.title] = s.id; });
  var wfByTitle = {}; D.workflows.forEach(function (w) { wfByTitle[w.title] = w.id; });
  var famCount = {}; D.skills.forEach(function (s) { famCount[s.family] = (famCount[s.family] || 0) + 1; });
  var usedIn = {}; D.workflows.forEach(function (w) { w.steps.forEach(function (st) { (usedIn[st.skill] = usedIn[st.skill] || []).push(w.id); }); });

  var KINDS = [['all', 'Any'], ['task', 'Skill you ask for'], ['mode', 'Part of a larger skill'], ['support', 'Shared part']];
  var KIND_NAME = { task: 'Skill you ask for', mode: 'Part of a larger skill', support: 'Shared part' };
  var WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'];
  function word(n) { return WORDS[n] || String(n); }
  function plural(n, one, many) { return n + ' ' + (n === 1 ? one : many); }
  function cmd(s) { return !D.publicMap && s.plugin ? '/' + s.plugin + ':' + s.id : ''; }
  function kindText(s) {
    if (s.kind === 'mode' && s.modeOf && s.modeOf[0]) return 'Mode of ' + SK[s.modeOf[0]].title;
    return KIND_NAME[s.kind];
  }
  function longDate(iso) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso || ''); if (!m) return iso || '';
    var M = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
    return +m[3] + ' ' + M[+m[2] - 1] + ' ' + m[1];
  }
  function words(v) { return v.toLowerCase().trim().split(/\s+/).filter(Boolean); }
  function hay(s) { return [s.title, s.id, s.what, s.when, s.inputs, s.outputs, s.example, s.overview, s.plugin, kindText(s), FAM[s.family].title].join(' ').toLowerCase(); }
  var HAY = {}; D.skills.forEach(function (s) { HAY[s.id] = hay(s); });
  function wfHay(w) { return [w.title, w.desc, w.prompt, w.inputs, w.outcome, w.kind].concat(w.steps.map(function (st) { return SK[st.skill].title; })).join(' ').toLowerCase(); }

  function copy(text) {
    try { if (navigator.clipboard) return navigator.clipboard.writeText(text).catch(function () {}); } catch (e) {}
  }

  // Route: #skill-<id>, #workflow-<id>[-step-<n>], #plugin-<id>, #family-<id>, #workflows or #journeys, #plugins (plain names pass through the claude.ai frame).
  function parse() {
    var x = decodeURIComponent(location.hash.replace(/^#/, ''));
    var m = /^(skill|workflow|plugin|family|suite)[\/-](.+)$/.exec(x);
    if (m && m[1] === 'skill' && SK[m[2]]) return { view: 'skills', sel: m[2] };
    if (m && m[1] === 'workflow') { var ws = /^(.+?)-step-(\d+)$/.exec(m[2]); if (ws && WF[ws[1]]) return { view: 'workflows', wsel: ws[1], step: Math.min(Math.max(+ws[2] - 1, 0), WF[ws[1]].steps.length - 1) }; if (WF[m[2]]) return { view: 'workflows', wsel: m[2] }; }
    if (m && m[1] === 'plugin' && PL[m[2]]) return { view: 'plugins', psel: m[2] };
    if (m && m[1] === 'family' && FAM[m[2]]) return { view: 'skills', family: m[2], suite: ((D.suites || []).filter(function (su) { return su.families.indexOf(m[2]) >= 0; })[0] || {}).id };
    if (m && m[1] === 'suite' && (D.suites || []).some(function (su) { return su.id === m[2]; })) return { view: 'skills', suite: m[2] };
    if (x === 'workflows' || x === 'journeys') return { view: 'workflows' };
    if (x === 'plugins') return { view: 'plugins' };
    if (x === 'skills') return { view: 'skills' };
    return { view: 'home' };
  }

  function useSmall() {
    var mq = window.matchMedia('(max-width: 900px)');
    var st = useState(mq.matches);
    useEffect(function () { function on() { st[1](mq.matches); } mq.addEventListener('change', on); return function () { mq.removeEventListener('change', on); }; }, []);
    return st[0];
  }

  function Links(p) {
    return h('span', { className: 'se-links' }, p.ids.map(function (id) {
      var label = p.kind === 'workflow' ? WF[id].title : p.kind === 'plugin' ? id : SK[id].title;
      return h('button', { key: id, type: 'button', className: 'se-link', onClick: function () { p.go(p.kind, id); } }, label);
    }));
  }
  function Names(list, go) {
    return h('span', { className: 'se-links' }, list.map(function (c, i) {
      return c.skill ? h('button', { key: i, type: 'button', className: 'se-link', onClick: function () { go('skill', c.skill); } }, SK[c.skill].title) : h('span', { key: i }, (i ? ', ' : '') + c.text);
    }));
  }
  function row(label, value) { return value ? { label: label, value: value } : null; }
  function section(label, rows) { rows = rows.filter(Boolean); return rows.length ? { label: label, rows: rows } : null; }
  function CodeBlock(p) { return h('pre', { className: 'llc-pg llc-codeblock' + (p.prompt ? ' se-prompt' : '') }, h('button', { type: 'button' }, 'Copy'), p.text); }

  function SkillDetail(p) {
    var s = SK[p.id], go = p.go;
    var c = cmd(s), parent = s.modeOf && SK[s.modeOf[0]];
    var runRow = c ? row('Command', h(CodeBlock, { text: c }))
      : parent && parent.plugin ? row('Command', h(R.Fragment, null, h(CodeBlock, { text: cmd(parent) }), h('span', null, 'Runs through ' + parent.title + (s.modeName ? '. Ask for the ' + s.modeName + '.' : '.'))))
      : row('Command', 'It has no command. It installs with the task packages listed under Ships inside.');
    var sections = [
      !D.publicMap && section('Run it', [runRow, s.example ? row('Example request', h(CodeBlock, { text: s.example, prompt: true })) : null]),
      section('What it does', [row('How it works', s.overview), row('Use it when', s.when), row('Give it', s.inputs), row('You get', s.outputs)]),
      section('Before you start', [row('Prepare', s.where), row('If something is missing', s.missing), row('Requires', s.requires),
        row('Setup', s.setup), s.needs ? row('Needs', Names(s.needs, go)) : null, s.optional ? row('Works with', Names(s.optional, go)) : null,
        s.prepSkills ? row('Run first', h(Links, { ids: s.prepSkills, kind: 'skill', go: go })) : null]),
      section('Connections', [
        row('Kind', kindText(s)),
        s.plugin ? row('Plugin', h(Links, { ids: [s.plugin], kind: 'plugin', go: go })) : null,
        parent ? row('Runs inside', h(Links, { ids: s.modeOf, kind: 'skill', go: go })) : null,
        s.modes ? row('Its modes', h(Links, { ids: s.modes, kind: 'skill', go: go })) : null,
        s.usedBy ? row('Ships inside', h(Links, { ids: s.usedBy, kind: 'skill', go: go })) : null,
        s.uses ? row('Draws on', h(Links, { ids: s.uses, kind: 'skill', go: go })) : null,
        usedIn[s.id] ? row('In journeys', h(Links, { ids: usedIn[s.id], kind: 'workflow', go: go })) : null,
        s.examples ? row('Recorded examples', plural(s.examples, 'run', 'runs') + ' in the repository') : null])
    ].filter(Boolean);
    return h(L.DetailPanel, { kicker: FAM[s.family].title, title: s.title, subtitle: s.what, sections: sections },
      h('div', { className: 'se-actions' },
        h('div', { className: 'se-row' }, s.downloadUrl ? h(L.Button, { variant: 'ghost', size: 'sm', href: s.downloadUrl, icon: 'file-text' }, 'Download SKILL.md') : !D.publicMap && h(L.Button, { variant: 'ghost', size: 'sm', href: s.src, icon: 'file-text' }, 'SKILL.md on GitHub'),
          h(L.Button, { variant: 'ghost', size: 'sm', icon: 'send', onClick: function () { copy((D.pageUrl && D.pageUrl.charAt(0) === '/' ? location.origin + D.pageUrl : D.pageUrl || location.href.split('#')[0]) + '#skill-' + s.id); p.toast('Link to ' + s.title + ' copied'); } }, 'Copy link'))));
  }

  // A journey runs skills in order. The map shows every step side by side; the open step shows what it needs,
  // what it produces and what it hands to the next step. #workflow-<id>-step-<n> opens a step directly.
  function JourneyMap(p) {
    var w = WF[p.id], n = w.steps.length;
    return h('div', { className: 'ix se-jmap', style: { '--n': n } }, h('ol', { className: 'se-jmap-list', 'aria-label': w.title + ': steps in order' }, w.steps.map(function (st, i) {
      var s = SK[st.skill], on = i === p.step;
      return h('li', { key: i, className: (on ? 'is-on' : '') + (i < p.step ? ' is-done' : '') },
        h('button', { type: 'button', className: 'se-jmap-step', 'aria-current': on ? 'step' : undefined, 'aria-controls': 'se-jstep', onClick: function () { p.pick(i); } },
          h('span', { className: 'se-jmap-mark' }, h('span', { className: 'ix-nm' + (i <= p.step ? ' is-on' : '') }, i + 1), i < n - 1 ? h('u', { 'aria-hidden': true }) : null),
          h('small', null, 'Step ' + (i + 1) + ' of ' + n),
          h('strong', null, s.title),
          h('span', { className: 'se-jmap-why' }, st.why),
          h('span', { className: 'se-jmap-hand' }, i < n - 1 ? 'Hands off to step ' + (i + 2) : 'Gives the journey result')));
    })));
  }

  function JourneyStep(p) {
    var w = WF[p.id], n = w.steps.length, i = p.step, st = w.steps[i], s = SK[st.skill], next = w.steps[i + 1], go = p.go;
    var c = cmd(s), parent = s.modeOf && SK[s.modeOf[0]];
    var sections = [
      section('This step', [row('Start with', s.inputs), row('You get', s.outputs)]),
      !D.publicMap && section('Ask Claude', [s.example ? row('Example request', h(CodeBlock, { text: s.example, prompt: true })) : null,
        c ? row('Run it by name', h(CodeBlock, { text: c })) : parent && parent.plugin ? row('Run it by name', h(R.Fragment, null, h(CodeBlock, { text: cmd(parent) }), h('span', null, 'Runs through ' + parent.title + (s.modeName ? '. Ask for the ' + s.modeName + '.' : '.')))) : null]),
      section('How it works', [row('What it does', s.overview), row('If something is missing', s.missing), row('Requires', s.requires),
        s.needs ? row('Needs', Names(s.needs, go)) : null, s.optional ? row('Works with', Names(s.optional, go)) : null])
    ].filter(Boolean);
    return h('div', { id: 'se-jstep', className: 'se-jstep', role: 'region', 'aria-label': 'Step ' + (i + 1) + ': ' + s.title },
      h(L.DetailPanel, { kicker: 'Step ' + (i + 1) + ' of ' + n + (s.plugin && !D.publicMap ? ' · ' + s.plugin : ''), title: s.title, subtitle: st.why, sections: sections },
        h('div', { className: 'se-actions' },
          next ? h(L.Callout, { title: 'Then step ' + (i + 2) + ': ' + SK[next.skill].title, icon: 'chevron-right' }, next.why)
            : h(L.Callout, { title: 'Journey result', icon: 'check' }, w.outcome),
          h('div', { className: 'se-row' },
            h(L.Button, { variant: 'secondary', size: 'sm', disabled: i === 0, onClick: function () { p.pick(i - 1); } }, 'Back'),
            next ? h(L.Button, { variant: 'primary', size: 'sm', onClick: function () { p.pick(i + 1); } }, 'Next step') : null,
            h(L.Button, { variant: 'ghost', size: 'sm', onClick: function () { go('skill', s.id); } }, 'Open ' + s.title + ' in Skills')))));
  }

  function WorkflowDetail(p) {
    var w = WF[p.id], n = D.workflows.length, at = D.workflows.indexOf(w);
    var start = parse().step;
    var st = useState(start == null ? 0 : start), step = st[0];
    var ref = useRef(null);
    useEffect(function () {
      function on() { var r = parse(); if (r.wsel === p.id) st[1](r.step == null ? 0 : r.step); }
      addEventListener('hashchange', on);
      return function () { removeEventListener('hashchange', on); };
    }, [p.id]);
    function pick(i) {
      if (i < 0 || i >= w.steps.length) return;
      st[1](i); p.stepHash('workflow-' + w.id + (i ? '-step-' + (i + 1) : ''));
      setTimeout(function () {
        var el = ref.current && ref.current.querySelector('.se-jstep'); if (!el) return;
        var r = el.getBoundingClientRect(); if (r.top < 0 || r.top > innerHeight * 0.6) el.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
      }, 30);
    }
    var plugins = []; w.steps.forEach(function (x) { var pl = SK[x.skill].plugin || (SK[x.skill].modeOf && SK[SK[x.skill].modeOf[0]].plugin); if (pl && plugins.indexOf(pl) < 0) plugins.push(pl); });
    var prev = D.workflows[(at - 1 + n) % n], nextJ = D.workflows[(at + 1) % n];
    return h('div', { ref: ref, className: 'se-journey' },
      h(L.DetailPanel, { kicker: w.kind + ' · ' + plural(w.steps.length, 'step', 'steps'), title: w.title, subtitle: w.desc, sections: [
        section('Ask Claude', [row('Request to paste', h(CodeBlock, { text: w.prompt, prompt: true }))]),
        section('Bring', [row('Start with', w.inputs), row('You get', w.outcome), row('Note', w.note),
          !D.publicMap && plugins.length ? row('Install', h(Links, { ids: plugins, kind: 'plugin', go: p.go })) : null])].filter(Boolean) },
        h('div', { className: 'se-jbody' },
          h('h4', { className: 'se-jlabel' }, 'Journey map'),
          h(JourneyMap, { id: w.id, step: step, pick: pick }),
          h(JourneyStep, { key: step, id: w.id, step: step, pick: pick, go: p.go }),
          n > 1 ? h('div', { className: 'se-jnext' },
            h(L.Button, { variant: 'ghost', size: 'sm', onClick: function () { p.go('workflow', prev.id); } }, 'Previous: ' + prev.title),
            h(L.Button, { variant: 'secondary', size: 'sm', onClick: function () { p.go('workflow', nextJ.id); } }, 'Next journey: ' + nextJ.title)) : null)));
  }

  function PluginDetail(p) {
    var pl = PL[p.id];
    return h(L.DetailPanel, { kicker: 'Plugin', title: pl.id, subtitle: pl.desc, sections: [!D.publicMap && section('Install', [row('In Claude Code', h(CodeBlock, { text: '/plugin install ' + pl.id + '@skills-estate' }))]),
      section('Contents', [row(plural(pl.skills.length, 'skill', 'skills'), h(Links, { ids: pl.skills, kind: 'skill', go: p.go }))])].filter(Boolean) },
      h('div', { className: 'se-actions' },
        h('div', { className: 'se-row' }, h(L.Button, { variant: 'secondary', size: 'sm', onClick: function () { p.showPlugin(pl.id); } }, 'Show these skills in the list'))));
  }

  function App() {
    var small = useSmall();
    var init = parse();
    var s_view = useState(init.view), view = s_view[0];
    var s_fam = useState(init.family || 'all'), family = s_fam[0];
    var s_q = useState(''), q = s_q[0];
    var s_kind = useState('all'), kind = s_kind[0];
    var s_pl = useState(null), plugin = s_pl[0];
    var s_order = useState('family'), order = s_order[0];
    var s_sel = useState(init.sel || null), sel = s_sel[0];
    var s_wsel = useState(init.wsel || null), wsel = s_wsel[0];
    var s_psel = useState(init.psel || null), psel = s_psel[0];
    var s_wkind = useState('all'), wkind = s_wkind[0];
    var s_wfam = useState(null), wfam = s_wfam[0];
    var s_sheet = useState(!!(init.sel || init.wsel || init.psel)), sheet = s_sheet[0];
    var s_toast = useState(null), toast = s_toast[0];
    var s_menuKey = useState(0), menuKey = s_menuKey[0];
    var s_reset = useState(0), resetKey = s_reset[0];
    var s_theme = useState(function () { try { return localStorage.getItem('se-theme') || 'dark'; } catch (e) { return 'dark'; } }), theme = s_theme[0];
    var rootRef = useRef(null);

    function say(t) { s_toast[1](t); clearTimeout(say.t); say.t = setTimeout(function () { s_toast[1](null); }, 1800); }
    function notifyHost() { if (parent !== window && D.pageUrl) parent.postMessage({ type: 'skills-site-hash', hash: location.hash }, location.origin); }
    // A step change replaces the address instead of adding history; phones skip telling the host, which would scroll the page.
    function stepHash(x) { try { history.replaceState(null, '', '#' + x); } catch (e) {} if (!matchMedia('(max-width: 767px)').matches) notifyHost(); }
    function setHash(x) { if (x) { if (location.hash !== '#' + x) location.hash = x; } else if (location.hash) history.replaceState(null, '', location.pathname + location.search); notifyHost(); }

    function go(kind, id) {
      if (kind === 'skill') { s_view[1]('skills'); s_sel[1](id); s_sheet[1](true); var s = SK[id]; if (family !== 'all' && s.family !== family) s_fam[1]('all'); setHash('skill-' + id); }
      if (kind === 'workflow') { s_view[1]('workflows'); s_wsel[1](id); s_sheet[1](true); setHash('workflow-' + id); }
      if (kind === 'plugin') { s_view[1]('plugins'); s_psel[1](id); s_sheet[1](true); setHash('plugin-' + id); }
      setTimeout(function () { var d = document.querySelector('.se-inline'); if (d) { var r = d.previousElementSibling || d; r.scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); } }, 60);
    }
    function closeDetail() {
      if (view === 'skills') s_sel[1](null); else if (view === 'workflows') s_wsel[1](null); else s_psel[1](null);
      setHash(view === 'skills' ? (family !== 'all' ? 'family-' + family : 'skills') : view);
    }
    function setView(v, keepWfam) { if (!keepWfam) s_wfam[1](null); s_view[1](v); s_sheet[1](false); setHash(v === 'home' ? '' : v === 'skills' ? (family !== 'all' ? 'family-' + family : 'skills') : v); window.scrollTo(0, 0); }
    function setFamily(f) { s_view[1]('skills'); s_fam[1](f); s_pl[1](null); s_sheet[1](false); setHash(f === 'all' ? 'skills' : 'family-' + f); }
    function clearAll() { s_q[1](''); s_kind[1]('all'); s_pl[1](null); s_fam[1]('all'); s_wkind[1]('all'); s_wfam[1](null); s_reset[1](resetKey + 1); }
    function showPlugin(id) { clearAll(); s_pl[1](id); s_view[1]('skills'); s_sheet[1](false); setHash('skills'); window.scrollTo(0, 0); }

    useEffect(function () {
      function on() { var r = parse(); s_view[1](r.view); if (r.sel) s_sel[1](r.sel); if (r.wsel) s_wsel[1](r.wsel); if (r.psel) s_psel[1](r.psel); if (r.family) s_fam[1](r.family); s_sheet[1](!!(r.sel || r.wsel || r.psel)); }
      addEventListener('hashchange', on); addEventListener('hashchange', notifyHost);
      if (init.sel || init.wsel || init.psel) setTimeout(function () { var d = document.querySelector('.se-inline'); if (d && d.previousElementSibling) d.previousElementSibling.scrollIntoView({ block: 'start' }); }, 150);
      function key(e) {
        if (e.key === '/' && !/input|textarea|select/i.test((document.activeElement || {}).tagName)) { var i = document.querySelector('.mer-filters-search input'); if (i) { e.preventDefault(); i.focus(); } }
        if (e.key === 'Escape') { if (document.querySelector('.se-inline')) document.querySelector('.se-inline-close button').click(); s_menuKey[1](function (k) { return k + 1; }); }
      }
      addEventListener('keydown', key);
      function outside(e) { if (!e.target.closest('.mer-menu') && document.querySelector('.mer-menu-list')) s_menuKey[1](function (k) { return k + 1; }); }
      document.addEventListener('pointerdown', outside);
      return function () { removeEventListener('hashchange', on); removeEventListener('hashchange', notifyHost); removeEventListener('keydown', key); document.removeEventListener('pointerdown', outside); };
    }, []);

    // Lock the page behind the phone sheet.


    // Each view keeps its own search: the field remounts empty when the view changes, so the query does too.
    useEffect(function () { s_q[1](''); }, [view]);

    // Theme: Night by default, Day on request; the choice is remembered in this browser only.
    useEffect(function () { document.documentElement.setAttribute('data-theme', theme); try { localStorage.setItem('se-theme', theme); } catch (e) {} }, [theme]);

    // Wire the page components (code block copy) and make table rows reachable by keyboard after every render.
    // Sidebar items get the design system's own icon files (Icons asset group), drawn inline so they take the text color.
    useEffect(function () {
      rootRef.current.querySelectorAll('.se-facts .mer-fact').forEach(function (f) {
        var t = f.querySelector('dt').textContent, k = FACT_KIND[t];
        var zero = f.querySelector('dd strong').textContent === '0';
        if (zero) { f.removeAttribute('tabindex'); f.setAttribute('aria-disabled', 'true'); } else { f.tabIndex = 0; f.removeAttribute('aria-disabled'); }
        f.setAttribute('role', 'button');
        f.setAttribute('aria-pressed', (k ? view === 'skills' && kind === k : view === 'workflows') ? 'true' : 'false');
      });
      rootRef.current.querySelectorAll('.mer-sidebar a').forEach(function (a) {
        var pin = a.querySelector('i.mer-pin'), label = a.querySelector('span'); if (!pin || !label) return;
        var t = label.textContent, key = D.icons._map[t] || D.icons._map[(D.families.filter(function (f) { return f.title === t; })[0] || {}).id];
        if (key && pin.getAttribute('data-ico') !== key) { pin.innerHTML = D.icons[key]; pin.setAttribute('data-ico', key); pin.classList.add('se-ico'); }
      });
      if (window.LLCPage) window.LLCPage.init(rootRef.current);
      rootRef.current.querySelectorAll('.mer-table tbody tr:not(.mer-group)').forEach(function (tr) { tr.tabIndex = 0; });
    });

    // Skills list
    var visible = useMemo(function () {
      var w = words(q);
      return D.skills.filter(function (s) {
        return (family === 'all' || s.family === family) && (kind === 'all' || s.kind === kind) && (!plugin || s.plugin === plugin || (s.modeOf && SK[s.modeOf[0]].plugin === plugin))
          && w.every(function (x) { return HAY[s.id].indexOf(x) >= 0; });
      });
    }, [q, family, kind, plugin]);
    var wvisible = useMemo(function () {
      var w = words(q);
      return D.workflows.filter(function (x) { return (wkind === 'all' || x.kind === wkind) && (!wfam || x.steps.some(function (st) { return SK[st.skill].family === wfam; })) && w.every(function (t) { return wfHay(x).indexOf(t) >= 0; }); });
    }, [q, wkind, wfam]);

    // The plugin lives in each skill's detail and on the Plugins page; the list shows what a person scans for.
    var cols = [{ key: 'name', label: 'Skill' }, { key: 'kind', label: 'Kind', width: small ? '34%' : '26%' }];
    function skillRow(s) { return { id: s.id, name: s.title, sub: s.what, plugin: s.plugin || '', kind: kindText(s) }; }
    var tableProps;
    if (view === 'skills') {
      if (order === 'family') {
        tableProps = { columns: cols, groups: D.families.map(function (f) { return { label: h(R.Fragment, null, h('span', { className: 'se-gico', 'aria-hidden': true, dangerouslySetInnerHTML: { __html: D.icons[D.icons._map[f.id]] || '' } }), h('span', { className: 'se-gtitle' }, f.title)), rows: visible.filter(function (s) { return s.family === f.id; }).map(skillRow) }; }).filter(function (g) { return g.rows.length; }) };
      } else {
        tableProps = { columns: cols, rows: visible.slice().sort(function (a, b) { return a.title.localeCompare(b.title); }).map(skillRow) };
      }
      tableProps.selected = sel;
    } else if (view === 'workflows') {
      var kinds = []; D.workflows.forEach(function (w) { if (kinds.indexOf(w.kind) < 0) kinds.push(w.kind); });
      tableProps = { columns: [{ key: 'name', label: 'Journey' }, { key: 'n', label: 'Steps', numeric: true, width: '84px' }],
        groups: kinds.map(function (k) { return { label: k, rows: wvisible.filter(function (w) { return w.kind === k; }).map(function (w) { return { id: w.id, name: w.title, sub: w.desc, n: w.steps.length }; }) }; }).filter(function (g) { return g.rows.length; }), selected: wsel };
    } else {
      tableProps = { columns: [{ key: 'name', label: 'Plugin' }, { key: 'n', label: 'Skills', numeric: true, width: '84px' }],
        rows: D.plugins.map(function (p) { return { id: p.id, name: p.id, sub: p.desc, n: p.skills.length }; }), selected: psel };
    }
    tableProps.selectable = true;

    function onTable(e) {
      var tr = e.target.closest('tbody tr'); if (!tr || tr.classList.contains('mer-group')) return;
      if (e.type === 'keydown') { if (e.key !== 'Enter' && e.key !== ' ') return; e.preventDefault(); }
      var cell = tr.querySelector('.mer-cell-main') || tr.querySelector('th'); var name = cell && cell.textContent;
      var id = view === 'skills' ? byTitle[name] : view === 'workflows' ? wfByTitle[name] : PL[name] ? name : null; if (!id) return;
      if (id === (view === 'skills' ? sel : view === 'workflows' ? wsel : psel)) { closeDetail(); return; }
      go(view === 'skills' ? 'skill' : view === 'workflows' ? 'workflow' : 'plugin', id);
    }

    var count = view === 'skills' ? visible.length + ' of ' + D.skills.length + ' skills' : view === 'workflows' ? wvisible.length + ' of ' + D.workflows.length + ' journeys' : D.plugins.length + ' plugins';
    var anySet = q || kind !== 'all' || plugin || (view === 'skills' && family !== 'all') || wkind !== 'all' || (view === 'workflows' && wfam);

    function menu(label, items, current, pick) {
      return h('div', { key: label + menuKey, onClick: function (e) {
        var b = e.target.closest('[role=menuitem]'); if (!b) return;
        var t = b.querySelector('b').textContent; items.forEach(function (it) { if (it[1] === t) pick(it[0]); }); s_menuKey[1](menuKey + 1);
      } }, h(L.Menu, { label: label + ': ' + current, items: items.map(function (it) { return { label: it[1], icon: it[1] === current ? 'check' : undefined, hint: it[2] }; }) }));
    }

    var tools = h('div', { className: 'se-tools' },
      h('div', { className: 'se-grow', key: 'fb' + resetKey + view, onInput: function (e) { if (e.target.tagName === 'INPUT') s_q[1](e.target.value); },
        onClick: function (e) { if (e.target.closest('.mer-filters-clear')) clearAll(); } },
        h(L.FilterBar, { search: view === 'skills' ? 'Search skills: discovery, scope, writing' : view === 'workflows' ? 'Search journeys: interviews, release, resume' : undefined, count: count, clearable: !!anySet,
          filters: plugin && view === 'skills' ? [{ label: 'Plugin', value: plugin, set: true }] : wfam && view === 'workflows' ? [{ label: 'Family', value: FAM[wfam].title, set: true }] : [] })),
      view === 'skills' ? menu('Kind', KINDS.map(function (k) { return [k[0], k[1], k[0] === 'task' ? 'Install one and ask for the work' : k[0] === 'mode' ? 'Another skill runs it as a step' : k[0] === 'support' ? 'Installed with each skill that uses it' : '']; }),
        KINDS.filter(function (k) { return k[0] === kind; })[0][1], function (v) { s_kind[1](v); }) : null,
      view === 'skills' ? menu('Order', [['family', 'By family'], ['az', 'A to Z']], order === 'family' ? 'By family' : 'A to Z', function (v) { s_order[1](v); }) : null,
      view === 'workflows' ? menu('Kind of work', [['all', 'Any']].concat(kindsOf()), wkind === 'all' ? 'Any' : wkind, function (v) { s_wkind[1](v); }) : null);
    function kindsOf() { var k = []; D.workflows.forEach(function (w) { if (!k.some(function (x) { return x[0] === w.kind; })) k.push([w.kind, w.kind]); }); return k; }

    var detailId = view === 'skills' ? sel : view === 'workflows' ? wsel : psel;
    var detail = detailId
      ? (view === 'skills' ? h(SkillDetail, { key: detailId, id: detailId, go: go, toast: say }) : view === 'workflows' ? h(WorkflowDetail, { key: detailId, id: detailId, go: go, stepHash: stepHash }) : h(PluginDetail, { key: detailId, id: detailId, go: go, showPlugin: showPlugin }))
      : null;

    var list = (view === 'skills' && !visible.length) || (view === 'workflows' && !wvisible.length)
      ? h(L.EmptyState, { title: view === 'skills' ? 'No skills match' : 'No journeys match', action: h(L.Button, { variant: 'secondary', size: 'sm', onClick: clearAll }, 'Clear filters') }, 'Try fewer words, or clear the filters to see the whole list.')
      : h('div', { className: 'se-list', onClick: onTable, onKeyDown: onTable }, chunks().map(function (c, i) {
          return c.detail ? h('div', { key: 'detail', className: 'se-inline', role: 'region', 'aria-label': 'Details' }, h('div', { className: 'se-inline-close' }, h(L.IconButton, { icon: 'close', label: 'Close details', size: 'sm', onClick: closeDetail })), c.detail)
            : h('div', { key: i, className: 'se-chunk' + (c.split ? ' is-split' : '') }, h(L.DataTable, Object.assign({ key: view + order + i + (c.sel || '') + small, columns: tableProps.columns, selectable: true, selected: c.sel }, c.groups ? { groups: c.groups } : c.group ? { groups: [c.group] } : { rows: c.rows })));
        }));
    // Split the list at the selected row so its detail opens directly beneath it.
    function chunks() {
      var out = [], selId = tableProps.selected, groups = tableProps.groups || [{ label: null, rows: tableProps.rows }];
      var run = null; // consecutive whole groups share one table
      groups.forEach(function (g) {
        var at = -1; g.rows.forEach(function (r, i) { if (r.id === selId) at = i; });
        if (at < 0) { if (!g.label) { out.push({ rows: g.rows }); run = null; return; } if (!run) { run = { groups: [] }; out.push(run); } run.groups.push(g); return; }
        run = null;
        var head = g.rows.slice(0, at + 1), tail = g.rows.slice(at + 1);
        out.push(g.label ? { group: { label: h(R.Fragment, null, g.label, h('span', { className: 'se-gcount' }, g.rows.length)), rows: head }, sel: selId, split: true } : { rows: head, sel: selId });
        out.push({ detail: detail });
        if (tail.length) out.push({ rows: tail });
      });
      return out;
    }

    var heads = {
      home: ['Skills Estate', D.publicMap ? D.skills.length + ' skills for running client and product work in Claude.' : D.skills.length + ' skills for sales pursuits, scoping, delivery, Salesforce development, product work, writing and job applications, installed as ' + word(D.plugins.length) + ' plugins from one marketplace. Pick a kind of skill or a family to see its list.'],
      skills: ['Find the skill for a job', family !== 'all' ? FAM[family].title + ': ' + plural(famCount[family] || 0, 'skill', 'skills') + '. ' + FAM[family].desc : D.skills.length + ' skills, sorted by the work they do and installed as ' + word(D.plugins.length) + ' plugins. Search by the job in plain words, or pick a family.'],
      workflows: ['Run skills in order for a job', 'Each journey names what to bring, the request to paste into Claude and the skills that run, one step at a time. Open a step to see what it needs and what it hands to the next one.'],
      plugins: D.publicMap ? ['Plugins', 'Browse the skills in each plugin.'] : ['Install the plugins', 'Skills install in ' + word(D.plugins.length) + ' plugins from the Skills Estate marketplace. Install a plugin, then ask for the work in plain words or run its command. In Codex on a Mac, python3 tools/estate.py update installs them from a Skills Estate checkout.']
    };

    var viewLabel = { home: 'Overview', skills: 'Skills', workflows: 'Journeys', plugins: 'Plugins' };
    var crumbs = view === 'home' ? ['Skills Estate'] : ['Skills Estate', viewLabel[view]]; if (view === 'skills' && family !== 'all') crumbs.push(FAM[family].title);

    var sidebar = h('div', { onClick: function (e) {
      var a = e.target.closest('a'); if (!a) return; e.preventDefault();
      var t = a.querySelector('span').textContent;
      if (t === 'Overview') { clearAll(); setView('home'); } else if (t === 'Skills') setFamily('all'); else if (t === 'Journeys') setView('workflows'); else if (t === 'Plugins') setView('plugins');
      else if (t === 'All skills') setFamily('all'); else D.families.forEach(function (f) { if (f.title === t) setFamily(f.id); });
    }, style: { display: 'contents' } }, h(L.Sidebar, { groups: [
      { items: [{ label: 'Overview', current: view === 'home' }, { label: 'Skills', count: D.skills.length, current: view === 'skills' }, { label: 'Journeys', count: D.workflows.length, current: view === 'workflows' }, { label: 'Plugins', count: D.plugins.length, current: view === 'plugins' }] },
      { label: 'Families', items: [{ label: 'All skills', count: D.skills.length, current: view === 'skills' && family === 'all' }].concat(D.families.map(function (f) { return { label: f.title, count: famCount[f.id] || 0, current: view === 'skills' && family === f.id }; })) }] }));

    var mobile = view === 'home' ? null : h('div', { className: 'se-mobile' },
      h('div', { key: 'seg' + view, onClick: function (e) { var b = e.target.closest('button'); if (b) setView(b.textContent === 'Journeys' ? 'workflows' : b.textContent.toLowerCase()); } }, h(L.Segmented, { items: ['Skills', 'Journeys', 'Plugins'], defaultValue: viewLabel[view], label: 'View' })),
      view === 'skills' ? h('div', { key: 'fam' + family, onChange: function (e) { var i = e.target.selectedIndex; setFamily(i === 0 ? 'all' : D.families[i - 1].id); } },
        h(L.Field, { label: 'Family', as: 'select', options: ['All families (' + D.skills.length + ')'].concat(D.families.map(function (f) { return f.title + ' (' + (famCount[f.id] || 0) + ')'; })),
          defaultValue: family === 'all' ? 'All families (' + D.skills.length + ')' : FAM[family].title + ' (' + famCount[family] + ')' })) : null);

    // The headline facts are filters: a kind narrows the skill list (press again to clear), Journeys opens that view.
    var FACT_KIND = { 'Skills you ask for': 'task', 'Parts of a larger skill': 'mode', 'Shared parts': 'support' };
    // On a family, the facts count that family's skills and the journeys that use them.
    var scopeFam = view === 'skills' ? (family !== 'all' ? family : null) : view === 'workflows' ? wfam : null, inFamily = !!scopeFam;
    function scopeCount(k) { return D.skills.filter(function (s) { return s.kind === k && (!inFamily || s.family === scopeFam); }).length; }
    var scopeWorkflows = D.workflows.filter(function (w) { return !inFamily || w.steps.some(function (st) { return SK[st.skill].family === scopeFam; }); }).length;
    function pickFact(e) {
      var f = e.target.closest('.mer-fact'); if (!f || f.getAttribute('aria-disabled') === 'true') return;
      if (e.type === 'keydown') { if (e.key !== 'Enter' && e.key !== ' ') return; e.preventDefault(); }
      var t = f.querySelector('dt').textContent;
      if (t === 'Journeys') { if (view === 'workflows') return; s_wfam[1](scopeFam); setView('workflows', true); return; }
      var k = FACT_KIND[t]; if (!k) return;
      if (view === 'skills' && kind === k) s_kind[1]('all'); else { s_kind[1](k); if (view !== 'skills') { s_fam[1](scopeFam || 'all'); s_view[1]('skills'); s_sheet[1](false); setHash(scopeFam ? 'family-' + scopeFam : 'skills'); window.scrollTo(0, 0); } }
    }
    var facts = view === 'home' || !small ? h('div', { className: 'se-facts' + ((view === 'skills' && kind !== 'all') || view === 'workflows' ? ' se-picking' : ''), onClick: pickFact, onKeyDown: pickFact }, h(L.FactBand, { facts: [
      { label: 'Skills you ask for', value: scopeCount('task'), note: 'Install one and ask for the work' },
      { label: 'Parts of a larger skill', value: scopeCount('mode'), note: 'Another skill runs these as steps' },
      { label: 'Shared parts', value: scopeCount('support'), note: 'Installed with each skill that uses them' },
      { label: 'Journeys', value: scopeWorkflows, note: inFamily ? 'Journeys that use these skills' : 'Skills run in order for one job' }] })) : null;

    var familyGrid = view === 'home' ? h('section', { className: 'se-fams', 'aria-label': 'Families' }, h('h2', null, 'Families'),
      h('div', { className: 'se-grid' }, D.families.map(function (f) {
        return h('button', { key: f.id, type: 'button', className: 'se-cell', onClick: function () { setFamily(f.id); window.scrollTo(0, 0); } },
          h('span', { className: 'se-cell-ico', 'aria-hidden': true, dangerouslySetInnerHTML: { __html: D.icons[D.icons._map[f.id]] || '' } }),
          h('strong', null, f.title), h('span', { className: 'se-cell-desc' }, f.desc), h('span', { className: 'se-cell-n' }, plural(famCount[f.id] || 0, 'skill', 'skills')));
      }))) : null;

    var install = view === 'plugins' ? h(R.Fragment, null, h(L.Callout, { title: 'Add the Skills Estate marketplace once', icon: 'plus' },
      'In the Claude app, open Customize, then Plugins, then Add, and add mshellman-llc/Skills-Estate with automatic sync on. In Claude Code, run the command below.'),
      h(CodeBlock, { text: '/plugin marketplace add mshellman-llc/Skills-Estate' })) : null;

    var famNote = false ? h('p', { className: 'se-foot', style: { fontSize: '14px', lineHeight: '22px' } }, FAM[family].desc) : null;

    return h('div', { ref: rootRef, style: { display: 'contents' } },
      sidebar,
      h('div', { className: 'se-main' },
        h('div', { onClick: function (e) { var a = e.target.closest('.br-bc a'); if (!a) return; e.preventDefault(); if (a.textContent === 'Skills Estate') { clearAll(); setView('home'); } else if (a.textContent === 'Skills') setFamily('all'); else setView(view); } },
          h(L.TopBar, { lead: h(L.Breadcrumb, { items: crumbs }) }, h(L.IconButton, { icon: theme === 'dark' ? 'sun' : 'moon', label: theme === 'dark' ? 'Switch to Day' : 'Switch to Night', size: 'sm', onClick: function () { s_theme[1](theme === 'dark' ? 'light' : 'dark'); } }), !D.publicMap && h('span', { className: 'se-hide-sm' }, h(L.Button, { variant: 'secondary', size: 'sm', href: 'https://github.com/mshellman-llc/Skills-Estate', icon: 'file-text' }, 'Repository on GitHub')))),
        h('main', { className: 'se-body' },
          h('div', { className: 'se-head' }, h('span', { className: 'se-rule', 'aria-hidden': true }), h('h1', null, heads[view][0]), h('p', null, heads[view][1])),
          facts, familyGrid, mobile, install, view === 'home' || view === 'plugins' ? null : tools, famNote,
          view === 'home' ? null : list,
          h('p', { className: 'se-foot' }, D.publicMap ? 'Updated ' + longDate(D.date) : h(R.Fragment, null, 'Skills Estate main at ', h('a', { href: D.commitUrl }, 'commit ' + D.commit), ', ' + longDate(D.date) + '.'))),
        toast ? h('div', { className: 'se-toast' }, h(L.Toast, null, toast)) : null));
  }


  // The public page: six columns with one block per skill, a page per skill, the jobs that run several skills, and how to install.
  // The columns stay on every view, so a visitor sees where a skill sits and which ones go with it.
  var NAMES = [[/\bsalesforce\b/g, 'Salesforce'], [/\bmoscow\b/g, 'MoSCoW'], [/\bgithub\b/g, 'GitHub'], [/\bskills estate\b/g, 'Skills Estate'], [/\bestate skill\b/g, 'Skills Estate skill'], [/\bdevops\b/g, 'DevOps']];
  function nice(t) { return NAMES.reduce(function (x, n) { return x.replace(n[0], n[1]); }, t); }
  var SUITES = D.suites || [], SU = {}, HOME = {};
  SUITES.forEach(function (su) { SU[su.id] = su; su.all = []; su.parts.forEach(function (p) { p.skills.forEach(function (id) { HOME[id] = su.id; su.all.push(id); }); }); });
  // A step of a larger skill sits in the larger skill's column, and a shared part sits in its family's.
  function suiteOf(id) { var s = SK[id]; return HOME[id] || (s.modeOf && HOME[s.modeOf[0]]) || (SUITES.filter(function (su) { return su.families.indexOf(s.family) >= 0; })[0] || SUITES[0]).id; }
  function suiteOfJob(w) { return (SUITES.filter(function (su) { return su.jobs.indexOf(w.kind) >= 0; })[0] || SUITES[0]).id; }

  // Search ranks a match in the name first, reads whole words from their start, and allows one wrong letter in a longer word.
  var STOP = /^(a|an|the|of|for|to|my|our|your|i|and|or|in|on|with|how|do|me|need|help|want|skill|skills)$/;
  function tokens(t) { return t.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean); }
  var TOK = {}; if (D.publicMap) D.skills.forEach(function (s) { TOK[s.id] = [tokens(nice(s.title)), tokens(s.what), tokens([s.inputs, s.outputs, s.overview, s.example].join(' '))]; });
  function near(a, b) {
    if (Math.abs(a.length - b.length) > 1) return false;
    var i = 0; while (i < a.length && a[i] === b[i]) i++;
    return a.slice(i + 1) === b.slice(i + 1) || a.slice(i) === b.slice(i + 1) || a.slice(i + 1) === b.slice(i) || (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2));
  }
  function hit(word, t) { return t === word || t === word + 's' || (word.length > 3 && (t.indexOf(word) === 0 || word === t + 's' || (word.length > 5 && t.length > 4 && word.replace(/(ing|ed|es|s|e)$/, '') === t.replace(/(ing|ed|es|s|e)$/, '')))); }
  function points(word, id, loose) {
    var same = (D.search || {})[word] || (D.search || {})[word.replace(/s$/, '')];
    if (same && same.indexOf(id) >= 0) return 9 - same.indexOf(id);
    var test = loose ? function (t) { return word.length > 4 && near(word, t); } : function (t) { return hit(word, t); };
    return TOK[id][0].some(test) ? 8 : TOK[id][1].some(test) ? 4 : TOK[id][2].some(test) ? 1 : 0;
  }
  function find(q) {
    var w = tokens(q).filter(function (x) { return !STOP.test(x); }); if (!w.length) w = tokens(q); if (!w.length) return [];
    var pool = D.skills.filter(function (s) { return s.kind !== 'support'; });
    function run(loose, every) {
      return pool.map(function (s, i) { var p = w.map(function (x) { return points(x, s.id, false) || (loose ? points(x, s.id, true) : 0); }); return { s: s, i: i, n: p.filter(Boolean).length, p: p.reduce(function (a, b) { return a + b; }, 0) }; })
        .filter(function (r) { return every ? r.n === w.length : r.n; }).sort(function (a, b) { return b.n - a.n || b.p - a.p || a.i - b.i; }).map(function (r) { return r.s; });
    }
    var r = run(false, true); if (r.length) return r;
    r = run(true, true); if (r.length) return r;
    return w.length > 1 ? run(true, false).slice(0, 9) : [];
  }

  // One column per suite and one block per skill. "now" is the skill on screen, "lit" the ones that go with it, "path" the order to join them.
  function Columns(p) {
    var box = useRef(null), svg = useRef(null);
    var lit = p.lit || [], busy = !!(p.now || lit.length);
    R.useLayoutEffect(function () {
      function draw() {
        var el = box.current, out = svg.current; if (!el || !out) return;
        var o = el.getBoundingClientRect();
        function mid(id) { var b = el.querySelector('[data-id="' + id + '"]'); if (!b) return null; var r = b.getBoundingClientRect(); return { l: r.left - o.left, r: r.right - o.left, x: r.left - o.left + r.width / 2, y: r.top - o.top + r.height / 2 }; }
        var d = (p.path || []).map(function (e) {
          var a = mid(e[0]), b = mid(e[1]), s; if (!a || !b) return '';
          if (Math.abs(a.x - b.x) < 2) { var side = Math.min(26, a.l + 8), k = a.l - 2; s = 'M' + k + ' ' + a.y + 'C' + (k - side) + ' ' + a.y + ' ' + (k - side) + ' ' + b.y + ' ' + k + ' ' + b.y; return '<path d="' + s + '"' + (e[2] ? ' class="is-next"' : '') + '/>'; }
          var fwd = b.x > a.x, x1 = fwd ? a.r + 2 : a.l - 2, x2 = fwd ? b.l - 2 : b.r + 2, m = (x1 + x2) / 2;
          s = 'M' + x1 + ' ' + a.y + 'C' + m + ' ' + a.y + ' ' + m + ' ' + b.y + ' ' + x2 + ' ' + b.y; return '<path d="' + s + '"' + (e[2] ? ' class="is-next"' : '') + '/>';
        });
        out.innerHTML = d.join('');
      }
      draw(); window.addEventListener('resize', draw); var t = setTimeout(draw, 400);
      return function () { window.removeEventListener('resize', draw); clearTimeout(t); };
    });
    return h('nav', { className: 'sp-cols' + (busy ? ' is-busy' : p.suite ? '' : ' is-rest'), 'aria-label': 'Groups of skills', ref: box }, h('svg', { ref: svg, 'aria-hidden': true }),
      SUITES.map(function (su) {
        var on = p.suite === su.id;
        return h('div', { key: su.id, className: 'sp-col' + (on ? ' is-on' : ''), style: { '--c': su.color }, onClick: function (e) { if (!e.target.closest('a')) { p.pick(su.id); } } },
          h('div', { className: 'sp-stack', 'aria-hidden': true }, su.parts.map(function (part, i) { return h('div', { key: i }, part.skills.map(function (id) {
            return h('a', { key: id, href: '#skill-' + id, tabIndex: -1, 'data-id': id, 'data-name': nice(SK[id].title), className: id === p.now ? 'is-now' : lit.indexOf(id) >= 0 ? (p.done && p.done.indexOf(id) < 0 ? 'is-lit is-ahead' : 'is-lit') : undefined });
          })); })),
          h('a', { className: 'sp-name', href: '#suite-' + su.id, 'aria-current': on ? 'true' : undefined, onClick: function () { p.pick(su.id); } }, su.title));
      }));
  }

  function PublicApp() {
    var s_r = useState(parse()), r = s_r[0];
    var s_q = useState(''), q = s_q[0], s_hover = useState(null);
    var s_theme = useState(function () { try { return localStorage.getItem('se-theme') || 'dark'; } catch (e) { return 'dark'; } }), theme = s_theme[0];
    var root = useRef(null), first = useRef(true), last = useRef('sales');
    var view = r.sel ? 'skill' : r.wsel ? 'job' : r.view === 'workflows' ? 'jobs' : r.view === 'plugins' ? 'install' : 'skills';
    var suite = r.sel ? suiteOf(r.sel) : r.wsel || view === 'jobs' || view === 'install' ? null : r.suite || last.current;
    if (suite) last.current = suite;
    var key = view + (r.sel || r.wsel || ''), hits = view === 'skills' && q.trim() ? find(q) : null;

    useEffect(function () {
      function on() { if (location.hash === '#page') return; s_hover[1](null); s_r[1](parse()); if (parent !== window && D.pageUrl) parent.postMessage({ type: 'skills-site-hash', hash: location.hash }, location.origin); }
      addEventListener('hashchange', on); return function () { removeEventListener('hashchange', on); };
    }, []);
    useEffect(function () { document.documentElement.setAttribute('data-theme', theme); try { localStorage.setItem('se-theme', theme); } catch (e) {} }, [theme]);
    // A new page starts at its heading, for the eye and for a screen reader.
    useEffect(function () { if (first.current) { first.current = false; return; } window.scrollTo(0, 0); var t = root.current.querySelector('h1'); if (t) { t.setAttribute('tabindex', '-1'); t.focus({ preventScroll: true }); } }, [key]);
    useEffect(function () { var t = r.sel ? nice(SK[r.sel].title) : r.wsel ? WF[r.wsel].title : view === 'jobs' ? 'Jobs' : view === 'install' ? 'Install' : ''; document.title = (t ? t + ' | ' : '') + 'Skills Estate: LiveLaughCode'; }, [key]);
    // #plugin-<id> opens Install at that plugin.
    useEffect(function () { var el = r.psel && document.getElementById('plugin-' + r.psel); if (el) el.scrollIntoView({ block: 'center' }); }, [r.psel]);
    useEffect(function () { if (window.LLCPage) window.LLCPage.init(root.current); });

    function box() { return root.current.querySelector('.mer-filters-search input'); }
    function clear() { s_q[1](''); var i = box(); if (i) i.value = ''; }
    // The field keeps its words when you open a result and come back.
    function keep(el) { var i = el && el.querySelector('input'); if (i && !i.dataset.kept) { i.dataset.kept = '1'; i.type = 'search'; i.value = q; } }
    function pick(id) { clear(); if (location.hash !== '#suite-' + id) location.hash = '#suite-' + id; }

    function link(href, label, cls, current) { return h('a', { key: href, href: href, className: cls, 'aria-current': current ? 'page' : undefined }, label); }
    function skillLinks(ids) { return h('span', { className: 'se-links' }, ids.map(function (id) { return link('#skill-' + id, nice(SK[id].title), 'se-link'); })); }
    // Inputs and outputs are stored as one line with a semicolon between items, and read as a list here.
    function items(text) { var all = String(text || '').replace(/\.$/, '').split('; '); return h('ul', { className: 'sp-items' }, all.map(function (t, i) { return h('li', { key: i }, t.charAt(0).toUpperCase() + t.slice(1)); })); }
    function part(label, value) { return value ? h('section', null, h('h2', null, label), typeof value === 'string' ? h('p', null, value) : value) : null; }
    function dot(id) { return h('span', { className: 'sp-dot', style: { '--c': SU[id].color } }, SU[id].title); }
    function card(id, tag) { return h('a', { key: id, href: '#skill-' + id, className: 'sp-card', style: { '--c': SU[suiteOf(id)].color } }, tag ? dot(suiteOf(id)) : null, h('strong', null, nice(SK[id].title)), h('span', null, SK[id].what)); }
    function jobCard(w) {
      function on() { s_hover[1](w.id); } function off() { s_hover[1](null); }
      return h('a', { key: w.id, href: '#workflow-' + w.id, className: 'sp-card', style: { '--c': SU[suiteOfJob(w)].color }, onMouseEnter: on, onMouseLeave: off, onFocus: on, onBlur: off }, h('strong', null, w.title), h('span', null, w.desc));
    }

    var tab = view === 'skill' ? 'skills' : view === 'job' ? 'jobs' : view;
    var nav = h('nav', { className: 'sp-tabs', 'aria-label': 'Skills Estate' }, link('#skills', 'Skills', '', tab === 'skills'), link('#journeys', 'Jobs', '', tab === 'jobs'), link('#plugins', 'Install', '', tab === 'install'));

    function skills() {
      var su = SU[suite], mine = D.workflows.filter(function (w) { return suiteOfJob(w) === su.id; });
      return h(R.Fragment, null,
        h('div', { className: 'sp-find', ref: keep, onInput: function (e) { if (e.target.tagName === 'INPUT') s_q[1](e.target.value); } }, h(L.FilterBar, { search: 'Search skills, such as sprint', label: 'Search', filters: [] })),
        h('p', { className: 'sp-sr', role: 'status' }, hits ? (hits.length ? plural(hits.length, 'skill matches', 'skills match') : 'No skills match') : su.title),
        hits ? (hits.length ? h('div', { className: 'sp-grid' }, hits.map(function (s) { return card(s.id, true); }))
          : h(L.EmptyState, { title: 'No skills match “' + q.trim() + '”', action: h(L.Button, { variant: 'secondary', size: 'sm', onClick: function () { clear(); box().focus(); } }, 'Clear search') }, 'Try a shorter word, such as scope or test.'))
          : h('div', { key: su.id, className: 'sp-suite' }, h('header', { style: { '--c': su.color } }, h('h2', null, su.title), h('p', null, su.line)),
            su.parts.map(function (p) { return h('section', { key: p.title }, h('h3', null, p.title), h('div', { className: 'sp-grid' }, p.skills.map(function (id) { return card(id); }))); }),
            mine.length ? h('section', null, h('h3', null, 'Jobs that put them together'), h('div', { className: 'sp-grid' }, mine.map(jobCard))) : null));
    }

    function skill() {
      var s = SK[r.sel], parent = s.modeOf && SK[s.modeOf[0]], pl = s.plugin || (parent && parent.plugin), goes = (D.pairs || {})[s.id] || [], steps = D.skills.filter(function (x) { return x.modeOf && x.modeOf[0] === s.id; }).map(function (x) { return x.id; });
      return h(R.Fragment, null, h('div', { className: 'sp-one' },
        h('div', null, part('How it works', s.overview), h('div', { className: 'sp-pair' }, part('You give it', items(s.inputs)), part('You get back', items(s.outputs))),
          steps.length ? part('Includes', skillLinks(steps)) : null,
          usedIn[s.id] ? part('Jobs that use it', h('span', { className: 'se-links' }, usedIn[s.id].map(function (id) { return link('#workflow-' + id, WF[id].title, 'se-link'); }))) : null),
        h('aside', { className: 'sp-side', 'aria-label': 'Use this skill' },
          s.example ? h(R.Fragment, null, h('h2', null, 'Ask Claude'), h(CodeBlock, { text: s.example, prompt: true })) : null,
          h('h2', null, 'Get it'), h('p', null, parent ? 'It runs as part of ' : pl ? 'It comes in the ' + pl + ' plugin.' : 'It installs with the skills that use it.', parent ? link('#skill-' + parent.id, nice(parent.title), 'sp-link') : null, parent ? '.' : null),
          h('div', { className: 'se-row' }, h(L.Button, { variant: 'primary', size: 'sm', href: pl ? '#plugin-' + pl : '#plugins' }, 'How to install'), s.downloadUrl ? h(L.Button, { variant: 'secondary', size: 'sm', href: s.downloadUrl }, 'Download') : null))),
        goes.length ? h('section', { className: 'sp-goes' }, h('h2', null, 'Goes with'), h('div', { className: 'sp-grid' }, goes.map(function (id) { return card(id, true); }))) : null);
    }

    function stepTo(i) { return '#workflow-' + r.wsel + '-step-' + (i + 1); }
    // The buttons sit beside the columns, so pressing Next shows the next block light up.
    function walk() {
      var w = WF[r.wsel], at = r.step || 0, n = w.steps.length, to = stepTo;
      var st = w.steps[at], id = st.skill;
      return h('div', { className: 'sp-walk' }, h('div', { role: 'status', style: { '--c': SU[suiteOf(id)].color } }, n > 1 ? h('span', null, 'Step ' + (at + 1) + ' of ' + n) : null, h('a', { href: '#skill-' + id }, nice(SK[id].title)), h('p', null, st.why)),
        n > 1 ? h('div', { className: 'sp-cta' }, h(L.Button, { variant: 'secondary', size: 'sm', href: at ? to(at - 1) : undefined, disabled: at === 0 }, 'Back'), h(L.Button, { variant: 'primary', size: 'sm', href: to(at === n - 1 ? 0 : at + 1) }, at === n - 1 ? 'Start again' : 'Next step')) : null);
    }

    function jobs() {
      return SUITES.map(function (su) { var mine = D.workflows.filter(function (w) { return suiteOfJob(w) === su.id; }); return mine.length ? h('section', { key: su.id, className: 'sp-suite' }, h('header', { style: { '--c': su.color } }, h('h2', null, su.title)), h('div', { className: 'sp-grid' }, mine.map(jobCard))) : null; });
    }

    function job() {
      var w = WF[r.wsel], at = r.step || 0;
      return h('div', { className: 'sp-one' },
        h('div', null, h('p', { className: 'sp-lead' }, w.desc),
          h('ol', { className: 'sp-steps' }, w.steps.map(function (st, i) { return h('li', { key: i, className: i === at ? 'is-on' : undefined }, h('a', { className: 'sp-step', href: '#skill-' + st.skill }, nice(SK[st.skill].title)), h('p', null, st.why)); }))),
        h('aside', { className: 'sp-side', 'aria-label': 'Run this job' }, h('h2', null, 'Ask Claude'), h(CodeBlock, { text: w.prompt, prompt: true }), h('h2', null, 'You give it'), items(w.inputs), h('h2', null, 'You get back'), items(w.outcome)));
    }

    function install() {
      return h(R.Fragment, null,
        h('ol', { className: 'sp-steps sp-wide sp-how' },
          h('li', null, h('strong', null, 'Add Skills Estate to Claude'), h('p', null, 'In the Claude app, open Customize, then Plugins, then Add, and enter mshellman-llc/Skills-Estate. In Claude Code, run this command.'), h(CodeBlock, { text: '/plugin marketplace add mshellman-llc/Skills-Estate' })),
          h('li', null, h('strong', null, 'Install a plugin'), h('p', null, 'Pick the plugins that hold the skills you need. They’re listed below.')),
          h('li', null, h('strong', null, 'Ask for the work'), h('p', null, 'Describe the job in your own words, and Claude picks the skill.'))),
        h('div', { className: 'sp-plugs' }, D.plugins.filter(function (p) { return p.skills.length; }).map(function (p) { return h('section', { key: p.id, id: 'plugin-' + p.id }, h('h2', null, p.id), skillLinks(p.skills.filter(function (id) { return SK[id].kind === 'task'; }))); })));
    }

    var showing = WF[r.wsel || s_hover[0]], ids = showing ? showing.steps.map(function (st) { return st.skill; }) : [], parentId = r.sel && SK[r.sel].modeOf && SK[r.sel].modeOf[0], here = r.sel ? (HOME[r.sel] ? r.sel : parentId) : r.wsel ? ids[r.step || 0] : null;
    var lit = hits ? hits.map(function (s) { return HOME[s.id] ? s.id : s.modeOf ? s.modeOf[0] : ''; }) : r.sel ? (here && (D.pairs || {})[here]) || [] : ids;
    var path = r.sel ? lit.filter(function (id) { return HOME[id] !== HOME[here]; }).map(function (id) { return [here, id]; }) : r.wsel ? [ids[(r.step || 0) - 1], here, ids[(r.step || 0) + 1]].map(function (id, i, a) { return i < 2 && id && a[i + 1] ? [id, a[i + 1], i === 1] : null; }).filter(Boolean) : ids.slice(1).map(function (id, i) { return [ids[i], id]; });
    var one = view === 'skill' || view === 'job';
    return h('div', { ref: root, className: 'se-pub' },
      h('div', { className: 'sp-host' }, h(L.TopBar, { lead: h(L.Breadcrumb, { items: ['Skills Estate'] }) }, h(L.IconButton, { icon: theme === 'dark' ? 'sun' : 'moon', label: theme === 'dark' ? 'Switch to Day' : 'Switch to Night', size: 'sm', onClick: function () { s_theme[1](theme === 'dark' ? 'light' : 'dark'); } }))),
      h('main', { id: 'page', tabIndex: -1 }, h('header', { className: 'llc-feature glow sp-head' + (one ? ' is-one' : '') }, h('div', { className: 'in' },
        h('div', { className: 'sp-top' },
          one ? h('div', { className: 'sp-intro' }, r.sel ? link('#suite-' + suite, SU[suite].title, 'sp-back') : link('#journeys', 'Jobs', 'sp-back'), h('h1', { className: 'sp-title' }, r.sel ? nice(SK[r.sel].title) : WF[r.wsel].title), r.sel ? h('p', null, SK[r.sel].what) : walk())
          : h('div', { className: 'sp-intro' }, h('h1', { className: 'sp-title' }, 'Skills Estate'),
            h('p', null, 'Skills are instructions that teach Claude how to do a job. These cover client and product work, such as scoping a project or planning a sprint.'),
            WF['client-project'] ? h('div', { className: 'sp-cta' }, h(L.Button, { variant: 'secondary', size: 'sm', href: '#workflow-client-project-step-1' }, 'Follow a client project')) : null),
          h(Columns, { suite: r.wsel ? suiteOf(here) : suite, done: r.wsel ? ids.slice(0, r.step || 0) : null, now: here, lit: lit, path: path, pick: pick })),
        nav)),
      h('div', { className: 'sp-body', key: key }, view === 'skills' ? skills() : view === 'skill' ? skill() : view === 'jobs' ? jobs() : view === 'job' ? job() : install())));
  }

  ReactDOM.createRoot(document.getElementById('root')).render(h(D.publicMap ? PublicApp : App));
})();
