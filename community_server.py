"""Run behind a TLS reverse proxy for remote access. No access logs."""
import os,sys,sqlite3,json,time,secrets,threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parent/'app'))
from community import RODS,SIZE,strict
import re

class Store:
    def __init__(self,path):
        self.lock=threading.Lock()
        self.db=sqlite3.connect(path,check_same_thread=False)
        self.db.execute('CREATE TABLE IF NOT EXISTS catches(id TEXT PRIMARY KEY,slot TEXT,rod TEXT,win INTEGER,votes TEXT,ts INTEGER)')
        self.db.execute('CREATE INDEX IF NOT EXISTS recent ON catches(ts)')
    def process(self,slot,d):
        if type(d)!=dict or d.get('rod') not in RODS:raise ValueError()
        rod=d['rod']
        upload=set(d)!={'rod'}
        if upload:
            if set(d)!={'rod','id','human','win','votes'} or type(d['id'])!=str or not re.fullmatch('[a-f0-9]{32}',d['id']):raise ValueError()
            v=d['votes']
            if type(d['human'])!=bool or type(d['win'])!=bool or type(v)!=list or len(v)!=SIZE or any(type(x)!=int or abs(x)>1 for x in v):raise ValueError()
            if any(v) and not (d['human'] and d['win']):raise ValueError()
        now=int(time.time())
        with self.lock,self.db as db:
            db.execute('DELETE FROM catches WHERE ts<?',(now-30*86400,))
            if upload:
                if db.execute('SELECT count(*) FROM catches WHERE slot=? AND ts>?',(slot,now-60)).fetchone()[0]>=12:raise ValueError()
                db.execute('INSERT OR IGNORE INTO catches VALUES(?,?,?,?,?,?)',(d['id'],slot,rod,d['win'],json.dumps(v),now))
            users={}
            wins=total=0
            for key,won,raw in db.execute('SELECT slot,win,votes FROM catches WHERE rod=?',(rod,)):
                wins+=won;total+=1
                row=users.setdefault(key,[0]*SIZE)
                for i,x in enumerate(json.loads(raw)):row[i]+=x
            model=[]
            for i in range(SIZE):
                signs=[1 if row[i]>0 else -1 for row in users.values() if abs(row[i])>=3]
                s=sum(signs)
                model.append((1 if s>0 else -1) if len(signs)>=3 and abs(s)>=.6*len(signs) else 0)
            return dict(version=1,rod=rod,wins=wins,total=total,model=model)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def setup(self):
        super().setup()
        self.connection.settimeout(8)
    def do_POST(self):
        if self.path!='/v1':return self.send_error(404)
        auth=self.headers.get('Authorization','').encode()
        slot=next((k for k,v in self.server.keys.items() if secrets.compare_digest(auth,('Bearer '+v).encode())),None)
        if slot is None:return self.send_error(401)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=1024 or self.headers.get('Transfer-Encoding'):raise ValueError()
            res=self.server.store.process(slot,strict(self.rfile.read(n)))
        except (ValueError,TypeError,RecursionError):return self.send_error(400)
        raw=json.dumps(res).encode()
        self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)

if __name__=='__main__':
    folder=Path.home()/'.fisch-community'
    folder.mkdir(mode=0o700,exist_ok=True)
    file=folder/'keys.json'
    if not file.exists():
        with file.open('x') as f:json.dump({'local':secrets.token_urlsafe(32)},f)
        file.chmod(0o600)
    keys=strict(file.read_bytes())
    if not isinstance(keys,dict) or not keys or not all(k and isinstance(v,str) and re.fullmatch('[a-zA-Z0-9_-]{24,128}',v) for k,v in keys.items()) or len(set(keys.values()))!=len(keys):raise SystemExit('Hibás kulcslista.')
    server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
    server.store=Store(folder/'data.sqlite3');server.keys=keys
    print('http://127.0.0.1:8765  Kulcsfájl:',file,flush=True)
    server.serve_forever()
