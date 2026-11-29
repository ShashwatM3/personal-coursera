import contextlib
import errno
import importlib.util
import io
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server

spec = importlib.util.spec_from_file_location('setup_command', ROOT / 'scripts/setup.py')
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


class LaunchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='launch test ')
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name) / 'stdout.txt'
        self.sockets = []
        self.addCleanup(lambda: [s.close() for s in self.sockets])

    def reserve_ports(self, count):
        for _ in range(30):
            first = socket.socket(); first.bind(('127.0.0.1', 0))
            port = first.getsockname()[1]
            held = [first]
            if port + count > 65535:
                first.close(); continue
            try:
                for candidate in range(port + 1, port + count):
                    sock = socket.socket()
                    try: sock.bind(('127.0.0.1', candidate))
                    except OSError: sock.close(); raise
                    held.append(sock)
                for s in held: s.listen()
                self.sockets.extend(held)
                return port
            except OSError:
                for s in held: s.close()
        self.fail('Could not reserve consecutive test ports')

    def start(self, argv, *, env=None):
        with self.output.open('w') as out:
            self.process = subprocess.Popen(argv, stdout=out, stderr=subprocess.STDOUT, cwd=self.temp.name, env=env)
        self.addCleanup(self.stop)
        for _ in range(100):
            output = self.output.read_text()
            if 'CTRL + C to stop.' in output:
                match = re.search(r'Dashboard launched on (http://127\.0\.0\.1:(\d+)/)', output)
                self.assertIsNotNone(match)
                self.assertIsNone(self.process.poll(), output)
                return match[1], int(match[2])
            if self.process.poll() is not None: self.fail(output)
            time.sleep(.05)
        self.fail('Launcher did not print its foreground startup message')

    def stop(self):
        if hasattr(self, 'process') and self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=5)

    def test_foreground_retries_two_occupied_ports_and_ctrl_c_releases_listener(self):
        preferred = self.reserve_ports(3)
        # Keep two services occupied, but free the third candidate for the dashboard.
        self.sockets.pop().close()
        url, port = self.start([sys.executable, str(ROOT / 'launch.py'), '--port', str(preferred), '--no-open'])
        self.assertEqual(port, preferred + 2)
        import urllib.request
        with urllib.request.urlopen(url + 'api/health', timeout=2) as r:
            self.assertEqual(r.status, 200)
        self.process.send_signal(signal.SIGINT)
        self.assertEqual(self.process.wait(timeout=5), 0)
        self.assertIn('Dashboard stopped.', self.output.read_text())
        with socket.socket() as s: self.assertNotEqual(s.connect_ex(('127.0.0.1', port)), 0)
        with socket.socket() as s: self.assertEqual(s.connect_ex(('127.0.0.1', preferred)), 0)

    def test_all_twenty_occupied_ports_use_os_selected_port(self):
        preferred = self.reserve_ports(20)
        url, port = self.start([sys.executable, str(ROOT / 'launch.py'), '--port', str(preferred), '--no-open'])
        self.assertNotIn(port, range(preferred, preferred + 20))
        self.stop()
        with socket.socket() as s: self.assertNotEqual(s.connect_ex(('127.0.0.1', port)), 0)

    def test_missing_browser_does_not_stop_server(self):
        env = dict(os.environ, ORCA_CLI_COMMAND=str(Path(self.temp.name) / 'missing-orca'))
        url, port = self.start([sys.executable, str(ROOT / 'launch.py'), '--port', '0'], env=env)
        import urllib.request
        with urllib.request.urlopen(url + 'api/health', timeout=2) as r: self.assertEqual(r.status, 200)
        self.assertIsNone(self.process.poll())
        self.assertIn('Orca could not open', self.output.read_text())

    def test_non_collision_bind_errors_are_not_hidden(self):
        with patch.object(server, 'ThreadingHTTPServer', side_effect=PermissionError(errno.EACCES, 'denied')) as bind:
            with self.assertRaises(PermissionError): server.bind_server(8764)
        self.assertEqual(bind.call_count, 1)

    def test_windows_installer_writes_a_foreground_cmd_launcher(self):
        home = Path(self.temp.name)
        with patch.object(setup.Path, 'home', return_value=home), patch.object(setup, 'os', SimpleNamespace(name='nt')), patch.object(setup, 'discover', return_value={}), patch.object(sys, 'argv', ['setup.py', '--install-command']), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            setup.main()
        command = home / '.local/bin/coursera-dashboard.cmd'
        content = command.read_text()
        self.assertIn('"' + sys.executable + '"', content)
        self.assertIn('"' + str(ROOT / 'launch.py') + '" %*', content)
        self.assertNotIn('start ', content.lower())

    def test_installed_command_runs_outside_repo_and_preserves_existing_command(self):
        home = Path(self.temp.name)
        with patch.object(setup.Path, 'home', return_value=home), patch.object(setup, 'discover', return_value={}), patch.object(sys, 'argv', ['setup.py', '--install-command']), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            setup.main()
        command = home / '.local/bin/coursera-dashboard'
        self.assertTrue(os.access(command, os.X_OK))
        url, port = self.start([str(command), '--port', '0', '--no-open'])
        self.stop()
        command.write_text('existing unrelated command')
        with patch.object(setup.Path, 'home', return_value=home), patch.object(setup, 'discover', return_value={}), patch.object(sys, 'argv', ['setup.py', '--install-command']):
            with self.assertRaisesRegex(SystemExit, 'already exists'): setup.main()
        self.assertEqual(command.read_text(), 'existing unrelated command')


if __name__ == '__main__': unittest.main()
