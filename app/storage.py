from pathlib import Path
import shutil,uuid,threading,concurrent.futures,os,json,zipfile
pool=concurrent.futures.ThreadPoolExecutor(1)
def backup(path):
    if path.exists():
        target=path.with_name(path.name+'.'+uuid.uuid4().hex+'.bak')
        shutil.copy2(path,target)
        if path.read_bytes()!=target.read_bytes():raise IOError('Eltérő másolat.')
        return target
def restore(path,source):
    temp=path.with_name(path.name+'.restore')
    shutil.copy2(source,temp)
    if temp.read_bytes()!=source.read_bytes():raise IOError('Hibás visszaállítás.')
    os.replace(temp,path)
def check_npz(path):
    with zipfile.ZipFile(path) as z:
        if len(z.infolist())>32 or sum(f.file_size for f in z.infolist())>32000000:raise ValueError('Túl nagy modell.')
def write_json(path,d):
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        path.parent.mkdir(parents=True,exist_ok=True)
        with tmp.open('w',encoding='utf8') as f:json.dump(d,f,ensure_ascii=False,allow_nan=False);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
