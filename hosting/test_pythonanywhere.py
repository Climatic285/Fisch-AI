import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from wsgiref.util import setup_testing_defaults

from community_server import Store
from hosting.pythonanywhere import Pilot, create_app, MAX_PER_MINUTE
from community import RODS, SIZE

KEY='A'*32
ROD=RODS[0]

def call(app, body=None, key=KEY, path='/v1', method='POST', scheme='https', **overrides):
    env={};setup_testing_defaults(env)
    raw=json.dumps(body).encode() if body is not None else b''
    env.update({'PATH_INFO':path, 'REQUEST_METHOD':method,'wsgi.url_scheme':scheme,
                'wsgi.input':io.BytesIO(raw),'CONTENT_LENGTH':str(len(raw)),
                'CONTENT_TYPE':'application/json','HTTP_AUTHORIZATION':'Bearer '+key})
    env.update(overrides)
    seen=[]
    result=b''.join(app(env,lambda status,headers: seen.extend([status,headers])))
    return int(seen[0].split()[0]),json.loads(result),dict(seen[1])

class Hosted(unittest.TestCase):
    def setUp(self):
        self.store=Store(':memory:');self.addCleanup(self.store.db.close)
        self.app=Pilot(self.store,{'tester':KEY})
    def test_health(self):
        status,body,headers=call(self.app,path='/health',method='GET')
        self.assertEqual(status,200);self.assertEqual(body['status'],'ok')
        self.assertEqual(headers['Cache-Control'],'no-store')
    def test_requires_https_and_auth(self):
        self.assertEqual(call(self.app,{'rod':ROD},scheme='http',HTTP_X_FORWARDED_PROTO='https')[0],403)
        self.assertEqual(call(self.app,{'rod':ROD},key='B'*32)[0],401)
        self.assertEqual(call(self.app,{'rod':ROD},method='GET')[0],405)
        self.assertEqual(call(self.app,{'rod':ROD},QUERY_STRING='secret=no')[0],400)
    def test_success_and_dedupe(self):
        payload={'rod':ROD,'id':'1'*32,'human':True,'win':True,'votes':[1]*SIZE}
        for _ in range(2):
            status,body,_=call(self.app,payload)
            self.assertEqual(status,200);self.assertEqual(body['total'],1)
        self.assertEqual(call(self.app,{'rod':ROD})[1]['wins'],1)
    def test_reject_unknown_fields(self):
        self.assertEqual(call(self.app,{'rod':ROD,'roblox_name':'x'})[0],400)
    def test_frame_limits(self):
        self.assertEqual(call(self.app,{'rod':ROD},CONTENT_LENGTH='1025')[0],413)
        self.assertEqual(call(self.app,{'rod':ROD},CONTENT_LENGTH='9999')[0],413)
        self.assertEqual(call(self.app,{'rod':ROD},CONTENT_LENGTH='no')[0],400)
        self.assertEqual(call(self.app,{'rod':ROD},CONTENT_LENGTH='1000')[0],400)
        self.assertEqual(call(self.app,{'rod':ROD},CONTENT_TYPE='text/plain')[0],400)
    def test_duplicate_json_and_nan(self):
        b=b'{"rod":"a","rod":"b"}'
        self.assertEqual(call(self.app,None,CONTENT_LENGTH=str(len(b)),**{'wsgi.input':io.BytesIO(b)})[0],400)
        b=b'{"rod":NaN}'
        self.assertEqual(call(self.app,None,CONTENT_LENGTH=str(len(b)),**{'wsgi.input':io.BytesIO(b)})[0],400)
    def test_rate_limit(self):
        for _ in range(MAX_PER_MINUTE):self.assertEqual(call(self.app,{'rod':ROD})[0],200)
        self.assertEqual(call(self.app,{'rod':ROD})[0],429)
    def test_capacity(self):
        def payload(i):return dict(rod=ROD,id=f'{i:032x}',human=False,win=False,votes=[0]*SIZE)
        with patch('hosting.pythonanywhere.MAX_RECENT_ROWS',1):
            self.assertEqual(call(self.app,payload(1))[0],200)
            self.assertEqual(call(self.app,payload(2))[0],429)
            self.assertEqual(call(self.app,payload(1))[0],200)
            self.assertEqual(call(self.app,{'rod':ROD})[1]['total'],1)
    def test_daily_cap(self):
        def payload(i):return dict(rod=ROD,id=f'{i:032x}',human=False,win=False,votes=[0]*SIZE)
        with patch('hosting.pythonanywhere.MAX_UPLOADS_PER_DAY',1):
            self.assertEqual(call(self.app,payload(1))[0],200)
            self.assertEqual(call(self.app,payload(2))[0],429)
    def test_restart_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);(folder/'keys.json').write_text(json.dumps({'tester':KEY}))
            app=create_app(folder)
            payload=dict(rod=ROD,id='0'*32,human=False,win=False,votes=[0]*SIZE)
            self.assertEqual(call(app,payload)[0],200);app.store.db.close()
            app=create_app(folder)
            self.assertEqual(call(app,{'rod':ROD})[1]['total'],1);app.store.db.close()
    def test_missing_keys_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):create_app(tmp)
    def test_reject_inside_repository(self):
        with self.assertRaises(ValueError):create_app(Path(__file__).parent)
if __name__=='__main__':unittest.main()
