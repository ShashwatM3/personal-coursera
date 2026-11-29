#!/usr/bin/env python3
"""Loopback-only course dashboard; only manifest-listed course files are served."""
import errno
import json
import mimetypes
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import captions
import chat
import library

ROOT = library.ROOT
STATE_LOCK = threading.Lock()
MAX_BODY = 200000


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def trusted(self):
        host = self.headers.get('Host', '')
        origin = self.headers.get('Origin')
        return (host in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}')
                and (origin is None or origin == 'http://' + host)
                and self.headers.get('Sec-Fetch-Site') not in ('cross-site', 'same-site'))

    def json(self, data, code=200):
        self.bytes(json.dumps(data).encode(), 'application/json; charset=utf-8', code)

    def bytes(self, data, kind, code=200):
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; media-src 'self'; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def file(self, path):
        if not path.is_file():
            return self.json({'error': 'File unavailable.'}, 404)
        size = path.stat().st_size
        start, end, code = 0, size - 1, 200
        value = self.headers.get('Range')
        if value:
            match = re.fullmatch(r'bytes=(\d*)-(\d*)', value)
            try:
                if not match or not any(match.groups()) or size == 0:
                    raise ValueError()
                a, b = match.groups()
                start = int(a) if a else max(0, size - int(b))
                end = min(int(b), end) if a and b else end
                if start > end or start >= size:
                    raise ValueError()
                code = 206
            except ValueError:
                self.send_response(416)
                self.send_header('Content-Range', f'bytes */{size}')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
        self.send_response(code)
        kind = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
        if path.suffix == '.m4a':
            kind = 'audio/mp4'
        if path.suffix in ('.md', '.txt'):
            kind = 'text/plain; charset=utf-8'
        if path.suffix == '.woff2':
            kind = 'font/woff2'
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(max(0, end - start + 1)))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('X-Content-Type-Options', 'nosniff')
        if code == 206:
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.end_headers()
        if self.command == 'HEAD':
            return
        with path.open('rb') as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(65536, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    def body(self):
        if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            raise ValueError('Send application/json.')
        size = int(self.headers.get('Content-Length', '0'))
        if not 0 < size <= MAX_BODY:
            raise ValueError('Request is empty or too large.')
        body = json.loads(self.rfile.read(size))
        if not isinstance(body, dict):
            raise ValueError('Send a JSON object.')
        return body

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def handle_request(self):
        try:
            if not self.trusted():
                return self.json({'error': 'Only same-origin localhost requests are allowed.'}, 403)
            path = urlparse(self.path).path
            post = self.command == 'POST'
            if not post and path == '/api/health':
                return self.json({'app': 'personal-coursera', 'root': str(ROOT)})
            if not post and path == '/api/catalog':
                return self.json(library.catalog())
            if not post and path == '/':
                return self.bytes((ROOT / 'web/index.html').read_bytes(), 'text/html; charset=utf-8')
            if not post and path.startswith('/web/'):
                file = library.safe_file(ROOT / 'web', unquote(path[5:]))
                return self.file(file)
            match = re.fullmatch(r'/courses/([a-z0-9_-]+)(/.*)?', path)
            if not match:
                return self.json({'error': 'Not found.'}, 404)
            slug, rest = match[1], match[2] or '/'
            app = library.get_course(slug)
            prefix = f'/courses/{slug}'
            state_path = ROOT / '.state' / (slug + '.json')
            if not post and rest in ('/', '/index.html'):
                html = (ROOT / 'web/course.html').read_text(encoding='utf-8')
                html = re.sub(r"(['\"])\/(api|media|files)\/", rf'\1{prefix}/\2/', html)
                return self.bytes(html.encode(), 'text/html; charset=utf-8')
            if not post and rest == '/api/course':
                def urls(value):
                    if isinstance(value, str):
                        return prefix + value if value.startswith(('/media/', '/files/')) else value
                    if isinstance(value, list):
                        return [urls(v) for v in value]
                    if isinstance(value, dict):
                        return {k: urls(v) for k, v in value.items()}
                    return value
                return self.json(urls(app.course()))
            if rest == '/api/state':
                with STATE_LOCK:
                    state = json.loads(state_path.read_text()) if state_path.exists() else {}
                    if post:
                        body = self.body()
                        key, value = body.get('key'), body.get('value')
                        if not isinstance(key, str) or len(key) > 200 or not (key.startswith(('done:', 'pos:', 'note:', 'quiz:', 'ui:')) or key == 'rate'):
                            raise ValueError('Invalid progress key.')
                        if value is None:
                            state.pop(key, None)
                        else:
                            state[key] = value
                        library.atomic_json(state_path, state)
                        return self.json({'ok': True})
                    return self.json(state)
            if post and rest == '/api/quiz/check':
                result, code = chat.check_answer(app, self.body())
                return self.json(result, code)
            if rest in ('/api/chat/transcript', '/api/chat', '/api/captions.vtt'):
                body = self.body() if post else None
                item_id = body.get('item') if body else parse_qs(urlparse(self.path).query).get('item', [''])[0]
                item, media = chat.media_item(app, item_id)
                if rest == '/api/chat/transcript':
                    return self.json(chat.prepare(item, media) if post else chat.status(media))
                if post and rest == '/api/chat':
                    result, code = chat.answer(item, media, body)
                    return self.json(result, code)
                if not post and rest == '/api/captions.vtt':
                    data = chat.cache_path(media)
                    if not data.exists():
                        return self.json({'error': 'Captions need a measured speech transcript.'}, 409)
                    return self.bytes(captions.webvtt(json.loads(data.read_text())['segments']).encode(), 'text/vtt; charset=utf-8')
            if not post and rest.startswith(('/media/', '/files/')):
                relative = unquote('media/' + rest[7:] if rest.startswith('/media/') else rest[7:])
                file = app.files().get(relative)
                if file:
                    return self.file(file)
            return self.json({'error': 'Not found.'}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except FileNotFoundError:
            self.json({'error': 'Course or file unavailable.'}, 404)
        except (ValueError, TypeError, KeyError, AttributeError) as e:
            self.json({'error': 'Invalid request or course data. ' + str(e)}, 400)
        except OSError:
            self.json({'error': 'Could not read or save local data. Check permissions and disk space.'}, 500)


def bind_server(port):
    """Bind each candidate directly so another process cannot win a preflight race."""
    ports = [0] if port == 0 else [*range(port, min(port + 20, 65536)), 0]
    for candidate in ports:
        try:
            return ThreadingHTTPServer(('127.0.0.1', candidate), Handler)
        except OSError as exc:
            if exc.errno != errno.EADDRINUSE:
                raise
    raise OSError('No localhost port is available.')


def main():
    import sys
    from launch import main as launch
    sys.argv.insert(1, '--no-open')
    launch()


if __name__ == '__main__':
    main()
