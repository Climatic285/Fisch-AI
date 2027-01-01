import hashlib
import io
import os
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
import auto_update as a
import updater as u
from version import VERSION

TAG='v99.0.0'
BODY=b'package'
HASH=hashlib.sha256(BODY).hexdigest()

def release(system='win32', arch='AMD64', name=None, digest=HASH):
    if not name:name=u.platform_asset(TAG[1:],system,arch)[-1]
    return u.Release(TAG,name,len(BODY),u.asset_url(TAG,name),u.asset_url(TAG,'SHA256SUMS.txt'),digest)

def metadata(names,has_digest=True):
    def item(name):
        d=dict(name=name,state='uploaded',size=len(BODY),browser_download_url=u.asset_url(TAG,name))
        if has_digest:d['digest']='sha256:'+HASH
        return d
    return [dict(tag_name=TAG,draft=False,prerelease=True,assets=[item(n) for n in names]+[item('SHA256SUMS.txt')])]

class Auto(unittest.TestCase):
    def test_idle_only(self):
        g=a.IdleGate()
        self.assertFalse(g.ready(0,True));self.assertFalse(g.ready(14.99,True))
        self.assertFalse(g.ready(15,False));self.assertFalse(g.ready(16,True))
        self.assertTrue(g.ready(31,True));self.assertFalse(g.ready(31,False))
    def test_auto_requires_digest_and_exact_name(self):
        self.assertTrue(a.eligible(release(),'win32','AMD64'))
        self.assertFalse(a.eligible(release(digest=''),'win32','AMD64'))
        self.assertFalse(a.eligible(release(name='other.exe'),'win32','AMD64'))
        self.assertFalse(a.eligible(release(),'darwin','arm64'))
        self.assertFalse(a.eligible(release(),'win32','AMD64',current=TAG[1:]))
    def test_auto_mac_zip_manual_dmg(self):
        choices=u.platform_asset(TAG[1:],'darwin','arm64')
        data=metadata(choices)
        self.assertTrue(u.select_release(data,platform='darwin',arch='arm64').name.endswith('.dmg'))
        self.assertTrue(u.select_release(data,platform='darwin',arch='arm64',automatic=True).name.endswith('.zip'))
        self.assertIsNone(u.select_release(metadata(choices[:1]),platform='darwin',arch='arm64',automatic=True))
        self.assertIsNone(u.select_release(metadata(choices,False),platform='darwin',arch='arm64',automatic=True))
    def test_auto_windows_digest(self):
        data=metadata([release().name],False)
        self.assertIsNotNone(u.select_release(data,platform='win32',arch='AMD64'))
        self.assertIsNone(u.select_release(data,platform='win32',arch='AMD64',automatic=True))
    def test_local_reverify(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/release().name;p.write_bytes(BODY);self.assertEqual(a.verify_package(p,release()),p)
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):a.verify_package(p,release())
    def test_uninstalled_source(self):
        self.assertIsNone(a.installed_target(frozen=False))
    def test_standard_windows_install(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'FischAI'/'App'/'FischAI.exe';p.parent.mkdir(parents=True);p.write_bytes(b'app')
            self.assertEqual(a.installed_target(p,'win32',True,local=t),p.resolve())
            self.assertIsNone(a.installed_target(Path(t)/'else.exe','win32',True,local=t))
    def test_backup_keeps_learning_models_and_prefs(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);(root/'Neural').mkdir()
            (root/'Neural'/'a.npz').write_bytes(b'model')
            (root/'learning_v1.json').write_text('learn')
            (root/'preferences12.json').write_text('prefs')
            (root/'Updates').mkdir();(root/'Updates'/'file.exe').write_bytes(b'ignored')
            backup=a.backup_learning(root,TAG)
            with zipfile.ZipFile(backup) as z:
                self.assertEqual(set(z.namelist()),{'Neural/a.npz','learning_v1.json','preferences12.json'})
                self.assertEqual(z.read('Neural/a.npz'),b'model')
            self.assertEqual((root/'learning_v1.json').read_text(),'learn')
    def test_windows_rollback(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);location=root/'App';location.mkdir()
            target=location/'FischAI.exe';target.write_bytes(b'old')
            other=location/'FischCommunity.exe';other.write_bytes(b'old server')
            learning=root/'learning_v1.json';learning.write_bytes(b'keep')
            stage=root/'stage';stage.mkdir();package=stage/release().name;package.write_bytes(BODY)
            def failed_install(*args,**kwargs):
                target.write_bytes(b'bad');other.write_bytes(b'bad server');raise RuntimeError('failed')
            with patch.object(a,'command',side_effect=failed_install):
                with self.assertRaises(RuntimeError):a.install_windows(target,package,release(),stage)
            self.assertEqual(target.read_bytes(),b'old');self.assertEqual(other.read_bytes(),b'old server')
            self.assertEqual(learning.read_bytes(),b'keep')
    def test_windows_verify_then_keep(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);location=root/'App';location.mkdir()
            target=location/'FischAI.exe';target.write_bytes(b'old')
            stage=root/'stage';stage.mkdir();package=stage/release().name;package.write_bytes(BODY)
            def install(*args,**kwargs):target.write_bytes(b'new')
            with patch.object(a,'command',side_effect=install) as cmd, patch.object(a,'verify_version') as verify:
                a.install_windows(target,package,release(),stage)
            self.assertIn('/VERYSILENT',cmd.call_args.args[0])
            verify.assert_called_once_with(target,'win32',TAG)
            self.assertEqual(target.read_bytes(),b'new');self.assertFalse((stage/'previous-app').exists())
    def test_windows_bad_version_rolls_back(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);app=root/'App';app.mkdir();target=app/'FischAI.exe';target.write_bytes(b'old')
            stage=root/'stage';stage.mkdir();package=stage/release().name;package.write_bytes(BODY)
            with patch.object(a,'command',side_effect=lambda *args,**kw:target.write_bytes(b'new')),patch.object(a,'verify_version',side_effect=RuntimeError('wrong version')):
                with self.assertRaises(RuntimeError):a.install_windows(target,package,release(),stage)
            self.assertEqual(target.read_bytes(),b'old')
    def test_mac_archive_safe(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'app.zip'
            with zipfile.ZipFile(p,'w') as z:
                z.writestr('FischAI.app/Contents/MacOS/FischAI',b'new')
                i=zipfile.ZipInfo('FischAI.app/Contents/MacOS/link');i.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(i,'../Frameworks/foo')
            a.check_archive(p)
    def test_mac_archive_rejects_escape(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'app.zip'
            with zipfile.ZipFile(p,'w') as z:z.writestr('FischAI.app/../../outside',b'bad')
            with self.assertRaises(ValueError):a.check_archive(p)
            with zipfile.ZipFile(p,'w') as z:
                i=zipfile.ZipInfo('FischAI.app/link');i.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(i,'../../outside')
            with self.assertRaises(ValueError):a.check_archive(p)
    def test_mac_rollback(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);target=root/'FischAI.app';target.mkdir();(target/'old').write_bytes(b'old')
            stage=root/'stage';stage.mkdir();r=release('darwin','arm64');package=stage/r.name
            with zipfile.ZipFile(package,'w') as z:z.writestr('FischAI.app/Contents/MacOS/FischAI',b'new')
            def fake(args,**kw):
                if str(args[0]).endswith('ditto'):
                    work=Path(args[-1])
                    with zipfile.ZipFile(package) as z:z.extractall(work)
            with patch.object(a,'command',side_effect=fake),patch.object(a,'verify_version',side_effect=[None,RuntimeError('bad installed app')]):
                with self.assertRaises(RuntimeError):a.install_mac(target,package,r,stage)
            self.assertEqual((target/'old').read_bytes(),b'old')
    def test_mac_success(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);target=root/'FischAI.app';target.mkdir();(target/'old').write_bytes(b'old')
            stage=root/'stage';stage.mkdir();r=release('darwin','arm64');package=stage/r.name
            with zipfile.ZipFile(package,'w') as z:z.writestr('FischAI.app/Contents/MacOS/FischAI',b'new')
            def fake(args,**kw):
                if str(args[0]).endswith('ditto'):
                    with zipfile.ZipFile(package) as z:z.extractall(Path(args[-1]))
            with patch.object(a,'command',side_effect=fake),patch.object(a,'verify_version') as verify:a.install_mac(target,package,r,stage)
            self.assertEqual((target/'Contents'/'MacOS'/'FischAI').read_bytes(),b'new')
            self.assertEqual(verify.call_count,2)
if __name__=='__main__':unittest.main()
