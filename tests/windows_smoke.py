"""Start a real local LiteLLM process against an in-memory OpenAI-compatible fixture."""
import contextlib
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import HTTPServer

from test_desk import Backend, Store, action


class Echo(Backend):
    def do_POST(self):
        auth = self.headers.get('Authorization')
        payload = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if (self.path != '/v1/chat/completions' or auth != 'Bearer '+self.server.fixture_key
                or payload.get('model') != 'demo'):
            self.send_error(400)
            return
        response = dict(object='chat.completion', id='chatcmpl-test', created=int(time.time()),
                        model='demo', choices=[dict(index=0, finish_reason='stop',
                        message=dict(role='assistant', content='local-fixture-ok'))],
                        usage=dict(prompt_tokens=1, completion_tokens=1, total_tokens=2))
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.end_headers()
        self.wfile.write(json.dumps(response).encode())


def smoke(root, backend):
    from secrets import token_urlsafe
    backend.fixture_key = token_urlsafe(32)
    threading.Thread(target=backend.serve_forever,daemon=True).start()
    store = Store(root / "OnePortDesk")
    obj = store.init()
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port = sock.getsockname()[1]
    action(store,dict(cmd='listen',host='127.0.0.1',port=port,rev=0))
    action(store,dict(cmd='add',base='http://127.0.0.1:%d/v1'%backend.server_port,kind='openai',
                      key=backend.fixture_key,items=[dict(name='desk-demo',mid='demo')],rev=1))
    # Exercise the actual launcher without reading the user's personal configuration.
    env = dict(os.environ, LOCALAPPDATA=str(root))
    entry = Path(__file__).resolve().parents[1] / 'app'
    args = [sys.executable, '-I', '-X', 'utf8', str(entry), 'start']
    proc = subprocess.Popen(args, cwd=root, env=env)
    try:
        def request(key=False, post=False):
            with contextlib.closing(http.client.HTTPConnection('127.0.0.1',port,timeout=15)) as c:
                hdr = {'Content-Type':'application/json'}
                if key:
                    hdr['Authorization'] = 'Bearer '+obj['master']
                if post:
                    payload = {'model':'desk-demo','messages':[{'role':'user','content':'ok'}]}
                    c.request('POST','/v1/chat/completions',json.dumps(payload),hdr)
                else:
                    c.request('GET','/v1/models',headers=hdr)
                r = c.getresponse()
                return r.status, json.loads(r.read()) if r.status==200 else {}

        for _ in range(120):
            if proc.poll() is not None:
                raise RuntimeError('LiteLLM exited early')
            try:
                code, _ = request()
                if code != 503:
                    break
            except (OSError,http.client.HTTPException):
                pass
            time.sleep(1)
        else:
            raise RuntimeError('Not ready')
        assert code in (401,403)
        assert 'desk-demo' in [x['id'] for x in request(True)[1]['data']]
        result = request(True,True)[1]
        assert result['choices'][0]['message']['content']=='local-fixture-ok'
        print('Proxy smoke test passed.')
    finally:
        if proc.poll() is None:
            subprocess.run(['taskkill.exe','/PID',str(proc.pid),'/T','/F'],check=False)
            proc.wait(timeout=20)
        backend.shutdown()


if __name__=='__main__':
    if os.name!='nt':
        raise SystemExit('Requires Windows')
    with tempfile.TemporaryDirectory() as path, HTTPServer(('127.0.0.1',0),Echo) as srv:
        smoke(Path(path), srv)
