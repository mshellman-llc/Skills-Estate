#!/usr/bin/env python3
"""Install the writing check, hook and gate command on this computer.

    install_local.py [--git-hooks] [--services] [--watch DIR] [--sync-corrections] [--cost-weekly DIR] [--dry]

Copies check.py, extract_review_text.py, hook.py, writing_system.py,
check_selection.py, gate_watch.py, review_policy.py, rendered_read_guard.py, sync_corrections.py and
writing_cost.py to ~/.agents/writing/bin with a manifest of their sha256, so
the hooks keep working whichever branch the repository has checked out. Writes
gate.json there when none exists, and the gate command for Claude Code
(~/.claude/commands/gate.md) and Codex (~/.codex/prompts/gate.md). When the
publish-content skill sits beside this one, its evidence_scan.py is copied too,
for the gate's check on client and public pieces.

--git-hooks  installs a hook folder whose every hook runs the repository's own hook
             first, then checks commit messages, and sets git's global
             core.hooksPath to it. Refuses when a global core.hooksPath is already set.
--services   builds the "Check writing" Services menu action in ~/Library/Services.
--watch DIR  installs a launchd agent that runs gate_watch.py whenever DIR changes,
             and every 15 minutes, so each file that lands there gets the full review.
--sync-corrections
             installs a launchd agent that runs sync_corrections.py --apply when it
             loads and every day at 06:00, so writing corrections saved in the Hub
             reach corrections.md. Run sync_corrections.py --seed ID ... once for
             corrections copied by hand before the first run; it saves the IDs
             without --apply.
--cost-weekly DIR
             installs a launchd agent that runs writing_system.py cost every Monday at
             07:00 for the seven days before, and writes <since>-writing-cost-week.json
             into DIR. The record stays on the Mac; saving it to the Hub is a separate step.

The delegation guard is registered in both hosts while preserving other hooks.
The publish check needs a separate PreToolUse entry in ~/.claude/settings.json with the matcher
"Artifact|mcp__.*[Pp]ublish.*" that runs hook.py --tool claude-code.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
HOME = Path.home()
BIN = HOME / '.agents' / 'writing' / 'bin'
FILES = ['review_policy.py', 'check.py', 'extract_review_text.py', 'hook.py', 'writing_system.py', 'check_selection.py', 'gate_watch.py',
         'rendered_read_guard.py', 'sync_corrections.py', 'writing_cost.py']
WATCH_LABEL = 'com.mshellman.writing-gate-watch'
SYNC_LABEL = 'com.mshellman.writing-corrections-sync'
COST_LABEL = 'com.mshellman.writing-cost-week'
EVIDENCE_SCAN = SKILL.parent / 'publish-content' / 'scripts' / 'evidence_scan.py'
HOOK_NAMES = ['applypatch-msg', 'pre-applypatch', 'post-applypatch', 'pre-commit', 'pre-merge-commit',
              'prepare-commit-msg', 'commit-msg', 'post-commit', 'pre-rebase', 'post-checkout', 'post-merge',
              'pre-push', 'post-rewrite', 'pre-auto-gc']
DISPATCH = r'''#!/bin/sh
# Installed by the writing skill. Runs the repository's own hook of the same name, then checks commit messages.
name=$(basename "$0")
gitdir=$(git rev-parse --git-common-dir 2>/dev/null) || exit 0
own="$gitdir/hooks/$name"
if [ -x "$own" ]; then
  "$own" "$@" || exit $?
fi
if [ "$name" = "commit-msg" ] && [ -z "$WRITING_SKIP_COMMIT_CHECK" ]; then
  out=$(/usr/bin/env python3 "$HOME/.agents/writing/bin/check.py" --file "$1" --register commit --json 2>/dev/null)
  status=$(printf '%s' "$out" | /usr/bin/env python3 -c 'import json,sys
try: print(json.load(sys.stdin).get("status",""))
except Exception: print("")')
  if [ "$status" = "fail" ]; then
    printf '%s' "$out" | /usr/bin/env python3 -c 'import json,sys
d=json.load(sys.stdin)
print("The commit message breaks the writing rules. Rewrite these lines:")
for h in d.get("findings", [])[:10]: print("  -", h.get("text"), "(" + str(h.get("rule")) + "):", h.get("fix", ""))'
    exit 1
  fi
fi
exit 0
'''


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def commit():
    out = subprocess.run(['git', '-C', str(SKILL), 'rev-parse', 'HEAD'], capture_output=True, text=True)
    return out.stdout.strip()


def install_bin(dry):
    BIN.mkdir(parents=True, exist_ok=True)
    manifest = {'source': str(HERE), 'commit': commit(), 'files': {}}
    for name in FILES:
        src = HERE / name
        if not dry:
            shutil.copy2(src, BIN / name)
        manifest['files'][name] = sha(src)
    if EVIDENCE_SCAN.is_file():
        if not dry:
            shutil.copy2(EVIDENCE_SCAN, BIN / EVIDENCE_SCAN.name)
        manifest['files'][EVIDENCE_SCAN.name] = sha(EVIDENCE_SCAN)
    if not dry:
        (BIN / 'MANIFEST.json').write_text(json.dumps(manifest, indent=1) + '\n')
        gate = BIN.parent / 'gate.json'
        if not gate.exists():
            sys.path.insert(0, str(HERE))
            import hook
            gate.write_text(json.dumps(hook.DEFAULT_GATE, indent=1) + '\n')
    return manifest


def install_commands(dry):
    text = (SKILL / 'assets' / 'gate-command.md').read_text(encoding='utf-8')
    targets = [HOME / '.claude' / 'commands' / 'gate.md', HOME / '.codex' / 'prompts' / 'gate.md']
    for target in targets:
        if not dry:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding='utf-8')
    return [str(t) for t in targets]


def install_host_hooks(dry):
    matcher = 'Agent|Task|.*spawn_agent|Bash|.*exec_command|shell|local_shell'
    targets = [(HOME / '.claude' / 'settings.json', 'claude-code'), (HOME / '.codex' / 'hooks.json', 'codex')]
    changed = []
    for path, host in targets:
        data = json.loads(path.read_text()) if path.exists() else {}
        groups = data.setdefault('hooks', {}).setdefault('PreToolUse', [])
        command = f'/usr/bin/python3 {BIN / "hook.py"} --tool {host}'
        # Preserve unrelated hooks and register the delegation guard exactly once.
        entry = {'matcher': matcher, 'hooks': [{'type': 'command', 'command': command, 'timeout': 10}]}
        if entry not in groups:
            groups.append(entry)
            if not dry:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(data, indent=2) + '\n')
            changed.append(str(path))
    return changed


def install_git_hooks(dry):
    current = subprocess.run(['git', 'config', '--global', '--get', 'core.hooksPath'], capture_output=True,
                             text=True).stdout.strip()
    folder = BIN.parent / 'git-hooks'
    if current and Path(current).expanduser() != folder:
        sys.exit(f'global core.hooksPath is already {current}; not replacing it')
    if not dry:
        folder.mkdir(parents=True, exist_ok=True)
        dispatch = folder / 'dispatch'
        dispatch.write_text(DISPATCH)
        dispatch.chmod(0o755)
        for name in HOOK_NAMES:
            link = folder / name
            if link.exists() or link.is_symlink():
                link.unlink()
            link.symlink_to('dispatch')
        subprocess.run(['git', 'config', '--global', 'core.hooksPath', str(folder)], check=True)
    return str(folder)


def workflow_plist(command):
    ids = [str(uuid.uuid4()).upper() for _ in range(3)]
    esc = command.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>AMApplicationBuild</key><string>523</string>
	<key>AMApplicationVersion</key><string>2.10</string>
	<key>AMDocumentVersion</key><string>2</string>
	<key>actions</key>
	<array>
		<dict>
			<key>action</key>
			<dict>
				<key>AMAccepts</key>
				<dict><key>Container</key><string>List</string><key>Optional</key><true/>
				<key>Types</key><array><string>com.apple.cocoa.string</string></array></dict>
				<key>AMActionVersion</key><string>2.0.3</string>
				<key>AMApplication</key><array><string>Automator</string></array>
				<key>AMParameterProperties</key>
				<dict><key>COMMAND_STRING</key><dict/><key>CheckedForUserDefaultShell</key><dict/>
				<key>inputMethod</key><dict/><key>shell</key><dict/><key>source</key><dict/></dict>
				<key>AMProvides</key>
				<dict><key>Container</key><string>List</string>
				<key>Types</key><array><string>com.apple.cocoa.string</string></array></dict>
				<key>ActionBundlePath</key><string>/System/Library/Automator/Run Shell Script.action</string>
				<key>ActionName</key><string>Run Shell Script</string>
				<key>ActionParameters</key>
				<dict><key>COMMAND_STRING</key><string>{esc}</string>
				<key>CheckedForUserDefaultShell</key><true/>
				<key>inputMethod</key><integer>0</integer>
				<key>shell</key><string>/bin/zsh</string>
				<key>source</key><string></string></dict>
				<key>BundleIdentifier</key><string>com.apple.RunShellScript</string>
				<key>CFBundleVersion</key><string>2.0.3</string>
				<key>CanShowSelectedItemsWhenRun</key><false/>
				<key>CanShowWhenRun</key><true/>
				<key>Category</key><array><string>AMCategoryUtilities</string></array>
				<key>Class Name</key><string>RunShellScriptAction</string>
				<key>InputUUID</key><string>{ids[0]}</string>
				<key>Keywords</key><array><string>Shell</string><string>Script</string></array>
				<key>OutputUUID</key><string>{ids[1]}</string>
				<key>UUID</key><string>{ids[2]}</string>
				<key>UnlocalizedApplications</key><array><string>Automator</string></array>
				<key>arguments</key><dict/>
				<key>isViewVisible</key><integer>1</integer>
				<key>location</key><string>309.5:253.0</string>
			</dict>
			<key>isViewVisible</key><integer>1</integer>
		</dict>
	</array>
	<key>connectors</key><dict/>
	<key>workflowMetaData</key>
	<dict>
		<key>serviceInputTypeIdentifier</key><string>com.apple.Automator.text</string>
		<key>serviceOutputTypeIdentifier</key><string>com.apple.Automator.nothing</string>
		<key>serviceProcessesInput</key><integer>0</integer>
		<key>workflowTypeIdentifier</key><string>com.apple.Automator.servicesMenu</string>
	</dict>
</dict>
</plist>
'''


INFO_PLIST = '''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>NSServices</key>
	<array>
		<dict>
			<key>NSMenuItem</key><dict><key>default</key><string>Check writing</string></dict>
			<key>NSMessage</key><string>runWorkflowAsService</string>
			<key>NSSendTypes</key><array><string>public.utf8-plain-text</string></array>
		</dict>
	</array>
</dict>
</plist>
'''


def install_services(dry):
    target = HOME / 'Library' / 'Services' / 'Check writing.workflow'
    if not dry:
        contents = target / 'Contents'
        contents.mkdir(parents=True, exist_ok=True)
        command = '/usr/bin/env python3 "$HOME/.agents/writing/bin/check_selection.py"'
        (contents / 'document.wflow').write_text(workflow_plist(command), encoding='utf-8')
        (contents / 'Info.plist').write_text(INFO_PLIST, encoding='utf-8')
        subprocess.run(['/System/Library/CoreServices/pbs', '-update'], capture_output=True)
    return str(target)


# macOS grants network-volume access per program. launchd starts the watcher through node, which the
# Knowledge Hub already runs under, so the Python child inherits the access node was given.
NODE = shutil.which('node') or str(HOME / '.local' / 'bin' / 'node')
LAUNCH_JS = ("const r=require('child_process').spawnSync('/usr/bin/python3',[process.argv[1],'--folder',"
             "process.argv[2]],{stdio:'inherit'});process.exit(r.status??1)")


def install_watch(folder, dry):
    folder = Path(folder).expanduser()
    plist = HOME / 'Library' / 'LaunchAgents' / f'{WATCH_LABEL}.plist'
    logs = HOME / '.agents' / 'writing'
    body = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>Label</key><string>{WATCH_LABEL}</string>
	<key>ProgramArguments</key>
	<array>
		<string>{NODE}</string>
		<string>-e</string>
		<string>{LAUNCH_JS}</string>
		<string>{BIN / 'gate_watch.py'}</string>
		<string>{folder}</string>
	</array>
	<key>WatchPaths</key><array><string>{folder}</string></array>
	<key>StartInterval</key><integer>900</integer>
	<key>ThrottleInterval</key><integer>30</integer>
	<key>StandardOutPath</key><string>{logs / 'gate-watch.out'}</string>
	<key>StandardErrorPath</key><string>{logs / 'gate-watch.err'}</string>
</dict>
</plist>
'''
    if not dry:
        folder.mkdir(parents=True, exist_ok=True)
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_text(body, encoding='utf-8')
        domain = f'gui/{subprocess.run(["id", "-u"], capture_output=True, text=True).stdout.strip()}'
        subprocess.run(['launchctl', 'bootout', domain, str(plist)], capture_output=True)
        subprocess.run(['launchctl', 'bootstrap', domain, str(plist)], capture_output=True)
    return {'plist': str(plist), 'folder': str(folder)}


SYNC_JS = ("const r=require('child_process').spawnSync('/usr/bin/python3',process.argv.slice(1),"
           "{stdio:'inherit'});process.exit(r.status??1)")


def install_sync(dry):
    plist = HOME / 'Library' / 'LaunchAgents' / f'{SYNC_LABEL}.plist'
    logs = HOME / '.agents' / 'writing'
    body = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>Label</key><string>{SYNC_LABEL}</string>
	<key>ProgramArguments</key>
	<array>
		<string>{NODE}</string>
		<string>-e</string>
		<string>{SYNC_JS}</string>
		<string>{BIN / 'sync_corrections.py'}</string>
		<string>--apply</string>
	</array>
	<key>RunAtLoad</key><true/>
	<key>StartCalendarInterval</key><dict><key>Hour</key><integer>6</integer><key>Minute</key><integer>0</integer></dict>
	<key>StandardOutPath</key><string>{logs / 'corrections-sync.out'}</string>
	<key>StandardErrorPath</key><string>{logs / 'corrections-sync.err'}</string>
</dict>
</plist>
'''
    if not dry:
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_text(body, encoding='utf-8')
        domain = f'gui/{subprocess.run(["id", "-u"], capture_output=True, text=True).stdout.strip()}'
        subprocess.run(['launchctl', 'bootout', domain, str(plist)], capture_output=True)
        subprocess.run(['launchctl', 'bootstrap', domain, str(plist)], capture_output=True)
    return {'plist': str(plist), 'body': body} if dry else {'plist': str(plist)}


def install_cost(folder, dry):
    plist = HOME / 'Library' / 'LaunchAgents' / f'{COST_LABEL}.plist'
    logs = HOME / '.agents' / 'writing'
    folder = Path(folder).expanduser().resolve()
    body = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>Label</key><string>{COST_LABEL}</string>
	<key>ProgramArguments</key>
	<array>
		<string>{NODE}</string>
		<string>-e</string>
		<string>{SYNC_JS}</string>
		<string>{BIN / 'writing_system.py'}</string>
		<string>cost</string>
		<string>--out-dir</string>
		<string>{folder}</string>
	</array>
	<key>StartCalendarInterval</key><dict><key>Weekday</key><integer>1</integer><key>Hour</key><integer>7</integer><key>Minute</key><integer>0</integer></dict>
	<key>StandardOutPath</key><string>{logs / 'cost-week.out'}</string>
	<key>StandardErrorPath</key><string>{logs / 'cost-week.err'}</string>
</dict>
</plist>
'''
    if not dry:
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_text(body, encoding='utf-8')
        domain = f'gui/{subprocess.run(["id", "-u"], capture_output=True, text=True).stdout.strip()}'
        subprocess.run(['launchctl', 'bootout', domain, str(plist)], capture_output=True)
        subprocess.run(['launchctl', 'bootstrap', domain, str(plist)], capture_output=True)
    return {'plist': str(plist), 'body': body} if dry else {'plist': str(plist), 'folder': str(folder)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--git-hooks', action='store_true')
    ap.add_argument('--services', action='store_true')
    ap.add_argument('--watch', metavar='DIR')
    ap.add_argument('--sync-corrections', action='store_true')
    ap.add_argument('--cost-weekly', metavar='DIR')
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args(argv)
    report = {'bin': install_bin(args.dry), 'commands': install_commands(args.dry),
              'host_hooks': install_host_hooks(args.dry)}
    if args.git_hooks:
        report['git_hooks'] = install_git_hooks(args.dry)
    if args.services:
        report['services'] = install_services(args.dry)
    if args.watch:
        report['watch'] = install_watch(args.watch, args.dry)
    if args.sync_corrections:
        report['sync_corrections'] = install_sync(args.dry)
    if args.cost_weekly:
        report['cost_weekly'] = install_cost(args.cost_weekly, args.dry)
    print(json.dumps(report, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
