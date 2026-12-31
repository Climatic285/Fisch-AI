"""Bounded local command planner and cancellable game-input sequence runner."""
from dataclasses import dataclass
from local_client import call,strict
import json, re, time, unicodedata
from urllib.request import Request, build_opener, ProxyHandler

@dataclass(frozen=True)
class Action:
    kind: str
    direction: str = ''
    seconds: float = 0.0
    count: int = 0
    def label(self):
        names={'forward':'Előre','back':'Hátra','left':'Balra','right':'Jobbra'}
        if self.kind=='move':return f'{names[self.direction]} • {self.seconds:g} mp'
        if self.kind=='jump':return f'Ugrás • {self.count}×'
        if self.kind=='wait':return f'Várakozás • {self.seconds:g} mp'
        if self.kind=='fish':return f'Horgászat • {self.count} becsült fogás'
        return 'Leállítás'


def fold(text):
    return ''.join(c for c in unicodedata.normalize('NFKD',text.lower()) if not unicodedata.combining(c))


def validate_plan(raw):
    if not isinstance(raw,list) or not 1<=len(raw)<=20:raise ValueError('A terv 1–20 lépést tartalmazhat.')
    plan=[];motion=0;fish=0
    for obj in raw:
        if not isinstance(obj,dict):raise ValueError('Érvénytelen lépés.')
        k=obj.get('kind')
        if k not in ('move','jump','wait','fish','stop'):raise ValueError('Ismeretlen művelet.')
        if set(obj)!={'move':{'kind','direction','seconds'},'wait':{'kind','seconds'},'stop':{'kind'},'jump':{'kind','count'},'fish':{'kind','count'}}[k]:raise ValueError('Hiányzó vagy többlet mező.')
        if k in ('move','wait'):
            sec=obj.get('seconds',1.)
            if isinstance(sec,bool) or not isinstance(sec,(float,int)) or not .1<=sec<=(10 if k=='move' else 30):raise ValueError('Mozgás 0,1–10 mp, várakozás 0,1–30 mp lehet.')
            direction=obj.get('direction','')
            if k=='move' and direction not in ('forward','back','left','right'):raise ValueError('Ismeretlen irány.')
            motion+=sec;plan.append(Action(k,direction if k=='move' else '',float(sec)))
        elif k in ('jump','fish'):
            count=obj.get('count',1)
            if type(count) is not int or not 1<=count<=5:raise ValueError('Ugrás/horgászat száma 1–5 lehet.')
            if k=='jump':motion+=count*.55
            else:fish+=count
            plan.append(Action(k,count=count))
        else:plan.append(Action(k))
    if motion>60 or fish>5:raise ValueError('A terv legfeljebb 60 mp mozgást/várakozást és 5 fogást tartalmazhat.')
    stops=[i for i,a in enumerate(plan) if a.kind=='stop']
    if stops and stops[0]!=len(plan)-1:raise ValueError('A leállításnak az utolsó lépésnek kell lennie.')
    return tuple(plan)


def parse_prompt(text):
    # Commas between digits are Hungarian decimal separators, not separators between actions.
    raw=fold(text.strip());raw=re.sub(r'(?<=\d),(?=\d)','.',raw)
    clauses=re.split(r'[;\n,]+|\b(?:majd|utana|azutan|es|then|and)\b',raw)
    out=[]
    for clause in clauses:
        q=clause.strip(' .!?');
        if not q:continue
        if re.fullmatch(r'stop|allj(?: meg)?|allitsd le|leallas',q):out.append({'kind':'stop'});continue
        m=re.fullmatch(r'(?:(?:menj|move) +)?(elore|hatra|balra|jobbra|forward|back|left|right|[wasd]|varj|varakozz|wait)(?: +(\d+(?:\.\d+)?) *(?:mp|masodperc(?:et|ig)?|s|sec|seconds?)?)?',q)
        if m:
            word,n=m.groups();obj=dict(kind='wait',seconds=float(n or 1))
            for direction,words in zip(('forward','back','left','right'),('elore forward w','hatra back s','balra left a','jobbra right d')):
                if word in words.split():obj.update(kind='move',direction=direction)
            out.append(obj);continue
        m=re.fullmatch(r'(ugorj|jump|horgassz|fish|fogj|catch)(?: +(egyszer|ketszer|haromszor|\d+)(?: *(halat|hal|fish|x|szer|szor))?)?',q)
        if m:
            word,n,unit=m.groups();jump=word in ('ugorj','jump')
            if not (jump and unit in ('halat','hal','fish')):
                v={'egyszer':1,'ketszer':2,'haromszor':3}.get(n,n or 1)
                out.append(dict(kind='jump' if jump else 'fish',count=int(v)));continue
        raise ValueError(f'Nem egyértelmű lépés „{q}”. Például „balra 1,5 mp” vagy „ugorj kétszer”.')
    return validate_plan(out)


def ollama_plan(text,model='qwen2.5:3b',cancel=None):
    """Optional: only a local, explicitly chosen Ollama model. No remote API or secret."""
    if not re.fullmatch(r'[A-Za-z0-9._:/-]{1,100}',model):raise ValueError('Érvénytelen helyi modellnév.')
    instruction=('Convert the Hungarian or English user instruction into JSON object {"actions":[...]} only. '
        'Allowed actions: {"kind":"move","direction":"forward|back|left|right","seconds":1}, '
        '{"kind":"wait","seconds":1}, {"kind":"jump","count":1}, {"kind":"fish","count":1}, {"kind":"stop"}. '
        'Only timed direction commands, no destinations, no geometry, no arbitrary code, no OS controls. '
        'If ambiguous, unsupported, or asking for navigation to a location, return {"error":"reason"}. '
        'Movement 0.1–10 seconds each, wait 0.1–30, counts 1–5, at most 20 actions and 60 seconds total.')
    payload={'model':model,'stream':False,'format':'json','messages':[{'role':'system','content':instruction},{'role':'user','content':text}]}
    expected=parse_prompt(text)
    result=strict(call('chat',payload,cancel))
    if type(result)!=dict or set(result)!={'actions'}:raise ValueError('Hibás terv.')
    if validate_plan(result['actions'])!=expected:raise ValueError('Az AI terve eltér a beírt utasítástól.')
    return expected


class PromptRunner:
    """One active action at a time; no arbitrary commands or unbounded loops."""
    KEYS={'forward':0x57,'back':0x53,'left':0x41,'right':0x44}
    def __init__(self,io,controller_factory,log=lambda s:None):
        self.io=io;self.controller_factory=controller_factory;self.log=log;self.plan=();self.index=0;self.phase='IDLE';self.action=None;self.until=0.;self.controller=None;self.jump_count=0;self.jump_down=False;self.fish_total=0
    @property
    def active(self):return self.phase=='RUNNING'
    @property
    def needs_vision(self):return self.active and self.action is not None and self.action.kind=='fish'
    def start(self,plan,t):
        if self.active:raise RuntimeError('Már fut egy terv.')
        self.plan=tuple(plan);self.index=0;self.phase='RUNNING';self.action=None;self.fish_total=0
        self.log('Prompt indítva.');self._next(t)
    def cancel(self,reason='Megállítva.'):
        old=self.controller;self.controller=None;self.phase='STOPPED';self.action=None
        self.io.release_all()
        if old is not None:old.cancel_episode(time.monotonic(),reason)
        self.log(reason)
    def _next(self,t):
        self.io.release_all();self.controller=None
        if self.index>=len(self.plan):self.phase='DONE';self.action=None;self.log('Prompt befejezve.');return
        a=self.plan[self.index];self.index+=1;self.action=a;self.log(f'{self.index}/{len(self.plan)} · {a.label()}')
        if a.kind=='move':
            self.io.key_down(self.KEYS[a.direction]);self.until=t+a.seconds
        elif a.kind=='wait':self.until=t+a.seconds
        elif a.kind=='jump':
            self.jump_count=a.count;self.jump_down=True;self.io.key_down(0x20);self.until=t+.12
        elif a.kind=='fish':
            self.controller=self.controller_factory();self.controller.reset(t);self.until=t+120*a.count
        else:self.cancel('Leállítási parancs.');self.phase='DONE'
    def tick(self,t,detection=None):
        if not self.active:return
        if not self.io.focused():self.cancel('A Roblox nincs előtérben.');return
        a=self.action
        if a.kind in ('move','wait'):
            if t>=self.until:self._next(t)
        elif a.kind=='jump' and t>=self.until:
            if self.jump_down:
                self.io.key_up(0x20);self.jump_count-=1;self.jump_down=False;self.until=t+.43
            elif self.jump_count==0:self._next(t)
            else:self.io.key_down(0x20);self.jump_down=True;self.until=t+.12
        elif a.kind=='fish':
            if t>=self.until:self.cancel('A horgászati időkorlát lejárt.');return
            if detection is not None:self.controller.tick(detection,t)
            if self.controller.phase=='PAUSED':self.cancel(self.controller.reason);return
            if self.controller.completed>=a.count:
                self.fish_total+=self.controller.completed;self._next(t)
