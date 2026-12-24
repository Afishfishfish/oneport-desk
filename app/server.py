"""Loopback-only management UI, separated from the LiteLLM inference port."""
import json
import secrets
import time
from threading import Lock
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from routes import action
from store import UserError, require

WEB = Path(__file__).parent / 'web'
ASSETS = {
    '/': ('index.html','text/html'),
    '/desk.css': ('desk.css','text/css'),
    '/desk.js': ('desk.js','text/javascript'),
}


def create_server(store):
    token = secrets.token_urlsafe(32)
    edit_lock = Lock()

    class Handler(BaseHTTPRequestHandler):
        timeout = 15

        def log_message(self, *args):
            pass

        def send(self, status, raw=b'{}', mime='application/json'):
            self.send_response(status)
            self.send_header('Content-Type', mime+'; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy',
                "default-src 'none'; script-src 'self'; style-src 'self'; "
                "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path not in ASSETS or self.headers.get('Host') != addr:
                return self.send(404)
            file, mime = ASSETS[self.path]
            self.send(200, (WEB / file).read_bytes(), mime)

        def do_POST(self):
            if (self.path != '/manage' or self.headers.get('Host') != addr
                    or self.headers.get('Origin') != origin
                    or not secrets.compare_digest(token.encode(), self.headers.get('X-Session','').encode())):
                return self.send(403)
            try:
                size = int(self.headers.get('Content-Length',0))
                require(0<size<1024*1024, '请求长度不在允许范围内。')
                server.last_activity = time.monotonic()
                request = json.loads(self.rfile.read(size))
                with edit_lock:
                    result = action(store, request)
                status = 200
            except UserError as exc:
                status, result = 400, dict(error=str(exc))
            except Exception as exc:
                status, result = 400, dict(error='操作未完成，请检查配置与账户。'+type(exc).__name__)
            self.send(status, json.dumps(result).encode())

    server = ThreadingHTTPServer(('127.0.0.1',0), Handler)
    server.timeout = 1
    server.last_activity = time.monotonic()
    addr = '127.0.0.1:%d' % server.server_port
    origin = 'http://' + addr
    return server, origin+'/#'+token


def manage(store):
    server, url = create_server(store)
    with server:
        print('仅本机管理。请保留窗口，闲置 30 分钟后关闭。')
        print('浏览器未打开时可复制下方临时网址。请勿分享或截图。')
        print(url, flush=True)
        webbrowser.open(url)
        while time.monotonic()-server.last_activity < 1800:
            server.handle_request()
