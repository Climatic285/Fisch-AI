"""Optional per-session sharing. Never scan stored catches or save credentials."""
import json, queue, re, threading, time, uuid
from collections import deque
from urllib.request import build_opener, ProxyHandler, Request
from urllib.parse import urlsplit
from local_client import LocalOnly, strict

from rod_catalog import choices,load
RODS=choices(load())
SIZE=18

def bucket(x):
    return 6*(int(x[0]>.05)-int(x[0]<-.05)+1)+2*(int(x[4]>.08)-int(x[4]<-.08)+1)+int(x[9]>.5)

def summary(coach,uid,outcome,human,rod):
    from neural import REAL,HUMAN,A
    if not uid or not coach.collect or outcome not in ('confirmed_success','confirmed_loss'):return
    votes=[0]*SIZE
    n=0
    for g,r in zip(reversed(coach.groups),reversed(coach.rows)):
        if g!=uid:break
        if not r[REAL] or bool(r[HUMAN])!=human or not r[7]:continue
        n+=1
        if human and outcome=='confirmed_success':votes[bucket(r)]+=1 if r[A] else -1
        if n>=256:break
    if n<12:return
    return dict(id=uuid.uuid4().hex,rod=rod,human=human,win=outcome=='confirmed_success',
                votes=[int(x>=3)-int(x<=-3) for x in votes])

def validate(d,allowed=RODS):
    if type(d)!=dict or set(d)!={'rod','wins','total','model','version'} or d['rod'] not in allowed:raise ValueError()
    if any(type(d[k])!=int for k in ('wins','total','version')) or not 0<=d['wins']<=d['total']<=100000000 or d['version']!=1:raise ValueError()
    v=d['model']
    if type(v)!=list or len(v)!=SIZE or any(type(i)!=int or i not in (-1,0,1) for i in v):raise ValueError()
    return d

def exchange(url,key,rod,payload):
    opener=build_opener(ProxyHandler({}),LocalOnly())
    req=Request(url+'/v1',data=json.dumps(payload or dict(rod=rod)).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    with opener.open(req,timeout=5) as f:
        raw=f.read(4097)
    if len(raw)>4096:raise ValueError()
    d=validate(strict(raw),(rod,))
    if d['rod']!=rod:raise ValueError()
    return d

class Link:
    def __init__(self,transport=exchange):
        self.transport=transport
        self.allowed_rods=RODS
        self.generation=0
        self.busy=False
        self.results=queue.Queue()
        self.off()
    def off(self):
        self.generation+=1
        self.send=self.use=False
        self.config=self.current=self.previous=None
        self.status='Kikapcsolva'
        self.next=0
        self.pending=deque(maxlen=120)
        self.retry_at=0
    def configure(self,url,key,rod,profile,send,use):
        self.off()
        if not (send or use):return
        url=url.strip().rstrip('/')
        u=urlsplit(url)
        if not (re.fullmatch(r'https://[a-zA-Z0-9.-]+(:[0-9]{1,5})?',url) or url=='http://127.0.0.1:8765') or (u.port is not None and u.port==0):raise ValueError()
        if rod not in self.allowed_rods or not re.fullmatch('[a-zA-Z0-9_-]{24,128}',key):raise ValueError()
        self.config=(url,key,rod,profile)
        self.send,self.use=send,use
        self.status='Csatlakozás…'
        self.start(None)
    def start(self,payload):
        if not self.config or self.busy or (payload and not self.send):return False
        self.busy=True
        gen=self.generation
        config=self.config
        self.next=time.monotonic()+300
        def job():
            result=None
            try:
                if gen==self.generation:result=self.transport(*config[:3],payload)
            except Exception:pass
            finally:self.results.put((gen,result,payload))
        threading.Thread(target=job,daemon=True).start()
        return True
    def submit(self,coach,uid,outcome,human):
        if not self.send or self.config[3]!=coach.profile:return
        data=summary(coach,uid,outcome,human,self.config[2])
        if data:
            # Memory-only queue. IDs survive retries; opt-out discards queued uploads.
            if len(self.pending)==self.pending.maxlen:
                self.status='A várakozási sor megtelt; az új fogás kimaradt.'
                return
            self.pending.append((data,0))
            self.flush()
    def flush(self):
        if not self.busy and self.send and self.pending and time.monotonic()>=self.retry_at:
            payload,_=self.pending[0]
            self.start(payload)
    def poll(self,profile):
        if self.config and profile!=self.config[3]:self.off()
        try:gen,d,payload=self.results.get_nowait()
        except queue.Empty:pass
        else:
            self.busy=False
            if gen==self.generation:
                if payload is not None and self.pending and self.pending[0][0]['id']==payload['id']:
                    _,attempts=self.pending[0]
                    if d is not None or attempts>=2:
                        self.pending.popleft()
                    else:
                        self.pending[0]=(payload,attempts+1)
                    self.retry_at=time.monotonic()+(15 if d is None else 5.2)
                if d is None:
                    self.status='Kapcsolati hiba. Helyi tanulás aktív.'
                    self.current=None
                else:
                    self.status=f"{d['rod']} · közös eredmény: {d['wins']} siker / {d['total']} fogás"
                    if self.use and d['model']!=self.current:
                        self.previous,self.current=self.current,d['model']
        self.flush()
        if self.config and not self.pending and time.monotonic()>=self.next:self.start(None)
    def rollback(self):
        self.generation+=1
        self.current,self.previous=self.previous,None
        self.use=False
        self.status='Előző közös modell rögzítve.' if self.current else 'Csak helyi modell.'
    def filter(self,x,action,baseline):
        if self.current is not None and x is not None and x[7]:
            vote=self.current[bucket(x)]
            if vote and (vote>0)!=bool(action):return baseline
        return action
