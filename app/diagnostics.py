"""Bounded local detection trace; no image, account, path, key or network data.

The caller exports explicitly through the existing diagnostic button. Only
validated, fresh gameplay detections are stored. The trace is never uploaded by
community learning and is replaced when a new session starts.
"""
from collections import deque
import math

KINDS={'WAIT','SHAKE','REEL'}
PHASES={'READY','CAST','BITE','REEL','COOLDOWN','PAUSED'}
SOURCES={'standard','geometry','empty_track','hint_track','warm_track','recent_geometry'}
MODES={'FISH','OBSERVE','PROMPT'}


def number(v,lo,hi):
    if v is None:return None
    try:v=float(v)
    except (TypeError,ValueError,OverflowError):return None
    if not math.isfinite(v) or not lo<=v<=hi:return None
    return round(v,3)


class DetectionTrace:
    def __init__(self):self.rows=deque(maxlen=900);self.begin('FISH')
    def begin(self,mode,rod=None):
        self.rows.clear();self.mode=mode if mode in MODES else 'FISH';self.rod=rod;self.start=None;self.last=None
    def add(self,stamp,d,phase):
        if not math.isfinite(stamp) or (self.last is not None and stamp-self.last<.095):return
        if self.start is None:self.start=stamp
        self.last=stamp;r=d.reel
        data={'t':round(stamp-self.start,3),'kind':d.kind if d.kind in KINDS else 'WAIT',
              'phase':phase if phase in PHASES else 'READY','confidence':number(d.confidence,0,1),
              'reel_visible':bool(d.reel_visible),'idle_visible':bool(d.idle_visible),
              'selected_shake':bool(d.selected),'result':d.result if d.result in ('success','loss') else None,
              'result_sampled':bool(d.result_sampled)}
        if r is not None:
            data['reel']={'left':number(r.left,0,640),'right':number(r.right,0,640),
                          'fish':number(r.fish,0,640),'y':number(r.y,0,360),
                          'confidence':number(r.confidence,0,1),'source':r.source if r.source in SOURCES else 'standard',
                          'progress':number(r.progress,0,1) if r.progress_valid else None}
        self.rows.append(data)
        while self.rows and data['t']-self.rows[0]['t']>90:self.rows.popleft()
    def export(self):
        return {'seconds_max':90,'mode':self.mode,'rod':self.rod,'frames':list(self.rows)}
