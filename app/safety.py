import threading,time,queue
from dataclasses import dataclass
def shutdown(io,gate,controller,save):
    errors=[]
    for f in (getattr(io,'disarm',None),gate.cancel,getattr(io,'release_all',None),getattr(controller,'cancel_episode',None),save):
        if f:
            try:f(time.monotonic()) if f==getattr(controller,'cancel_episode',None) else f()
            except Exception as e:errors.append(type(e).__name__)
    return errors

@dataclass(frozen=True)
class View:
    rect:tuple
    def box(self):
        l,t,r,b=self.rect
        k=min((r-l)//16,(b-t)//9)
        if k<10:raise ValueError('Túl kicsi kliensablak.')
        return dict(left=l+(r-l-16*k)//2,top=t+(b-t-9*k)//2,width=16*k,height=9*k)
    def point(self,x,y):
        if not (0<=x<640 and 0<=y<360):raise ValueError('A pont a játékterületen kívül van.')
        m=self.box();return m['left']+int(x*m['width']/640),m['top']+int(y*m['height']/360)

class Watch:
    def __init__(self,read):
        self.read=read;self.events=queue.Queue();self.io=None;self.block=False;self.previous=set();self.done=threading.Event();self.generation=0;self.recovering=None
    def halt(self,reason):
        self.generation+=1;self.block=True
        if self.io:self.io.disarm()
        self.events.put((self.generation,reason))
    def sample(self):
        down={k for k in range(117,121) if self.read(k)}
        if 120 in down:
            if 120 not in self.previous:self.halt('F9 – leállítva.')
        elif self.block:
            if not down:self.block=False
        elif self.io and getattr(self.io,'armed',False) and not self.io.safe():
            io=self.io;stamp=getattr(io,'stamp',None);frame=getattr(io,'frame',None)
            # During automatic REEL only, a short capture backlog can recover.
            # Release all synthetic input immediately; never act on stale pixels.
            # Window/focus changes and extended gaps still disarm as before.
            recover=(getattr(io,'recover_frames',False) is True and isinstance(stamp,(int,float))
                     and frame is not None and .45<time.monotonic()-stamp<=2.
                     and io.focused() and io.view()==frame)
            if recover:
                if self.recovering is not io:io.release_all();self.recovering=io
            else:self.halt('Fókuszvesztés, képkiesés vagy túl hosszú lenyomás.')
        else:
            self.recovering=None
            if len(down)==1 and not self.previous:self.events.put((self.generation,next(iter(down))))
        self.previous=down
    def run(self):
        while not self.done.wait(.005):
            try:self.sample()
            except Exception:self.halt('Bemeneti hiba.');return
    def start(self):threading.Thread(target=self.run,daemon=True).start()

class Camera:
    def __init__(self,model):
        self.model=model;self.lock=threading.Lock();self.request=None;self.latest=None;self.done=threading.Event()
    def set(self,io,active=False,observe=False):
        with self.lock:
            if not io or not self.request or self.request[0]!=io:self.latest=None
            self.request=(io,active,observe) if io else None
    def take(self):
        with self.lock:r=self.latest;self.latest=None;return r
    def run(self):
        import mss,numpy as np
        last=None;scan=-1
        with mss.mss() as cap:
            while not self.done.wait(.008):
                req=self.request
                if not req:self.done.wait(.03);continue
                io,active,observe=req
                try:
                    if last is not io:self.model.prev_reel=None;self.model.reel_misses=0;self.model.reel_anchor_stamp=-1e9;last=io
                    if not io.focused():raise ValueError('A játékablak megváltozott.')
                    view=io.view();stamp=time.monotonic();img=cap.grab(view.box())
                    button=io.key(1) if observe and io.focused() else None
                    detect=self.model.detect(np.asarray(img)[:,:,:3][:,:,::-1].copy(),active,stamp-scan>=.12,stamp=stamp)
                    if detect.result_sampled:scan=stamp
                    data=(stamp,view,detect,button)
                except Exception as e:data=e
                with self.lock:
                    if self.request and self.request[0] is io:self.latest=data
    def start(self):threading.Thread(target=self.run,daemon=True).start()
