"""Small local neural policy, dense replay, and guarded imitation learning.

All stored samples are numerical reel geometry, button state and rewards.
No screenshot, general keyboard capture, or external game data is stored.
"""
from pathlib import Path
from storage import backup,check_npz,pool
from collections import deque
import hashlib, json, os, shutil, subprocess, tempfile, time, threading, queue, uuid
import numpy as np

N=11
SHAPES=((N,32),(32,),(32,24),(24,),(24,3),(3,))
KEYS=('w1','b1','w2','b2','w3','b3')
# row: state, action, next state, reward, terminal, imitation weight, real, human
A=N; NEXT=slice(N+1,2*N+1); R=2*N+1; DONE=R+1; IM=R+2; REAL=R+3; HUMAN=R+4; COL=HUMAN+1
MAX_ROWS=24000

def weights(seed=31):
    rng=np.random.default_rng(seed)
    return tuple((rng.normal(0,.12,s).astype(np.float32) if len(s)==2 else np.zeros(s,np.float32)) for s in SHAPES)

def forward(w,x):
    h1=np.tanh(x@w[0]+w[1]);h2=np.tanh(h1@w[2]+w[3]);return h2@w[4]+w[5]

def sigmoid(x):return 1/(1+np.exp(-np.clip(x,-24,24)))

def check_weights(w):
    return len(w)==len(SHAPES) and all(a.shape==s and np.isfinite(a).all() and np.abs(a).max()<100 for a,s in zip(w,SHAPES))

def feature(r,previous,t,last_action):
    """Same features for player and automatic control. No guessed movement on gaps."""
    if r is None or r.fish is None or r.confidence<.72 or not 25<=r.right-r.left<=230:return None
    width=max(25,r.right-r.left)
    error=(r.fish-r.center)/width
    fv=cv=0.;dt=.08;dp=0.
    if previous:
        p,pt=previous;dt=t-pt
        if not .015<=dt<=.40:return None
        fv=(r.fish-p.fish)/dt/450
        cv=(r.center-p.center)/dt/450
        if r.progress_valid and p.progress_valid:dp=(r.progress-p.progress)/dt
    return np.clip(np.asarray([error,(r.fish-320)/130,(r.center-320)/130,width/150,
                              fv,cv,r.progress if r.progress_valid else 0.,
                              float(r.progress_valid),dp,float(last_action),dt/.15],np.float32),-3,3)

def sample(x,action,nxt,reward,terminal=False,imitation=0.,real=True,human=False):
    return np.asarray([*x,int(bool(action)),*nxt,np.clip(reward,-1.5,1.5),float(terminal),
                       imitation,float(real),float(human)],np.float32)

def dense_reward(p,r,prev_action,action):
    w=max(25,r.right-r.left);pw=max(25,p.right-p.left)
    err=abs(r.fish-r.center)/w;old=abs(p.fish-p.center)/pw
    dp=r.progress-p.progress if r.progress_valid and p.progress_valid else 0.
    return float(np.clip(5*dp+.055*(1 if err<=.5 else -1)+.09*np.clip(old-err,-1,1)-.012*(prev_action!=action),-.7,.7))

class Trajectory:
    def __init__(self,human=False):
        self.human=human;self.last=None;self.action=False;self.pending=None;self.last_x=None;self.last_valid=None;self.final=None
    def clear_gap(self):self.last=None;self.pending=None;self.last_x=None
    def preview(self,r,t):
        previous=self.last if self.last and .015<=t-self.last[1]<=.40 else None
        return feature(r,previous,t,self.action)
    def observe(self,r,t,action):
        if r is None or r.fish is None or r.confidence<.72 or not 25<=r.right-r.left<=230:
            self.clear_gap();return None,None
        if self.last and t-self.last[1]<.040:return self.last_x,None
        if self.last and t-self.last[1]>.40:self.clear_gap()
        x=feature(r,self.last,t,self.action)
        if x is None:self.clear_gap();return None,None
        row=None
        if self.pending is not None:
            px,pa,pr=self.pending
            reward=dense_reward(pr,r,pa,action)
            # Only imitate a player's reliable, useful movement, not a mistake
            # during lost tracking or collapsing progress.
            good=(self.human and pr.progress_valid and r.progress_valid and
                  min(pr.confidence,r.confidence)>=.78 and r.progress>=pr.progress-.003 and
                  abs(r.fish-r.center)<=.52*(r.right-r.left))
            row=sample(px,pa,x,reward,imitation=1. if good else 0.,human=self.human)
        self.last=(r,t);self.action=bool(action);self.pending=(x,bool(action),r)
        self.last_x=x;self.last_valid=t;self.final=self.pending
        return x,row
    def terminal(self,outcome,t):
        if not self.final or self.last_valid is None or t-self.last_valid>4.5:return None
        if outcome not in ('confirmed_success','confirmed_loss','estimated_loss'):return None
        x,a,r=self.final
        return sample(x,a,x,1. if outcome=='confirmed_success' else (-1. if outcome=='confirmed_loss' else -.6),True,human=self.human)

def split_replay(rows):
    # Hold out contiguous groups, rather than adjacent samples scattered across
    # both sets. Validation always uses real game samples, never simulation.
    real_idx=np.flatnonzero(rows[:,REAL]>.5)
    if len(real_idx)<80:return None
    val_idx=real_idx[((np.arange(len(real_idx))//12)%5)==4]
    if len(val_idx)<12:return None
    keep=np.ones(len(rows),bool);keep[val_idx]=False
    tr,va=rows[keep],rows[val_idx]
    # Do not let many toy samples drown out the player's actual experience.
    live=tr[tr[:,REAL]>.5];toy=tr[tr[:,REAL]<.5]
    if len(toy)>len(live):
        rng=np.random.default_rng(42);toy=toy[rng.choice(len(toy),len(live),replace=False)]
    tr=np.concatenate((live,toy))
    if min(np.bincount(tr[tr[:,REAL]>.5,A].astype(int),minlength=2))<8 or min(np.bincount(va[:,A].astype(int),minlength=2))<3:return None
    return tr,va

def targets(w,rows):
    q=forward(w,rows[:,NEXT])[:,1:]
    return np.clip(rows[:,R]+.86*(1-rows[:,DONE])*q.max(axis=1),-2,2)

def score(w,rows,y):
    p=forward(w,rows[:,:N]);a=rows[:,A].astype(int);q=p[np.arange(len(rows)),a+1]
    qe=float(np.mean((q-y)**2))
    im=rows[:,IM];bce=np.logaddexp(0,p[:,0])-a*p[:,0]
    return qe+float(np.sum(im*bce)/max(1,im.sum())),qe,float(np.sum(im*bce)/max(1,im.sum()))

def train_numpy(w,train,test,steps=110,seed=59):
    """Two-hidden-layer MLP; TD action values and weighted imitation BCE."""
    rng=np.random.default_rng(seed);w=[x.copy() for x in w];base=tuple(x.copy() for x in w)
    ty=targets(base,train);vy=targets(base,test)
    m=[np.zeros_like(x) for x in w];v=[np.zeros_like(x) for x in w]
    best=[x.copy() for x in w];best_score=score(base,test,vy)[0]
    for step in range(1,steps+1):
        ids=rng.integers(0,len(train),size=min(192,len(train)));b=train[ids];x=b[:,:N];a=b[:,A].astype(int);y=ty[ids]
        h1=np.tanh(x@w[0]+w[1]);h2=np.tanh(h1@w[2]+w[3]);pred=h2@w[4]+w[5]
        # Q learning on all reliable transitions; positive demo segments add
        # a second supervised learning signal. Synthetic rows weigh less.
        weight=np.where(b[:,REAL]>.5,1.,.25).astype(np.float32);delta=np.zeros_like(pred)
        delta[np.arange(len(b)),a+1]=2*np.clip(pred[np.arange(len(b)),a+1]-y,-1.5,1.5)*weight/len(b)
        iw=b[:,IM]*weight
        delta[:,0]=(sigmoid(pred[:,0])-a)*iw/max(1.,iw.sum())
        dh2=(delta@w[4].T)*(1-h2*h2);dh1=(dh2@w[2].T)*(1-h1*h1)
        grads=[x.T@dh1,dh1.sum(0),h1.T@dh2,dh2.sum(0),h2.T@delta,delta.sum(0)]
        for j,g in enumerate(grads):
            g=np.clip(g,-2,2);m[j]=.9*m[j]+.1*g;v[j]=.999*v[j]+.001*g*g
            w[j]-=.003*(m[j]/(1-.9**step))/(np.sqrt(v[j]/(1-.999**step))+1e-8)
        if step%10==0:
            s=score(w,test,vy)[0]
            if s<best_score and check_weights(w):best_score=s;best=[x.copy() for x in w]
    return tuple(best)

def simulate(n=3200,seed=31):
    """Toy dynamics, deliberately not a reconstruction of the game."""
    rng=np.random.default_rng(seed);rows=[]
    for ep in range(max(1,n//80)):
        width=rng.uniform(65,145);fish=320.;center=320.;fv=rng.uniform(-70,70);cv=0.;progress=.15;down=0
        for k in range(80):
            error=(fish-center)/width
            x=np.clip(np.array([error,(fish-320)/130,(center-320)/130,width/150,fv/450,cv/450,progress,1.,0.,down,.5],np.float32),-3,3)
            desired=int((fish+fv*.10)-(center+cv*.12)>0)
            a=desired if rng.random()>.22 else 1-desired
            cv=np.clip(cv+(190 if a else -190)*.075,-170,170)*.94
            fv=np.clip(fv+rng.normal(0,20),-135,135)
            fish=np.clip(fish+fv*.075,202,438);center=np.clip(center+cv*.075,198+width/2,442-width/2)
            inside=abs(fish-center)<=width/2;dp=.009 if inside else -.013;progress=np.clip(progress+dp,0,1)
            nx=np.clip(np.array([(fish-center)/width,(fish-320)/130,(center-320)/130,width/150,fv/450,cv/450,progress,1.,dp/.075,a,.5],np.float32),-3,3)
            rows.append(sample(x,a,nx,5*dp+(.055 if inside else -.055),imitation=.35 if a==desired else 0.,real=False))
            down=a
    return np.array(rows[:n],np.float32)

def atomic_npz(path,**values):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with tmp.open('wb') as f:np.savez(f,**values);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if tmp.exists():tmp.unlink()

def gpu_trainer(root):
    p=root/'AITrainer'/'Scripts'/'python.exe'
    worker=Path(__file__).with_name('torch_worker.py')
    return (p,worker) if p.is_file() and worker.is_file() and (root/'AITrainer'/'cuda-ready.txt').is_file() else None

def train_torch_external(backend,w,tr,va):
    # Isolated Python environment; large Torch files need not be bundled into
    # the main Windows executable. Only numerical arrays leave this process.
    p,worker=backend
    with tempfile.TemporaryDirectory(prefix='fisch-neural-') as td:
        src=Path(td)/'job.npz';dst=Path(td)/'result.npz'
        np.savez(src,train=tr,test=va,**dict(zip(KEYS,w)))
        flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
        args=[str(p),str(worker),str(src),str(dst)]
        # PyInstaller's Windows DLL directory must not leak into another
        # interpreter (the isolated Torch environment has its own DLLs).
        if os.name=='nt':
            import ctypes
            kernel=ctypes.windll.kernel32
            kernel.GetDllDirectoryW.argtypes=[ctypes.c_uint32,ctypes.c_wchar_p];kernel.GetDllDirectoryW.restype=ctypes.c_uint32
            kernel.SetDllDirectoryW.argtypes=[ctypes.c_wchar_p];kernel.SetDllDirectoryW.restype=ctypes.c_int
            buf=ctypes.create_unicode_buffer(32768)
            kernel.GetDllDirectoryW(len(buf),buf)
            kernel.SetDllDirectoryW(None)
            try:proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=flags)
            finally:kernel.SetDllDirectoryW(buf.value or None)
        else:proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=flags)
        try:proc.communicate(timeout=90)
        except subprocess.TimeoutExpired:
            proc.kill();proc.communicate();raise
        if proc.returncode or not dst.exists():raise RuntimeError('PyTorch/CUDA nem elérhető; CPU tanítás.');
        with np.load(dst,allow_pickle=False) as data:
            out=tuple(data[k].copy() for k in KEYS);device=str(data['device'].item())
        if not check_weights(out):raise ValueError('Hibás PyTorch modell.')
        return out,device

class Coach:
    """One selected rod profile. Immutable inference weights; background training."""
    def __init__(self,root,profile='Alapértelmezett',persist=True,prefer_gpu=True,background=True):
        self.root=Path(root);self.profile=profile.strip()[:70] or 'Alapértelmezett';self.persist=persist;self.prefer_gpu=prefer_gpu;self.background=background
        slug=hashlib.sha256(self.profile.casefold().encode()).hexdigest()[:20]
        self.path=self.root/'Neural'/(slug+'.npz');self.w=weights();self.backup=tuple(a.copy() for a in self.w);self.rows=deque(maxlen=MAX_ROWS)
        self.ready=False;self.imitation_ready=False;self.q_ready=False;self.backup_ready=False;self.trainings=0;self.rejected=0;self.real_total=0;self.human_total=0;self.demo_total=0;self.human_catches=0;self.human_losses=0;self.auto_catches=0;self.auto_losses=0;self.last_score=None
        self.last_device='NumPy CPU';self.error='';self.status='Mintagyűjtés';self.changed=0;self.last_train=-1e9;self.busy=False;self.result=queue.Queue();self.generation=0;self.assisted_outcomes=deque(maxlen=8);self.baseline_outcomes=deque(maxlen=12);self.assist_enabled=True;self.blocked=False
        self.groups=deque(maxlen=MAX_ROWS);self.collect=True;self.async_save=False;self.retrain=False;self.final_test=None;self.synthetic_job=False
        if self.persist and self.path.exists():self.load()
    def load(self):
        try:
            check_npz(self.path)
            with np.load(self.path,allow_pickle=False) as d:
                w=tuple(d[k].copy() for k in KEYS);backup=tuple(d['prev_'+k].copy() for k in KEYS);rows=d['rows']
                if not check_weights(w) or not check_weights(backup) or rows.ndim!=2 or rows.shape[1]!=COL or len(rows)>MAX_ROWS or not np.isfinite(rows).all():
                    raise ValueError('Hibás modell.')
                meta=json.loads(str(d['meta'].item()))
                if type(meta)!=dict or type(meta.get('version',1))!=int or meta.get('version',1) not in (1,2):raise ValueError('Hibás formátum.')
                if meta.get('profile',self.profile).casefold()!=self.profile.casefold():raise ValueError('Más botprofilhoz tartozó modell.')
                if any(a.dtype.kind!='f' for a in (*w,*backup)):raise ValueError('Hibás súlytípus.')
                if rows.dtype.kind!='f' or np.any(abs(rows)>3.01) or not np.isin(rows[:,[A,DONE,REAL,HUMAN]],[0,1]).all() or np.any((rows[:,IM]<0)|(rows[:,IM]>1)):raise ValueError('Hibás minták.')
                for k in ('real_total','trainings','rejected','human_total','demo_total','human_catches','human_losses','auto_catches','auto_losses'):
                    if type(meta.get(k,0))!=int or meta.get(k,0)<0:raise ValueError('Hibás számláló.')
                for k in ('ready','backup_ready','imitation_ready','q_ready','retrain'):
                    if type(meta.get(k,False))!=bool:raise ValueError('Hibás állapot.')
                if meta.get('last_score') is not None and (type(meta['last_score']) not in (int,float) or not np.isfinite(meta['last_score']) or meta['last_score']<0):raise ValueError('Hibás mérőszám.')
                for k in ('baseline_outcomes','assisted_outcomes'):
                    if not isinstance(meta.get(k,[]),list) or any(type(x)!=int or x not in (0,1) for x in meta.get(k,[])):raise ValueError('Hibás eredmény.')
                if meta.get('version',1)==2:
                    groups=d['groups']
                    if groups.shape!=(len(rows),) or groups.dtype.kind!='U':raise ValueError('Hibás csoportok.')
                    self.groups.extend(groups.tolist())
                else:
                    from storage import backup as preserve
                    preserve(self.path);self.groups.extend(['']*len(rows))
                self.retrain=meta.get('retrain',False)
            self.w=w;self.backup=backup;self.rows.extend(rows.astype(np.float32))
            for key in ('trainings','rejected','real_total','human_total','demo_total','human_catches','human_losses','auto_catches','auto_losses'):
                setattr(self,key,max(0,int(meta.get(key,0))))
            self.ready=bool(meta.get('ready'));self.imitation_ready=bool(meta.get('imitation_ready'));self.q_ready=bool(meta.get('q_ready'));self.backup_ready=bool(meta.get('backup_ready'))
            if self.retrain or meta.get('version',1)==1:
                self.ready=self.q_ready=self.imitation_ready=self.backup_ready=False
            self.last_score=meta.get('last_score');self.last_device=meta.get('last_device','NumPy CPU')
            self.baseline_outcomes.extend(meta.get('baseline_outcomes',[]));self.assisted_outcomes.extend(meta.get('assisted_outcomes',[]))
            self.status='Mentett modell betöltve' if self.ready else 'Mintagyűjtés'
        except Exception as e:self.error='A neurális modell nem olvasható; megőrizve: '+str(e);self.blocked=True;self.ready=False
    def save(self):
        if not self.persist or self.blocked:return
        try:
            meta={k:getattr(self,k) for k in ('trainings','rejected','real_total','human_total','demo_total','human_catches','human_losses','auto_catches','auto_losses','ready','imitation_ready','q_ready','backup_ready','last_score','last_device')}
            meta.update(version=2,retrain=self.retrain,profile=self.profile,baseline_outcomes=list(self.baseline_outcomes),assisted_outcomes=list(self.assisted_outcomes))
            arr=np.array(self.rows,np.float32).reshape(-1,COL)
            job=pool.submit if self.async_save else lambda f,*a,**kw:f(*a,**kw)
            self.writing=job(atomic_npz,self.path,groups=np.asarray(self.groups,dtype='U40'),rows=arr,meta=np.asarray(json.dumps(meta,ensure_ascii=False)),**dict(zip(KEYS,self.w)),**{'prev_'+k:x for k,x in zip(KEYS,self.backup)})
        except Exception as e:self.error='Mentési hiba: '+str(e)
    def correct(self,uid,old,new,human):
        if self.blocked:return
        for outcome,n in ((old,-1),(new,1)):
            if outcome in ('confirmed_success','confirmed_loss','estimated_loss'):
                k=('human_' if human else 'auto_')+('catches' if outcome=='confirmed_success' else 'losses')
                setattr(self,k,max(0,getattr(self,k)+n))
        for g,r in zip(self.groups,self.rows):
            if g==uid and r[DONE]:r[R]={'confirmed_success':1,'confirmed_loss':-1,'estimated_loss':-.6}.get(new,0)
        self.baseline_outcomes.clear();self.assisted_outcomes.clear();self.generation+=1
        self.retrain=True;self.ready=False;self.changed=len(self.rows);self.status='Javított eredmény – újratanítás szükséges';self.save()
    def add(self,row,uid=''):
        if not self.collect:return
        if self.blocked or row is None or row.shape!=(COL,) or not np.isfinite(row).all():return
        self.groups.append(uid or "");self.rows.append(row.copy());self.changed+=1
        if row[REAL]>.5:
            self.real_total+=1
            if row[HUMAN]>.5:
                self.human_total+=1
                if row[IM]>.5:self.demo_total+=1
    def add_simulation(self):
        real=[r for r in self.rows if r[REAL]>.5]
        self.groups=deque([g for g,r in zip(self.groups,self.rows) if r[REAL]>.5],maxlen=MAX_ROWS)
        self.rows=deque(real,maxlen=MAX_ROWS)
        room=max(0,MAX_ROWS-len(real))
        sim=simulate(min(3200,room),seed=31+self.trainings)
        for row in sim:self.add(row)
        self.status=f'{len(sim)} szimulált minta hozzáadva (valós ellenőrzés szükséges).'
        return len(sim)
    def fit_job(self,w,tr,va,backend,generation,real_validation):
        device='NumPy CPU';error=''
        try:
            if backend:
                try:new,device=train_torch_external(backend,w,tr,va)
                except Exception as e:error=str(e);new=train_numpy(w,tr,va)
            else:new=train_numpy(w,tr,va)
            y=targets(w,va);old,old_q,old_im=score(w,va,y);val,new_q,new_im=score(new,va,y)
            demo=va[:,IM]>.5
            labels=va[demo,A].astype(int)
            pred=(forward(new,va[demo,:N])[:,0]>=0).astype(int)
            accuracy=float(np.mean(pred==labels)) if len(labels) else 0.
            imitate=bool(real_validation and len(labels)>=10 and min(np.bincount(labels,minlength=2))>=3 and accuracy>=.60 and new_im<=old_im+.02)
            q_ok=bool(real_validation and new_q<=old_q+.005)
            # Require validation improvement. Frozen TD targets keep the
            # comparison consistent for the two candidates.
            accept=check_weights(new) and np.isfinite(val) and val<old-1e-5
            self.result.put((new,accept,float(val),device,error,generation,real_validation,imitate,q_ok))
        except Exception as e:self.result.put((w,False,None,device,str(e),generation,False,False,False))
    def request_training(self,now=None,force=False):
        now=time.monotonic() if now is None else now
        if self.busy or self.blocked or (self.changed<1 and not force):return False
        if not force and (self.changed<32 or now-self.last_train<12):return False
        rows=np.array(self.rows,np.float32).reshape(-1,COL);sets=None;real_validation=False
        ids=list(dict.fromkeys(g for g in self.groups if g))
        if ids:
            groups=np.asarray(self.groups)
            if len(ids)>=3:
                # The first two completed catches remain locked for test and validation.
                self.final_test=rows[groups==ids[0]]
                va=rows[groups==ids[1]];tr=rows[(groups!=ids[0])&(groups!=ids[1])&((groups!='')|(rows[:,REAL]==0))]
                live=tr[tr[:,REAL]==1];tr=np.concatenate((live,tr[tr[:,REAL]==0][:len(live)]))
                if len(va)>=12 and len(live)>=32 and len(self.final_test)>=12 and len(set(tr[tr[:,REAL]==1,A]))==2:
                    sets=(tr,va);real_validation=True
            # Never mix held-out catches into a warm-up job.
        else:
            sets=split_replay(rows)
            real_validation=bool(sets and not self.persist)
            if self.persist and sets:real_validation=False
        if sets is None:
            # Warm-up can train a simulated candidate, but it does not unlock
            # control. Only held-out real data is allowed to enable assistance.
            syn=rows[rows[:,REAL]<.5]
            if len(syn)<800 or not force:return False
            sets=(syn[:-160],syn[-160:])
        tr,va=sets;self.busy=True;self.changed=0;self.last_train=now;self.status='Neurális háló tanítása a háttérben'
        w=weights() if self.retrain else tuple(a.copy() for a in self.w);backend=gpu_trainer(self.root) if self.prefer_gpu else None
        if self.background:threading.Thread(target=self.fit_job,args=(w,tr,va,backend,self.generation,real_validation),daemon=True).start()
        else:self.fit_job(w,tr,va,backend,self.generation,real_validation)
        return True
    def poll(self):
        if not self.busy:return False
        try:new,accept,loss,device,error,generation,real_validation,imitate,q_ok=self.result.get_nowait()
        except queue.Empty:return False
        self.busy=False
        if generation!=self.generation:return True
        self.last_device=device;self.error=error or ''
        if accept:
            self.backup=tuple(a.copy() for a in self.w);self.backup_ready=self.ready
            self.w=tuple(a.copy() for a in new);self.trainings+=1;self.last_score=loss
            real=[r for r in self.rows if r[REAL]>.5]
            counts=np.bincount([int(r[A]) for r in real],minlength=2)
            if real_validation:self.retrain=False
            self.imitation_ready=imitate;self.q_ready=q_ok
            self.ready=bool(real_validation and len(real)>=160 and min(counts)>=24 and (imitate or q_ok))
            if real_validation and self.final_test is not None:
                self.test_loss=score(self.w,self.final_test,targets(self.backup,self.final_test))[0]
            self.status='Új modell elfogadva' if self.ready else 'Tanulás folyamatban; még nincs elég valós minta'
        else:self.rejected+=1;self.status='Régi modell megtartva (validáció)'
        self.save();return True
    def suggest(self,x,error,width,baseline):
        """Bounded advice: never override a strong geometric correction."""
        if not self.ready or not self.assist_enabled or x is None or not np.isfinite(x).all():return baseline,False
        if abs(error)>max(4.,.15*width) or abs(float(x[0]))>.28:return baseline,False
        p=forward(self.w,x);prob=float(sigmoid(p[0]));q0,q1=map(float,p[1:])
        if self.imitation_ready and self.demo_total>=35 and (prob>=.79 or prob<=.21):
            proposed=prob>=.79
            if (q1-q0)*(1 if proposed else -1)>=-.06:return proposed,proposed!=baseline
        if self.q_ready and abs(q1-q0)>=.28 and self.trainings>=2:
            proposed=q1>q0;return proposed,proposed!=baseline
        return baseline,False
    def outcome(self,outcome,human,assisted):
        if outcome not in ('confirmed_success','confirmed_loss','estimated_loss'):return
        success=outcome=='confirmed_success'
        if human:
            if success:self.human_catches+=1
            else:self.human_losses+=1
        else:
            if success:self.auto_catches+=1
            else:self.auto_losses+=1
            results=self.assisted_outcomes if assisted else self.baseline_outcomes
            if outcome=='estimated_loss':self.save();return
            results.append(int(success))
            # Roll back only on repeated verified losses, not a single fish.
            # Compare to actual uninfluenced catches when available.
            if assisted and len(self.assisted_outcomes)>=4 and len(self.baseline_outcomes)>=3:
                rate=sum(self.assisted_outcomes)/len(self.assisted_outcomes)
                baseline=(sum(self.baseline_outcomes)/len(self.baseline_outcomes)) if len(self.baseline_outcomes)>=3 else .65
                if rate<=.25 and baseline-rate>=.35:
                    self.w=tuple(a.copy() for a in self.backup);self.ready=self.backup_ready
                    self.generation+=1;self.rejected+=1;self.status='Visszaállítás: rosszabb valós eredmény';self.assisted_outcomes.clear()
                    # Wait for new validated training before another assist.
                    self.ready=False;self.imitation_ready=False;self.q_ready=False
        self.save()
    def stats(self):
        return dict(profile=self.profile,real=self.real_total,human=self.human_total,demo=self.demo_total,
                    training=self.trainings,rejected=self.rejected,ready=self.ready,device=self.last_device,status=self.status,
                    human_catches=self.human_catches,human_losses=self.human_losses,auto_catches=self.auto_catches,auto_losses=self.auto_losses,
                    stored=len(self.rows),loss=self.last_score)
