#!/usr/bin/env python3
"""Run this checkout in the foreground until Ctrl+C."""
import argparse
import os
import signal
import subprocess
import sys

from server import bind_server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--course')
    parser.add_argument('--port', type=int, default=int(os.environ.get('COURSERA_DASHBOARD_PORT', '8764')))
    parser.add_argument('--no-open', action='store_true')
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error('Port must be between 0 and 65535.')
    if args.course:
        from library import get_course
        get_course(args.course)
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt))
    try:
        with bind_server(args.port) as server:
            url = f'http://127.0.0.1:{server.server_port}/' + (f'courses/{args.course}/' if args.course else '')
            print(f'Dashboard launched on {url}\nCTRL + C to stop.', flush=True)
            if not args.no_open:
                command = os.environ.get('ORCA_CLI_COMMAND', 'orca-dev' if os.environ.get('ORCA_DEV_REPO_ROOT') else 'orca-ide' if sys.platform.startswith('linux') else 'orca')
                try:
                    subprocess.run([command, 'tab', 'create', '--url', url, '--json'], check=True,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
                except (OSError, subprocess.SubprocessError):
                    print('Orca could not open the dashboard. The URL above is available.', flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        print('\nDashboard stopped.', flush=True)
    except OSError as exc:
        sys.exit(f'Could not launch the dashboard: {exc}')


if __name__ == '__main__':
    main()
