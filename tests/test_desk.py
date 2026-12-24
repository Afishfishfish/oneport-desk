"""All network fixtures in this file are local, disposable test services."""
import http.client
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from routes import action, listener, runtime
from server import create_server
from store import Store, UserError


class Backend(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/api/tags':
            result = {'models':[{'name':'demo:small'},{'model':'demo:large'}]}
        elif self.path == '/v1/models':
            if self.headers.get('Authorization') != 'Bearer '+self.server.fixture_key:
                self.send_error(401)
                return
            result = {'data':[{'id':'demo/a'},{'id':'demo/b'},{'id':'demo/a'}]}
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())


def fixture():
    srv = HTTPServer(('127.0.0.1',0),Backend)
    srv.fixture_key = secrets.token_hex(18)
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    return srv, 'http://127.0.0.1:%s' % srv.server_port


class Desk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend, cls.base = fixture()

    @classmethod
    def tearDownClass(cls):
        cls.backend.shutdown()
        cls.backend.server_close()

    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        # Test double only. Production never falls back to a plaintext codec.
        self.db = Store(root.name, lambda b, decrypt=False: b)
        self.obj = self.db.init()
        self.up = dict(base=self.base+'/v1',key=self.backend.fixture_key,kind='openai')
        self.a = dict(mid='demo/a',name='writer')
        self.b = dict(mid='demo/b',name='reader')

    def call(self, cmd, **args):
        return action(self.db, dict(cmd=cmd, rev=self.db.read()['revision'], **args))

    def test_clean_install_and_reinit(self):
        self.assertEqual(self.obj,self.db.init())
        self.assertEqual(self.call('state')['items'],[])
        self.assertEqual(self.obj['config']['host'], '127.0.0.1')
        with self.assertRaises(UserError):
            runtime(self.obj)

    def test_protocols(self):
        with self.assertRaises(UserError):
            self.call('discover',kind='openai',base=self.up['base'])
        self.assertEqual(self.call('discover',**self.up)['ids'],['demo/a','demo/b'])
        self.assertEqual(self.call('discover',kind='ollama_chat',base=self.base)['ids'],
                         ['demo:small','demo:large'])

    def test_key_reuse_and_generated_yaml(self):
        self.call('add',**self.up,items=[self.a,self.b])
        out = self.call('discover',kind='openai',base=self.up['base'])
        self.assertEqual(len(out['ids']),2)
        self.call('add',kind='ollama_chat',base=self.base,items=[dict(mid='demo:small',name='local')])
        spec, env = runtime(self.db.read())
        self.assertEqual(spec['model_list'][2]['litellm_params']['model'],'ollama_chat/demo:small')
        self.assertEqual(env['ONEPORT_KEY_0'], self.up['key'])
        public = yaml.safe_dump(spec)+json.dumps(self.call('state'))
        self.assertNotIn(self.up['key'],public)
        self.assertNotIn(self.obj['master'],public)

    def test_no_partial_save(self):
        with self.assertRaises(UserError):
            self.call('add',**self.up,items=[self.a,dict(mid='different',name='writer')])
        self.assertEqual(self.obj,self.db.read())

    def test_edit_delete_undo(self):
        self.call('add',**self.up,items=[self.a])
        self.call('rename',index=0,name='别名')
        self.call('remove',index=0)
        self.assertFalse(self.call('state')['items'])
        self.call('undo')
        self.assertEqual(self.call('state')['items'][0]['name'],'别名')
        with self.assertRaises(UserError):
            self.call('undo')

    def test_stale_view(self):
        self.call('listen',host='127.0.0.1',port=4100)
        with self.assertRaises(UserError):
            action(self.db,dict(cmd='undo',rev=0))

    def test_bind_and_recursion(self):
        for addr in ('0.0.0.0','203.0.113.1','::','hostname'):
            with self.assertRaises(UserError):
                listener(addr,4000)
        self.call('listen',host='192.168.1.10',port=4001)
        with self.assertRaises(UserError):
            self.call('add',base='http://192.168.1.10:4001/v1',kind='openai',items=[self.a])

    def test_bad_credentials_and_urls(self):
        for base in ('file:///test','http://user:pass@example.org','https://example.org/?param'):
            with self.assertRaises(UserError):
                self.call('add',kind='openai',base=base,items=[self.a])
        with self.assertRaises(UserError):
            self.call('add',kind='openai',base=self.base,key=self.obj['master'],items=[self.a])

    def test_management_session(self):
        srv, url = create_server(self.db)
        self.addCleanup(srv.server_close)
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        self.addCleanup(srv.shutdown)
        origin, token = url.split('/#')
        self.assertEqual(srv.server_address[0],'127.0.0.1')
        for org, auth, code in [(origin,'' ,403),('https://example.org',token,403),(origin,token,200)]:
            c = http.client.HTTPConnection(*srv.server_address,timeout=3)
            c.request('POST','/manage',json.dumps(dict(cmd='state')),{'Origin':org,'X-Session':auth})
            self.assertEqual(c.getresponse().status,code)
            c.close()

    @unittest.skipUnless(os.name=='nt','Requires Windows DPAPI')
    def test_windows_encryption(self):
        db = Store(self.db.root/'windows')
        first = db.init()
        self.assertEqual(first,db.read())
        self.assertNotIn(first['master'].encode(),db.path.read_bytes())


if __name__ == '__main__':
    unittest.main()
