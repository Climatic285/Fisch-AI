"""Opt-in GitHub update check; exact project URLs, size and checksum; download and selection only."""
import hashlib, os, re, sys, tempfile, time
from pathlib import Path
from dataclasses import dataclass
from urllib.request import build_opener,Request,ProxyHandler,HTTPRedirectHandler
from urllib.parse import urlsplit
from local_client import strict
from version import VERSION

REPO='https://github.com/Climatic285/Fisch-AI'
API='https://api.github.com/repos/Climatic285/Fisch-AI/releases?per_page=30'
CHECK_INTERVAL=6*3600
MAX_BINARY=400*1024*1024
MAX_META=2*1024*1024
REDIRECT_HOSTS={'github.com','release-assets.githubusercontent.com','objects.githubusercontent.com','github-releases.githubusercontent.com'}

class ReleaseRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urlsplit(newurl)
        if u.scheme!='https' or u.hostname not in REDIRECT_HOSTS or u.username or u.password or u.port not in (None,443):raise ValueError('Nem megbízható kiadási átirányítás.')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def opener():return build_opener(ProxyHandler(),ReleaseRedirect())
def version(text):
    if not isinstance(text,str) or not re.fullmatch(r'v?\d{1,5}\.\d{1,5}\.\d{1,5}',text):raise ValueError('Hibás verzió.')
    return tuple(map(int,text.lstrip('v').split('.')))
def platform_asset(v,platform,arch):
    arch=arch.lower()
    if platform=='win32' and arch in ('amd64','x86_64'):return [f'FischAI_Setup_v{v}.exe']
    if platform=='darwin' and arch in ('arm64','aarch64','x86_64','amd64'):
        a='arm64' if arch in ('arm64','aarch64') else 'x86_64'
        return [f'FischAI-{v}-{a}.dmg',f'FischAI-{v}-{a}.zip']
    return []

@dataclass(frozen=True)
class Release:
    tag:str
    name:str
    size:int
    url:str
    sums_url:str
    digest:str=''

def asset_url(tag,name):
    return REPO+'/releases/download/'+tag+'/'+name

def select_release(data,current=VERSION,platform=sys.platform,arch=None,automatic=False):
    if arch is None:
        import platform as pf
        arch=pf.machine()
    if type(data)!=list:raise ValueError('Hibás GitHub-válasz.')
    newer=[]
    for r in data:
        if type(r)!=dict or r.get('draft') is not False:continue
        tag=r.get('tag_name','')
        try:v=version(tag)
        except ValueError:continue
        if not tag.startswith('v') or v<=version(current):continue
        if type(r.get('assets'))!=list:continue
        def valid_asset(name,max_size):
            matches=[a for a in r['assets'] if type(a)==dict and a.get('name')==name]
            if len(matches)!=1:return None
            a=matches[0]
            if a.get('state')!='uploaded' or type(a.get('size'))!=int or not 0<a['size']<=max_size or a.get('browser_download_url')!=asset_url(tag,name):return None
            return a
        sums=valid_asset('SHA256SUMS.txt',32768)
        if sums is None:continue
        names=platform_asset(tag[1:],platform,arch)
        if automatic and platform=='darwin':names=[name for name in names if name.endswith('.zip')]
        for name in names:
            a=valid_asset(name,MAX_BINARY)
            if a is None:continue
            digest=a.get('digest') or ''
            if automatic and not digest:continue
            if digest and (not isinstance(digest,str) or not re.fullmatch(r'sha256:[0-9a-f]{64}',digest)):continue
            newer.append((v,Release(tag,name,a['size'],a['browser_download_url'],sums['browser_download_url'],digest[7:])))
            break
    return max(newer,key=lambda x:x[0])[1] if newer else None

def get(url,limit,op=None):
    req=Request(url,headers={'User-Agent':'Fisch-AI update checker','Accept':'application/vnd.github+json' if url==API else '*/*'})
    with (op or opener()).open(req,timeout=20) as res:raw=res.read(limit+1)
    if len(raw)>limit:raise ValueError('Túl nagy válasz.')
    return raw

def check(current=VERSION,platform=sys.platform,arch=None,op=None,automatic=False):
    return select_release(strict(get(API,MAX_META,op)),current,platform,arch,automatic)

def expected_hash(raw,release):
    try:
        lines=raw.decode('ascii').splitlines()
    except UnicodeError:raise ValueError('Hibás SHA256 fájl.')
    matches=[]
    for line in lines:
        m=re.fullmatch(r'([a-fA-F0-9]{64}) [ *]([A-Za-z0-9_.-]+)',line)
        if not m:raise ValueError('Hibás ellenőrzőösszeg-sor.')
        if m[2]==release.name:matches.append(m[1].lower())
    if len(matches)!=1 or release.digest and release.digest!=matches[0]:raise ValueError('Az ellenőrzőösszeg hiányzik vagy eltér.')
    return matches[0]

def download(release,folder,op=None,cancel=None,progress=None):
    if release.url!=asset_url(release.tag,release.name) or release.sums_url!=asset_url(release.tag,'SHA256SUMS.txt') or not re.fullmatch(r'FischAI[-_][A-Za-z0-9_.-]+',release.name) or not 0<release.size<=MAX_BINARY:raise ValueError('Nem igazolt kiadási fájl.')
    version(release.tag)
    op=op or opener()
    digest=expected_hash(get(release.sums_url,32768,op),release)
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    fd,path=tempfile.mkstemp(prefix='.download-',suffix='.part',dir=folder)
    started=time.monotonic();done=0
    try:
        digestor=hashlib.sha256()
        with os.fdopen(fd,'wb') as out:
            if cancel and cancel.is_set():raise ValueError('Letöltés megszakítva.')
            with op.open(Request(release.url,headers={'User-Agent':'Fisch-AI update checker'}),timeout=30) as src:
                while True:
                    if time.monotonic()-started>600 or cancel and cancel.is_set():raise TimeoutError('Letöltés megszakadt vagy lejárt.')
                    b=src.read(256*1024)
                    if not b:break
                    done+=len(b)
                    if done>release.size:raise ValueError('Fájlméret eltér.')
                    out.write(b);digestor.update(b)
                    if progress:progress(done,release.size)
            out.flush();os.fsync(out.fileno())
        if done!=release.size or digestor.hexdigest()!=digest:raise ValueError('SHA-256 vagy méret eltérés; a program nem települ.')
        dest=folder/release.name
        os.replace(path,dest)
        return dest
    finally:
        Path(path).unlink(missing_ok=True)
