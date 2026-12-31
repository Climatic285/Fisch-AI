"""One-shot, time-limited start requests. No game input before focus is verified."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class StartResult:
    state:str
    kind:str|None=None
    seconds:int=0

class StartGate:
    def __init__(self,delay=5.,window=15.):
        if delay<0 or window<=delay:raise ValueError('Érvénytelen indítási idő.')
        self.delay=delay;self.window=window;self.cancel()
    @property
    def pending(self):return self.kind is not None
    def arm(self,kind,now):
        if kind not in ('fish','prompt','observe'):raise ValueError('Ismeretlen indítási mód.')
        if self.pending:return False
        self.kind=kind;self.earliest=now+self.delay;self.deadline=now+self.window;return True
    def cancel(self):
        self.kind=None;self.earliest=0.;self.deadline=0.
    def poll(self,now,focused):
        if not self.pending:return StartResult('IDLE')
        kind=self.kind
        if now>=self.deadline:
            self.cancel();return StartResult('TIMEOUT',kind)
        if now<self.earliest:return StartResult('COUNTDOWN',kind,max(1,math.ceil(self.earliest-now)))
        if not focused:return StartResult('WAIT_FOCUS',kind,max(1,math.ceil(self.deadline-now)))
        self.cancel();return StartResult('READY',kind)
