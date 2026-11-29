#!/usr/bin/env python3
"""Machine discovery and installation of the required dashboard command."""
import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from providers import run


def discover():
    found = []
    names = {'codex', 'claude', 'devin'}
    for directory in os.environ.get('PATH', '').split(os.pathsep):
        if not directory:
            continue
        try:
            for path in Path(directory).iterdir():
                if path.name.startswith(('codex-', 'claude-', 'devin-')) and path.is_file() and os.access(path, os.X_OK):
                    names.add(path.name)
        except OSError:
            pass
    for name in sorted(names):
        executable = shutil.which(name)
        if not executable:
            continue
        kind = name.split('-')[0]
        state = 'installed; authentication not checked'
        if name == 'codex' or name == 'claude':
            args = ['login', 'status'] if kind == 'codex' else ['auth', 'status', '--json']
            try:
                env = dict(os.environ)
                for key in ('OPENAI_API_KEY', 'ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN'):
                    env.pop(key, None)
                code, out, err = run([executable] + args, timeout=15, env=env)
                if kind == 'claude':
                    data = json.loads(out)
                    state = 'authenticated (' + str(data.get('authMethod', 'unknown method')) + ')' if data.get('loggedIn') else 'not authenticated'
                else:
                    state = 'authenticated (ChatGPT)' if code == 0 and 'chatgpt' in (out + err).lower() else 'authenticated (API or custom provider; verify billing)' if code == 0 else 'not authenticated'
            except (OSError, ValueError, subprocess.TimeoutExpired):
                state = 'authentication status unavailable'
        found.append({'name': name, 'type': kind, 'command': [executable], 'status': state, 'inline_tutor': kind in ('codex', 'claude')})
    return {'python': sys.version.split()[0], 'agents': found, 'notebooklm': shutil.which('notebooklm'), 'ffprobe': shutil.which('ffprobe'), 'ffmpeg': shutil.which('ffmpeg'), 'orca': shutil.which(os.environ.get('ORCA_CLI_COMMAND', 'orca'))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--init', action='store_true')
    parser.add_argument('--install-command', action='store_true')
    parser.add_argument('--name', default='coursera-dashboard')
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        sys.exit('Python 3.10 or newer is required.')
    if args.init:
        target = ROOT / 'config.local.json'
        if not target.exists():
            with target.open('x') as f:
                f.write((ROOT / 'config.example.json').read_text())
            target.chmod(0o600)
    if args.install_command:
        if args.name not in ('coursera-dashboard', 'personal-coursera'):
            sys.exit('Use coursera-dashboard or personal-coursera for the command name.')
        directory = Path.home() / '.local/bin'; directory.mkdir(parents=True, exist_ok=True)
        path = directory / (args.name + '.cmd' if os.name == 'nt' else args.name)
        if os.name == 'nt':
            python = sys.executable.replace('%', '%%')
            launcher = str(ROOT / 'launch.py').replace('%', '%%')
            content = f'@echo off\n"{python}" "{launcher}" %*\n'
        else:
            content = '#!/bin/sh\nexec ' + shlex.quote(sys.executable) + ' ' + shlex.quote(str(ROOT / 'launch.py')) + ' "$@"\n'
        if path.exists() or path.is_symlink():
            if path.read_text() != content:
                sys.exit(f'{args.name} already exists and was preserved. Use --name personal-coursera or python launch.py.')
        else:
            with path.open('x') as f:
                f.write(content)
            path.chmod(0o755)
        print(f'Launcher: {path}. Its directory must be on PATH.', file=sys.stderr)
    print(json.dumps(discover(), indent=2))


if __name__ == '__main__':
    main()
