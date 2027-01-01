"""Opt-in, per-user update handoff. No elevation, no game input, no arbitrary URLs.
The copied helper waits for the application to exit before replacing binaries.
"""
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
from dataclasses import asdict
from pathlib import Path, PurePosixPath

import updater
from version import VERSION
from storage import write_json

WAIT_SECONDS = 120
IDLE_SECONDS = 15
STAGE_PREFIX = 'handoff-'

def installed_target(executable=None, system=None, frozen=None, home=None, local=None):
    """Only supported, writable standard installations are eligible."""
    system = system or sys.platform
    if frozen is None: frozen = getattr(sys, 'frozen', False)
    if not frozen: return None
    exe = Path(executable or sys.executable).absolute()
    if system == 'win32':
        local = local or os.environ.get('LOCALAPPDATA')
        if not local: return None
        candidates = [Path(local)/'FischAI'/'App'/'FischAI.exe']
    elif system == 'darwin':
        candidates = [p/'FischAI.app'/'Contents'/'MacOS'/'FischAI'
                      for p in (Path('/Applications'), Path(home or Path.home())/'Applications')]
    else: return None
    for candidate in candidates:
        try:
            if candidate.is_symlink() or not candidate.is_file() or exe.resolve(strict=True) != candidate.resolve(strict=True): continue
            target = candidate if system == 'win32' else candidate.parents[2]
            if target.is_symlink() or (system=='win32' and (target.parent.is_symlink() or getattr(target.parent,'is_junction',lambda:False)())) or not os.access(target.parent, os.W_OK): continue
            return target.resolve(strict=True)
        except OSError: pass
    return None

def eligible(release, system=None, arch=None, current=VERSION):
    system = system or sys.platform
    arch = arch or platform.machine()
    if not isinstance(release, updater.Release): return False
    try:
        names = updater.platform_asset(release.tag[1:], system, arch)
        if system == 'darwin': names = [name for name in names if name.endswith('.zip')]
        return (release.tag.startswith('v') and updater.version(release.tag)>updater.version(current)
                and release.name in names and bool(re.fullmatch(r'[0-9a-f]{64}',release.digest))
                and 0<release.size<=updater.MAX_BINARY
                and release.url==updater.asset_url(release.tag,release.name)
                and release.sums_url==updater.asset_url(release.tag,'SHA256SUMS.txt'))
    except (ValueError,TypeError): return False

def verify_package(path, release):
    path = Path(path)
    if path.name != release.name or path.is_symlink() or not path.is_file() or path.stat().st_size != release.size:
        raise ValueError('A letöltött csomag neve vagy mérete eltér.')
    with path.open('rb') as f: digest = hashlib.file_digest(f, 'sha256').hexdigest()
    if digest != release.digest: raise ValueError('A frissítő csomag SHA-256 kivonata eltér.')
    return path

class IdleGate:
    def __init__(self): self.since = None
    def ready(self, now, idle):
        if not idle: self.since=None; return False
        if self.since is None: self.since=now
        return now-self.since>=IDLE_SECONDS

def command(args, timeout=300):
    return subprocess.run([str(x) for x in args], check=True, timeout=timeout,
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          env=clean_env(), **quiet_flags())

def quiet_flags():
    return {'creationflags':subprocess.CREATE_NO_WINDOW} if sys.platform=='win32' else {}

def clean_env():
    env=os.environ.copy()
    # Do not let a frozen helper inherit the old PyInstaller extraction tree.
    env['PYINSTALLER_RESET_ENVIRONMENT']='1'
    if 'LD_LIBRARY_PATH_ORIG' in env: env['LD_LIBRARY_PATH']=env['LD_LIBRARY_PATH_ORIG']
    return env

def executable(target, system):
    return target if system=='win32' else target/'Contents'/'MacOS'/'FischAI'

def stage_update(release, downloaded, data_root, target):
    """Runs on a worker; no process starts and no installed files change."""
    if not eligible(release) or installed_target()!=target: raise ValueError('A telepítés helye vagy csomagja nem támogatott.')
    updates=Path(data_root)/'Updates'
    if Path(downloaded).resolve()!=updates.resolve()/release.name: raise ValueError('Nem a várt letöltési hely.')
    verify_package(downloaded,release)
    stage=Path(tempfile.mkdtemp(prefix=STAGE_PREFIX,dir=updates))
    try:
        # Keep a private package copy so a later normal download cannot replace it.
        package=stage/release.name
        shutil.copy2(downloaded,package);verify_package(package,release)
        if sys.platform=='win32':
            helper=stage/'FischAI-helper.exe'
            shutil.copy2(target,helper)
        else:
            helper=stage/'Helper.app'
            command(['/usr/bin/ditto',target,helper])
        plan=stage/'plan.json'
        write_json(plan,dict(release=asdict(release),target=str(target),pid=os.getpid(),system=sys.platform))
        return plan
    except Exception:
        shutil.rmtree(stage,ignore_errors=True)
        raise

def launch(plan):
    stage=Path(plan).parent
    helper=stage/'FischAI-helper.exe' if sys.platform=='win32' else stage/'Helper.app'/'Contents'/'MacOS'/'FischAI'
    return subprocess.Popen([str(helper),'--apply-update',str(plan)],cwd=str(stage),
                            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                            env=clean_env(),**quiet_flags())

def wait_parent(pid, timeout=WAIT_SECONDS):
    if type(pid)!=int or pid<=1 or pid==os.getpid(): raise ValueError('Érvénytelen folyamat.')
    if sys.platform=='win32':
        import ctypes
        from ctypes import wintypes as w
        k=ctypes.WinDLL('kernel32',use_last_error=True)
        k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];k.OpenProcess.restype=w.HANDLE
        k.WaitForSingleObject.argtypes=[w.HANDLE,w.DWORD];k.WaitForSingleObject.restype=w.DWORD
        k.CloseHandle.argtypes=[w.HANDLE];k.CloseHandle.restype=w.BOOL
        h=k.OpenProcess(0x00100000,False,pid)
        if not h:
            if ctypes.get_last_error()==87: return
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            if k.WaitForSingleObject(h,int(timeout*1000))!=0: raise TimeoutError('A régi alkalmazás nem állt le.')
        finally:k.CloseHandle(h)
        # One-file PyInstaller's parent bootloader may still be releasing the exe.
        time.sleep(2)
    else:
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            try:os.kill(pid,0)
            except ProcessLookupError:return
            time.sleep(.25)
        raise TimeoutError('A régi alkalmazás nem állt le.')

def check_archive(package):
    """Reject unexpected paths, traversal, over-large archives and escaping links."""
    import posixpath
    with zipfile.ZipFile(package) as z:
        infos=z.infolist()
        if not infos or len(infos)>30000 or sum(i.file_size for i in infos)>1500*1024*1024:
            raise ValueError('Érvénytelen Mac csomagméret.')
        seen=set();has_app=False
        for info in infos:
            raw=info.filename.rstrip('/')
            p=PurePosixPath(raw)
            if (not raw or '\\' in raw or p.is_absolute() or '..' in p.parts or
                    p.parts[0] not in ('FischAI.app','__MACOSX') or raw in seen):
                raise ValueError('Nem biztonságos Mac csomagútvonal.')
            seen.add(raw);has_app|=p.parts[0]=='FischAI.app'
            if stat.S_ISLNK(info.external_attr>>16):
                if info.file_size>4096:raise ValueError('Túl hosszú csomaghivatkozás.')
                link=z.read(info).decode('utf-8')
                resolved=posixpath.normpath(posixpath.join(posixpath.dirname(raw),link))
                if (link.startswith('/') or '\\' in link or not resolved.startswith('FischAI.app/')):
                    raise ValueError('A csomaghivatkozás kilép az alkalmazásból.')
        if not has_app:raise ValueError('Hiányzó Mac alkalmazás.')

def verify_version(target,system,tag):
    command([executable(target,system),'--verify-version',tag.removeprefix('v')],timeout=180)

def install_windows(target,package,release,stage):
    # Backup the entire installed app directory, not the learning directory.
    location=target.parent
    previous=stage/'previous-app'
    shutil.copytree(location,previous,symlinks=True)
    try:
        command([package,'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-','/CURRENTUSER',
                 '/LOG='+str(stage/'installer.log')],timeout=None)
        verify_version(target,'win32',release.tag)
    except Exception:
        failed=stage/'failed-app'
        # If copying/rename fails, keep the backup rather than deleting it.
        if location.exists():location.rename(failed)
        try:previous.rename(location)
        except Exception:
            if failed.exists() and not location.exists():failed.rename(location)
            raise
        raise
    else:
        shutil.rmtree(previous,ignore_errors=True)

def install_mac(target,package,release,stage):
    check_archive(package)
    work=Path(tempfile.mkdtemp(prefix='.FischAI-update-',dir=target.parent))
    old=work/'previous.app';candidate=work/'FischAI.app'
    try:
        command(['/usr/bin/ditto','-x','-k',package,work])
        if not candidate.is_dir() or candidate.is_symlink():raise ValueError('Hiányzó alkalmazás.')
        command(['/usr/bin/codesign','--verify','--deep','--strict',candidate])
        verify_version(candidate,'darwin',release.tag)
        target.rename(old)
        try:candidate.rename(target)
        except Exception:old.rename(target);raise
        try:verify_version(target,'darwin',release.tag)
        except Exception:
            target.rename(work/'failed.app');old.rename(target);raise
        shutil.rmtree(old,ignore_errors=True)
    finally:
        # Never erase a rollback copy if recovery failed.
        if not old.exists():shutil.rmtree(work,ignore_errors=True)

def backup_learning(root,tag):
    from datetime import datetime,timezone
    root=Path(root);folder=root/'UpdateBackups';folder.mkdir(exist_ok=True)
    names=('learning_v1.json','preferences12.json','neural_profile.txt','tactics_history.json','rod_catalog.json')
    paths=[root/name for name in names]
    neural=root/'Neural'
    if neural.is_dir() and not neural.is_symlink():paths.extend(neural.glob('*.npz'))
    paths=[p for p in paths if p.is_file() and not p.is_symlink()]
    if sum(p.stat().st_size for p in paths)>1024*1024*1024:raise ValueError('Túl nagy tanulási mentés; kézi frissítés szükséges.')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    dest=folder/f'before-{tag}-{stamp}.zip'
    fd,tmp=tempfile.mkstemp(prefix='.backup-',dir=folder);os.close(fd)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for path in paths:z.write(path,path.relative_to(root).as_posix())
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None:raise IOError('A tanulási biztonsági mentés hibás.')
        with open(tmp,'rb+') as f:os.fsync(f.fileno())
        os.replace(tmp,dest);return dest
    finally:Path(tmp).unlink(missing_ok=True)

def parse_plan(plan,root):
    plan=Path(plan).absolute();stage=plan.parent
    if (plan.name!='plan.json' or stage.parent.resolve()!=(root/'Updates').resolve()
            or not stage.name.startswith(STAGE_PREFIX) or stage.is_symlink() or plan.is_symlink()
            or plan.stat().st_size>8192):raise ValueError('Érvénytelen frissítési terv.')
    d=json.loads(plan.read_text(encoding='utf-8'));release=updater.Release(**d['release'])
    if d['system']!=sys.platform or not eligible(release):raise ValueError('Nem automatikusan telepíthető csomag.')
    target=Path(d['target'])
    if installed_target(executable=executable(target,sys.platform),frozen=True)!=target:
        raise ValueError('Nem támogatott telepítési hely.')
    expected=stage/'FischAI-helper.exe' if sys.platform=='win32' else stage/'Helper.app'/'Contents'/'MacOS'/'FischAI'
    if not getattr(sys,'frozen',False) or Path(sys.executable).resolve()!=expected.resolve():
        raise ValueError('Csak az elkülönített frissítőpéldány használható.')
    return stage,release,target,d['pid']

def run_plan(plan):
    """Called from the copied executable, never from the interactive instance."""
    from learning import default_path
    root=default_path().parent
    stage=release=target=None;guard=None;ok=False;reason='';may_restart=False
    try:
        stage,release,target,pid=parse_plan(plan,root)
        wait_parent(pid)
        if sys.platform=='win32':
            from instance_guard import WindowsInstance
            guard=WindowsInstance()
        else:
            from mac_backend import Instance
            guard=Instance()
        if not guard.primary:raise RuntimeError('A Fisch AI újra elindult; a telepítés elmarad.')
        may_restart=True
        # Re-fetch the exact latest approved project asset before execution.
        fresh=updater.check(automatic=True)
        if fresh!=release:raise ValueError('A GitHub kiadás megváltozott; új ellenőrzés szükséges.')
        package=verify_package(stage/release.name,release)
        backup_learning(root,release.tag)
        if sys.platform=='win32':
            import ctypes
            ctypes.windll.kernel32.SetDllDirectoryW(None)
        if sys.platform=='win32':install_windows(target,package,release,stage)
        else:install_mac(target,package,release,stage)
        ok=True
    except Exception as e:reason=f'{type(e).__name__}: {e}'[:240]
    finally:
        if guard:guard.close()
        if stage:
            try:
                result=dict(ok=ok,tag=release.tag,reason=reason,stage=stage.name,time=time.time())
                write_json(root/'update-result.json',result)
                write_json(stage/'result.json',result)
                (stage/'finished').touch()
            except OSError:pass
        if may_restart and target and executable(target,sys.platform).is_file():
            try:
                args=[target] if sys.platform=='win32' else ['/usr/bin/open','-n',target]
                subprocess.Popen([str(x) for x in args],cwd=str(target.parent),env=clean_env(),
                                 stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                 **quiet_flags())
            except OSError:pass
    return ok

def cleanup_finished(root):
    """Only remove completed successful stages after the helper has had time to exit."""
    for stage in (Path(root)/'Updates').glob(STAGE_PREFIX+'*'):
        try:
            result=json.loads((stage/'result.json').read_text(encoding='utf-8'))
            done=stage/'finished'
            if (not stage.is_symlink() and result.get('ok') is True and result.get('stage')==stage.name
                    and time.time()-done.stat().st_mtime>60):
                shutil.rmtree(stage,ignore_errors=True)
        except (OSError,ValueError):pass
