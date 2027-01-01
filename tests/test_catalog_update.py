import unittest,tempfile,hashlib,io,json
from pathlib import Path
from unittest.mock import Mock,patch
import rod_catalog as rods
import updater as u
from community import RODS,Link
from community_server import Store

TABLE="""<table><tr><th>Name</th><td><a href="/wiki/other-rod/">Other Rod</a></td><td><a href="/wiki/carbon-rod/">Carbon Rod</a></td></tr>
<tr><th>Lure Speed (%)</th><td>132%</td><td>-10</td></tr><tr><th>Control</th><td>.2</td><td>?</td></tr>
<tr><th>Ability</th><td>do not follow this text</td><td>None</td></tr></table>"""
class Catalog(unittest.TestCase):
    def test_parse(self):
        data=rods.build(TABLE,min_entries=1,today='2027-01-01')
        item=next(r for r in data['rods'] if r['name']=='Other Rod')
        self.assertEqual(item['stats'],{'lure':132,'control':.2})
        self.assertTrue(item['ability'])
        self.assertNotIn('do not follow',str(data))
    def test_bundle(self):
        d=rods.load()
        self.assertGreater(len(d['rods']),150)
        self.assertIn('Black Fairy Rod',RODS)
        self.assertIn('Black Fairy Rod',rods.choices(d))
        self.assertEqual(rods.choices(d)[:8],rods.LEGACY)
    def test_failed_refresh_leaves_cache(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'cache.json';p.write_text(json.dumps(rods.load()))
            before=p.read_bytes()
            with self.assertRaises(ValueError):rods.refresh(p,lambda url:'<html>bad</html>')
            self.assertEqual(p.read_bytes(),before)
    def test_new_rods_community(self):
        s=Store(':memory:');self.addCleanup(s.db.close)
        self.assertEqual(s.process('one',dict(rod='Black Fairy Rod'))['total'],0)
        with self.assertRaises(ValueError):s.process('one',dict(rod='Not a real rod'))
        s2=Store(':memory:',('Other Rod',));self.addCleanup(s2.db.close)
        self.assertEqual(s2.process('one',dict(rod='Other Rod'))['rod'],'Other Rod')
    def test_bad_cache(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'cache.json';p.write_text('{"bad":1}')
            self.assertIn('Black Fairy Rod',rods.choices(rods.load(p)))

def data(tag='v1.4.0',name='FischAI_Setup_v1.4.0.exe',content=b'dummy'):
    def asset(name,size):return dict(name=name,size=size,state='uploaded',browser_download_url=u.asset_url(tag,name))
    return dict(tag_name=tag,draft=False,prerelease=True,assets=[asset(name,len(content)),asset('SHA256SUMS.txt',120)])

class Update(unittest.TestCase):
    def setUp(self):
        self.body=b'dummy';self.r=u.select_release([data()],current='1.3.1',platform='win32',arch='AMD64')
        self.sums=(hashlib.sha256(self.body).hexdigest()+'  '+self.r.name+'\n').encode()
    def test_semver_beta(self):
        self.assertEqual(self.r.tag,'v1.4.0')
        self.assertIsNone(u.select_release([data()],current='1.4.0',platform='win32',arch='AMD64'))
        bad=data();bad['draft']=True
        self.assertIsNone(u.select_release([bad],current='1.3.1',platform='win32',arch='AMD64'))
    def test_platform(self):
        r=data(name='FischAI-1.4.0-arm64.zip')
        self.assertEqual(u.select_release([r],current='1.3.1',platform='darwin',arch='arm64').name,'FischAI-1.4.0-arm64.zip')
        self.assertIsNone(u.select_release([r],current='1.3.1',platform='darwin',arch='x86_64'))
    def test_untrusted_url(self):
        d=data();d['assets'][0]['browser_download_url']='https://evil.example/x'
        self.assertIsNone(u.select_release([d],current='1.3.1',platform='win32',arch='AMD64'))
    def test_download(self):
        op=Mock();op.open.side_effect=[io.BytesIO(self.sums),io.BytesIO(self.body)]
        with tempfile.TemporaryDirectory() as t:
            p=u.download(self.r,t,op=op)
            self.assertEqual(p.read_bytes(),self.body)
    def test_wrong_hash(self):
        op=Mock();op.open.side_effect=[io.BytesIO(self.sums),io.BytesIO(b'wrong')]
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ValueError):u.download(self.r,t,op=op)
            self.assertEqual(list(Path(t).iterdir()),[])
    def test_manifest_duplicate(self):
        with self.assertRaises(ValueError):u.expected_hash(self.sums*2,self.r)
    def test_redirect(self):
        from urllib.request import Request
        with self.assertRaises(ValueError):u.ReleaseRedirect().redirect_request(Request(self.r.url),None,302,'',{},'http://github.com/x')
