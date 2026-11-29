#!/usr/bin/env python3
"""Launch this checkout without replacing another dashboard's server or command."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--course')
    parser.add_argument('--port', type=int, default=int(os.environ.get('COURSERA_DASHBOARD_PORT', '8764')))
    parser.add_argument('--no-open', action='store_true')
    args = parser.parse_args()
    if args.course:
        from library import get_course
        get_course(args.course)
    base = f'http://127.0.0.1:{args.port}'
    def ready():
        try:
            with urllib.request.urlopen(base + '/api/health', timeout=1) as response:
                data = json.load(response)
                return data.get('app') == 'personal-coursera' and data.get('root') == str(ROOT)
        except (OSError, ValueError):
            return False
    if not ready():
        with socket.socket() as sock:
            if sock.connect_ex(('127.0.0.1', args.port)) == 0:
                sys.exit(f'Port {args.port} belongs to another service. Use --port with a free port.')
        logs = ROOT / '.runs'; logs.mkdir(exist_ok=True)
        with (logs / 'server.log').open('a') as log:
            p = subprocess.Popen([sys.executable, str(ROOT / 'server.py'), '--port', str(args.port)], cwd=ROOT,
                                 stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            (logs / f'server-{args.port}.pid').write_text(str(p.pid))
        for _ in range(50):
            if ready():
                break
            if p.poll() is not None:
                sys.exit('Server failed. Check .runs/server.log.')
            time.sleep(.2)
        else:
            p.terminate()
            sys.exit('Server did not become ready. Check .runs/server.log.')
    url = base + (f'/courses/{args.course}/' if args.course else '/')
    print(url)
    if not args.no_open:
        command = os.environ.get('ORCA_CLI_COMMAND', 'orca-dev' if os.environ.get('ORCA_DEV_REPO_ROOT') else 'orca')
        try:
            subprocess.run([command, 'tab', 'create', '--url', url, '--json'], check=True)
        except (OSError, subprocess.CalledProcessError):
            sys.exit('The dashboard is running. Orca could not open it; the URL is shown above.')


if __name__ == '__main__':
    main()
