"""Persistent, bounded contextual-bandit learning for the reel controller.
Outcome labels are estimates unless explicitly confirmed by a player. No model or
process memory is downloaded, modified, or uploaded.
"""
from dataclasses import dataclass
from pathlib import Path
from collections import deque
from storage import backup
import copy, json, math, os, shutil, time, uuid

@dataclass(frozen=True)
class Policy:
    name:str
    prediction:float
    damping:float
    hysteresis:float
    max_prediction:float

POLICIES={p.name:p for p in [Policy('Kiegyensúlyozott',.075,.10,.035,22),Policy('Gyors követés',.115,.075,.025,28),Policy('Stabil követés',.045,.16,.045,16),Policy('Előrejelző',.135,.13,.032,31),Policy('Finom korrekció',.060,.095,.020,20)]}
DEFAULT=next(iter(POLICIES.values()))
OUTCOMES=('estimated_success','estimated_loss','uncertain','interrupted','no_reel','confirmed_success','confirmed_loss')
OUTCOME_LABELS={'estimated_success':'Becsült siker','estimated_loss':'Valószínű veszteség','uncertain':'Bizonytalan','interrupted':'Megszakított','no_reel':'Nem volt horgászcsík','confirmed_success':'Megerősített siker','confirmed_loss':'Megerősített veszteség'}


def default_path():
    import sys
    if sys.platform=='darwin':return Path.home()/'Library'/'Application Support'/'FischAI'/'learning_v1.json'
    root=Path(os.environ.get('LOCALAPPDATA') or (Path.home()/'.local'/'share'))
    return root/'FischAI'/'learning_v1.json'


def empty_state():
    return {'version':1,'total':0,'counts':{k:0 for k in OUTCOMES},'contexts':{},'recent':[]}


def context_for(mode,width):
    band='keskeny' if width<90 else 'közepes' if width<120 else 'széles'
    return ('SHAKE' if mode=='SHAKE' else 'DIREKT')+' / '+band


class Episode:
    def __init__(self,mode,width,policy,t):
        self.context=context_for(mode,width);self.policy=policy;self.start=t;self.last_t=t
        self.samples=0;self.good=0;self.inside=0;self.abs_error=0.;self.max_progress=0.;self.last_progress=0.;self.recent=deque(maxlen=10);self.last_good=None;self.max_speed=0.;self.prev_fish=None;self.prev_fish_t=None;self.progress_samples=0;self.last_progress_t=None
    def observe(self,r,t):
        self.samples+=1;self.last_t=t
        if r.confidence>=.52 and r.progress_valid:
            self.progress_samples+=1;self.last_progress_t=t;self.last_progress=max(0.,min(1.,float(r.progress)));self.max_progress=max(self.max_progress,self.last_progress);self.recent.append(self.last_progress)
        if r.fish is None or r.confidence<.60:return
        self.good+=1;self.last_good=t
        self.inside+=int(r.left<=r.fish<=r.right);self.abs_error+=abs(r.fish-r.center)/max(1,r.right-r.left)
        if self.prev_fish is not None and t>self.prev_fish_t:self.max_speed=max(self.max_speed,min(1000.,abs(r.fish-self.prev_fish)/(t-self.prev_fish_t)))
        self.prev_fish=r.fish;self.prev_fish_t=t
    def metrics(self,t):
        return {'seconds':round(max(0.,t-self.start),2),'samples':self.samples,'tracked':self.good,'tracking_ratio':round(self.good/max(1,self.samples),3),'inside_ratio':round(self.inside/max(1,self.good),3),'mean_error':round(self.abs_error/max(1,self.good),3),'progress_max':round(self.max_progress,3),'progress_last':round(self.last_progress,3),'progress_samples':self.progress_samples,'max_fish_speed':round(self.max_speed,1)}
    def outcome(self,t):
        # Never label a missing UI as a lost fish on its own. Require multiple
        # tracked frames and a recent, observable progress collapse or completion.
        if self.good<5 or self.progress_samples<5 or self.last_progress_t is None or t-self.last_progress_t>1.5:return 'uncertain'
        if self.last_progress>=.91 and len(self.recent)>=2 and self.recent[-2]>=.82:return 'estimated_success'
        if len(self.recent)>=5 and self.max_progress>=.21 and self.last_progress<=.09 and self.max_progress-self.last_progress>=.16 and sum(self.recent[-i] for i in range(1,4))/3<=.12:return 'estimated_loss'
        return 'uncertain'


class Learner:
    def __init__(self,path=None,enabled=True,persist=True):
        self.path=Path(path) if path is not None else default_path();self.enabled=enabled;self.persist=persist;self.state=empty_state();self.error='';self.blocked=False;self.repaired=0
        if persist and self.path.exists():
            try:
                if self.path.stat().st_size>16000000:raise ValueError('Túl nagy adatfájl.')
                loaded=json.loads(self.path.read_text(encoding='utf-8'));self._validate(loaded);self.state=loaded
            except Exception as e:
                self.error='A tanulási fájl nem olvasható; nincs felülírva: '+str(e);self.blocked=True
            if not self.blocked and self.enabled:self._repair_legacy_results()
    def _repair_legacy_results(self):
        # The old automatic message-only classification was unsafe below
        # terminal progress. Keep the records as uncertain, not as losses.
        def suspect(e):
            m=e['metrics'];progress=m.get('progress_max')
            return (e['outcome']=='confirmed_success' and
                    e.get('reason')=='Játékbeli eredményüzenet (automatikus).' and
                    isinstance(progress,(int,float)) and 0<=progress<.95)
        matches=[e for e in self.state['recent'] if suspect(e)]
        if not matches:return
        original=copy.deepcopy(self.state)
        try:
            backup=self.path.with_name(f'{self.path.stem}.before-v092-{uuid.uuid4().hex[:8]}.json')
            shutil.copy2(self.path,backup)
            if backup.read_bytes()!=self.path.read_bytes():raise IOError("Hibás mentés.")
            for e in matches:
                arm=self._arm(e['context'],e['policy'])
                arm['weight']=max(0.,arm['weight']-e['weight'])
                arm['value']=max(0.,arm['value']-e['weight']*e['reward'])
                self.state['counts']['confirmed_success']-=1
                self.state['counts']['uncertain']+=1
                e.update(outcome='uncertain',weight=0.,reward=0.,reason='0.9.2: a régi automatikus siker nem igazolható; eredeti adat mentve.')
            self._validate(self.state)
            if not self.save():
                self.state=original
                return
            self.repaired=len(matches)
        except (OSError,ValueError) as e:
            self.state=original;self.error='A korábbi bizonytalan eredmények javítása nem sikerült: '+str(e)
    @staticmethod
    def _validate(state):
        if not isinstance(state,dict) or type(state.get('version'))!=int or state.get('version')!=1:raise ValueError('Ismeretlen formátum.')
        if type(state.get('total')) is not int or state['total']<0:raise ValueError('Hibás összesítés.')
        if not isinstance(state.get('contexts'),dict) or not isinstance(state.get('recent'),list) or not isinstance(state.get('counts'),dict):raise ValueError('Hiányzó adatok.')
        for k in OUTCOMES:
            if type(state['counts'].get(k)) is not int or state['counts'][k]<0:raise ValueError('Hibás számláló.')
        if sum(state['counts'].values())!=state['total']:raise ValueError('Inkonzisztens összesítés.')
        for name,c in state['contexts'].items():
            if not isinstance(name,str) or not isinstance(c,dict):raise ValueError('Hibás kontextus.')
            for k,v in c.items():
                if k not in POLICIES or not isinstance(v,dict) or not all(isinstance(v.get(z),(int,float)) and math.isfinite(v[z]) for z in ('n','weight','value')) or min(v['n'],v['weight'],v['value'])<0:raise ValueError('Hibás stratégia.')
        ids=set()
        for event in state['recent']:
            if not isinstance(event,dict) or not isinstance(event.get('id'),str) or not event['id'] or event['id'] in ids:raise ValueError('Hibás azonosító.')
            ids.add(event['id'])
            for k,v in event.get('metrics',{}).items():
                if type(v) not in (int,float) or not math.isfinite(v) or v<0 or (k in ('inside_ratio','tracking_ratio','progress_last','progress_max') and v>1):raise ValueError('Hibás mérés.')

            if not isinstance(event,dict) or event.get('outcome') not in OUTCOMES or event.get('policy') not in POLICIES or not isinstance(event.get('metrics'),dict) or not isinstance(event.get('context'),str):raise ValueError('Hibás esemény.')
            if not all(isinstance(event.get(z),(int,float)) and math.isfinite(event[z]) and 0<=event[z]<=1 for z in ('reward','weight')):raise ValueError('Hibás jutalom.')
            if event['context'] not in state['contexts'] or event['policy'] not in state['contexts'][event['context']]:raise ValueError('Hiányzó stratégia.')
    def save(self):
        if not self.persist:return True
        if self.blocked:return False
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True);tmp=self.path.with_name(self.path.name+'.'+uuid.uuid4().hex+'.tmp')
            try:
                with tmp.open('w',encoding='utf-8') as f:json.dump(self.state,f,ensure_ascii=False,indent=2,allow_nan=False);f.flush();os.fsync(f.fileno())
                os.replace(tmp,self.path)
            finally:
                if tmp.exists():tmp.unlink()
            self.error='';return True
        except OSError as e:self.error='Nem sikerült elmenteni a tanulást: '+str(e);return False
    def _arm(self,context,name):
        return self.state['contexts'].setdefault(context,{}).setdefault(name,{'n':0,'weight':0.,'value':0.})
    def select(self,context):
        if not self.enabled or self.blocked:return DEFAULT
        arms=self.state['contexts'].get(context,{})
        total=sum(v.get('rated',v['weight']) for v in arms.values())
        evidence=sum(v['weight'] for v in arms.values())
        if total==0 or evidence<.01:return DEFAULT
        last=next((e for e in reversed(self.state['recent']) if e['context']==context and e['weight']>0),None)
        fail=last is not None and last['outcome'] in ('estimated_loss','confirmed_loss')
        untried=[name for name in POLICIES if arms.get(name,{}).get('weight',0)<.01]
        if untried and (fail or total%4==0):return POLICIES[untried[0]]
        def score(name):
            a=arms.get(name,{'n':0,'weight':0.,'value':0.});prior=.60 if name==DEFAULT.name else .55
            mean=(a['value']+prior)/(a['weight']+1)
            bonus=.18*math.sqrt(math.log(evidence+2)/(a['weight']+1))
            return mean+bonus-(.08 if fail and last['policy']==name else 0)
        return POLICIES[max(POLICIES,key=score)]
    @staticmethod
    def reward(outcome,m):
        quality=max(0.,min(1.,.72*m.get('inside_ratio',0)+.28*m.get('progress_max',0)))
        enough=m.get('tracked',0)>=5 and m.get('tracking_ratio',0)>=.60
        if outcome=='confirmed_success':return .80+.20*quality,1.
        if outcome=='confirmed_loss':return .25*quality,1.
        if outcome=='estimated_success' and enough:return .80+.20*quality,.75
        if outcome=='estimated_loss' and enough:return .25*quality,.85
        # Unverified outcomes remain in the history, but do not reward or punish a strategy.
        if outcome=='uncertain':return 0.,0.
        return 0.,0.
    def record(self,context,policy,outcome,metrics,reason='',event_id=None,profile='',source='auto'):
        if not self.enabled:return None
        if outcome not in OUTCOMES:raise ValueError('Érvénytelen eredmény.')
        value,weight=self.reward(outcome,metrics)
        if source=='human':value=weight=0.
        event={'id':event_id or uuid.uuid4().hex,'profile':profile,'source':source,'original':outcome,'corrected':None,'at':time.strftime('%Y-%m-%d %H:%M:%S'),'context':context,'policy':policy.name,'outcome':outcome,'metrics':metrics,'reward':value,'weight':weight,'reason':reason}
        self.state['total']+=1;self.state['counts'][outcome]+=1
        arm=self._arm(context,policy.name);arm['rated']=arm.get('rated',arm['weight'])+int(weight>0);arm['n']+=1;arm['weight']+=weight;arm['value']+=weight*value
        self.state['recent']=(self.state['recent']+[event])[-1000:];self.save();return event
    def correct(self,uid,outcome,coach=None):
        if self.blocked or not self.enabled or outcome not in ('confirmed_success','confirmed_loss',None):raise ValueError('A javítás nem engedélyezett.')
        e=next((x for x in self.state['recent'] if x['id']==uid),None)
        if not e or e['outcome'] in ('no_reel','interrupted'):raise ValueError('Jelölj ki lezárt fogást.')
        if e.get('profile') and (coach is None or coach.profile!=e['profile']):raise ValueError('Töltsd be a fogáshoz tartozó botprofilt.')
        old=e['outcome'];new=outcome or e.get('original',old)
        if old==new:return e
        before=copy.deepcopy(self.state)
        arm=self._arm(e['context'],e['policy']);v,w=self.reward(new,e['metrics'])
        if e.get('source')=='human':v=w=0.
        arm['rated']=max(0,arm.get('rated',arm['weight'])+int(w>0)-int(e['weight']>0))
        arm['weight']=max(0,arm['weight']-e['weight']+w);arm['value']=max(0,arm['value']-e['weight']*e['reward']+v*w)
        self.state['counts'][old]-=1;self.state['counts'][new]+=1
        e.setdefault('original',old);e.update(outcome=new,corrected=outcome,reward=v,weight=w)
        try:
            if not self.save():raise IOError('A javítást nem sikerült menteni.')
        except Exception:self.state=before;raise
        if coach and e.get('profile'):coach.correct(uid,old,new,e.get('source')=='human')
        return e
    def confirm_latest(self,outcome):
        if not self.state['recent']:raise ValueError('Nincs esemény.')
        return self.correct(self.state['recent'][-1]['id'],outcome)
    def reset(self):
        if self.persist and self.path.exists():
            backup=self.path.with_name(f'{self.path.stem}.backup-{uuid.uuid4().hex[:8]}.json')
            self.path.replace(backup)
        self.state=empty_state();self.blocked=False;self.error='';self.save()
    def summary(self):
        c=self.state['counts'];return {'total':self.state['total'],'success':c['estimated_success']+c['confirmed_success'],'loss':c['estimated_loss']+c['confirmed_loss'],'uncertain':c['uncertain']+c['interrupted']+c['no_reel'],'confirmed':c['confirmed_success']+c['confirmed_loss']}
