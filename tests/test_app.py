import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import library
import chat
import providers
import server
from http.server import ThreadingHTTPServer


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / (name + '.py'))
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
    return result


def fixture(root):
    folder = root / 'courses' / 'example'
    folder.mkdir(parents=True)
    import shutil
    shutil.copytree(ROOT / 'courses/example', folder, dirs_exist_ok=True)
    (root / 'web').mkdir()
    for file in ('course.html', 'index.html'):
        shutil.copyfile(ROOT / 'web' / file, root / 'web' / file)
    return folder


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name); self.folder = fixture(self.root)
        self.addCleanup(self.tmp.cleanup)

    def test_pending_media_and_stable_ids(self):
        before = library.get_course('example', self.root).course()
        (self.folder / 'media/M1-video.mp4').write_bytes(b'fake')
        after = library.get_course('example', self.root).course()
        self.assertEqual([i['id'] for i in before['parts'][0]['modules'][0]['items']], ['M1-reading', 'M1-quiz'])
        self.assertEqual([i['id'] for i in after['parts'][0]['modules'][0]['items']], ['M1-video', 'M1-reading', 'M1-quiz'])

    def test_duplicate_ids_and_traversal_rejected(self):
        course = library.get_course('example', self.root)
        course.data['parts'][0]['modules'][0]['items'][1]['id'] = 'M1-video'
        with self.assertRaises(ValueError): course.validate()
        for path in ('../config.local.json', '/etc/passwd'):
            with self.assertRaises(ValueError): library.safe_file(self.folder, path)
        outside = self.root / 'private.txt'; outside.write_text('secret')
        (self.folder / 'escape.txt').symlink_to(outside)
        with self.assertRaises(ValueError): library.safe_file(self.folder, 'escape.txt')

    def test_import_refuses_overwrite_and_preserves_ids(self):
        tool = module('course')
        source = self.root / 'clip.mp4'; source.write_bytes(b'fixture-media')
        ts = self.root / 'speech.json'; ts.write_text(json.dumps({'segments': [{'start': 0, 'end': 4, 'text': 'Speech'}]}))
        with patch.object(library, 'ROOT', self.root):
            # get_course's default root is bound at definition; pass the test root explicitly.
            with patch.object(library, 'get_course', side_effect=lambda slug: library.Course(self.folder)):
                target = tool.import_media('example', 'M1-video', source, ts, 1)
                self.assertEqual(target.read_bytes(), b'fixture-media')
                with self.assertRaises(ValueError): tool.import_media('example', 'M1-video', source, minutes=1)
        manifest = library.Course(self.folder)
        self.assertEqual(manifest.data['parts'][0]['modules'][0]['items'][0]['id'], 'M1-video')
        self.assertIn('transcript_times', manifest.course()['parts'][0]['modules'][0]['items'][0])

    def test_transcript_invalid_times(self):
        for times in [(-1, 4), (4, 4), (float('nan'), 4)]:
            path = self.root / 'speech.json'; path.write_text(json.dumps({'segments': [{'start': times[0], 'end': times[1], 'text': 'x'}]}))
            with self.assertRaises(ValueError): library.transcript(path)


class HttpTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name); self.folder = fixture(self.root)
        (self.folder / 'media/M1-video.mp4').write_bytes(b'0123456789')
        self.patches = [patch.object(server, 'ROOT', self.root), patch.object(library, 'get_course', side_effect=lambda slug: library.Course(self.root / 'courses' / slug)), patch.object(library, 'catalog', side_effect=lambda: [{'slug': 'example'}])]
        for p in self.patches: p.start()
        self.http = ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True); self.thread.start()
        self.base = f'http://127.0.0.1:{self.http.server_port}'
        self.addCleanup(self.cleanup)

    def cleanup(self):
        self.http.shutdown(); self.http.server_close(); self.thread.join()
        for p in self.patches: p.stop()
        self.tmp.cleanup()

    def req(self, path, body=None, headers=None, method=None):
        h = dict(headers or {})
        data = None if body is None else json.dumps(body).encode()
        if data is not None: h['Content-Type'] = 'application/json'
        request = urllib.request.Request(self.base + path, data=data, headers=h, method=method)
        try:
            with urllib.request.urlopen(request) as response: return response.status, response.read(), response.headers
        except urllib.error.HTTPError as response: return response.code, response.read(), response.headers

    def test_state_persisted_and_private_routes_blocked(self):
        path = '/courses/example/api/state'
        self.assertEqual(self.req(path, {'key': 'done:M1-reading', 'value': True})[0], 200)
        self.assertTrue(json.loads(self.req(path)[1])['done:M1-reading'])
        self.assertTrue((self.root / '.state/example.json').exists())
        for p in ('/config.local.json', '/courses/example/files/course.json', '/courses/example/files/../../config.local.json', '/.state/example.json'):
            self.assertEqual(self.req(p)[0], 404)
        self.assertEqual(self.req(path, {'key': 'done:x', 'value': True}, {'Origin': 'https://evil.test'})[0], 403)
        self.assertEqual(self.req('/', headers={'Host': 'evil.test'})[0], 403)
        self.assertEqual(self.req(path, {'key': 'unknown', 'value': True})[0], 400)

    def test_ranges_seek_suffix_head_invalid(self):
        p = '/courses/example/media/M1-video.mp4'
        for value, expected in [('bytes=2-5', b'2345'), ('bytes=-3', b'789'), ('bytes=8-', b'89')]:
            code, body, h = self.req(p, headers={'Range': value}); self.assertEqual(code, 206); self.assertEqual(body, expected)
        for value in ('bytes=20-', 'bytes=5-2', 'bytes=abc-', 'bytes=-0', 'bytes=0-1,3-4'):
            self.assertEqual(self.req(p, headers={'Range': value})[0], 416)
        self.assertEqual(self.req(p, method='HEAD')[1], b'')

    def test_course_prefixes_files_and_unconnected_ai(self):
        data = json.loads(self.req('/courses/example/api/course')[1])
        self.assertEqual(data['parts'][0]['modules'][0]['items'][0]['src'], '/courses/example/media/M1-video.mp4')
        self.assertEqual(self.req('/courses/example/files/lessons/M1.md')[0], 200)
        with patch.object(providers, 'config', return_value={'ai': []}):
            code, body, _ = self.req('/courses/example/api/quiz/check', {'module': 'M1', 'item': 'M1-quiz', 'question': 0, 'answer': 'My answer'})
            self.assertEqual(code, 503); self.assertIn('not connected', json.loads(body)['error'])


class ProviderTests(unittest.TestCase):
    def test_fallback_and_subscription_env(self):
        choices = [{'type': 'codex', 'command': ['codex'], 'name': 'primary'}, {'type': 'claude', 'command': ['claude'], 'name': 'backup'}]
        seen = []
        def fake(argv, **kw):
            if argv[1:] == ['login', 'status']: return 0, 'Logged in using ChatGPT', ''
            if argv[1:] == ['auth', 'status', '--json']: return 0, json.dumps({'loggedIn': True, 'authMethod': 'claude.ai'}), ''
            seen.append((argv, kw))
            return (1, '', 'limit') if argv[0] == 'codex' else (0, json.dumps({'result': 'Answer', 'is_error': False}), '')
        with patch.object(providers, 'config', return_value={'ai': choices}), patch.object(providers.shutil, 'which', side_effect=lambda c: c), patch.object(providers, 'run', side_effect=fake), patch.dict('os.environ', {'OPENAI_API_KEY': 'secret', 'ANTHROPIC_API_KEY': 'secret'}):
            result, code = providers.complete('system', [{'role': 'user', 'content': 'question'}])
        self.assertEqual(code, 200); self.assertEqual(result['provider'], 'backup')
        self.assertNotIn('OPENAI_API_KEY', seen[0][1]['env']); self.assertNotIn('ANTHROPIC_API_KEY', seen[1][1]['env'])
        self.assertIn('--ignore-user-config', seen[0][0]); self.assertIn('--strict-mcp-config', seen[1][0]); self.assertIn('', seen[1][0])
        self.assertIn('mcp_servers={}', seen[0][0])

    def test_api_authenticated_command_does_not_start_model(self):
        choice = {'type': 'codex', 'command': ['codex']}
        calls = []
        def fake(argv, **kw):
            calls.append(argv)
            return 0, 'Logged in using an API key', ''
        with patch.object(providers, 'config', return_value={'ai': [choice]}), patch.object(providers.shutil, 'which', return_value='codex'), patch.object(providers, 'run', side_effect=fake):
            result, code = providers.complete('system', [{'role': 'user', 'content': 'question'}])
        self.assertEqual(code, 503)
        self.assertEqual(calls, [['codex', 'login', 'status']])

    def test_quiz_uses_exact_item_and_reference(self):
        class App:
            COURSE = {'parts': [{'modules': [{'id': 'M1', 'title': 'Module', 'items': [{'id': 'read', 'type': 'reading', 'md': 'Ground truth'}, {'id': 'q1', 'type': 'quiz', 'quiz': [{'q': 'first', 'a': 'first answer'}]}, {'id': 'q2', 'type': 'quiz', 'quiz': [{'q': 'second', 'a': 'second answer'}]}]}]}]}
        with patch.object(chat, 'complete', return_value=({'reply': json.dumps({'verdict': 'correct', 'feedback': 'Good explanation.'})}, 200)) as fake:
            result, code = chat.check_answer(App(), {'module': 'M1', 'item': 'q2', 'question': 0, 'answer': 'student'})
        self.assertEqual(code, 200); self.assertIn('Ground truth', fake.call_args.args[0]); self.assertIn('second answer', fake.call_args.args[1][0]['content'])

    def test_owned_process_timeout(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            providers.run([sys.executable, '-c', 'import time; time.sleep(10)'], timeout=.05)


class AuthTests(unittest.TestCase):
    def test_cookie_filter_and_private_profile_format(self):
        tool = module('import_auth')
        cookies = [{'domain': '.google.com', 'name': name, 'value': 'fake'} for name in ('SID', '__Secure-1PSIDTS')]
        cookies.append({'domain': '.evilgoogle.com', 'name': 'bad', 'value': 'bad'})
        data = tool.storage(cookies, 'test@example.com', 0)
        self.assertEqual(len(data['cookies']), 2); self.assertEqual(data['notebooklm']['account']['email'], 'test@example.com')
        with self.assertRaises(ValueError): tool.storage([], 'test@example.com', 0)


if __name__ == '__main__': unittest.main()
