"""Fisch AI Beta — Windows local desktop helper and offline video diagnostics.
Optional network services; no process injection or Roblox memory modification.
"""
import uuid,threading
from safety import View
import argparse, csv, os, sys, time
# The small network does not benefit from many BLAS threads. Keep gameplay responsive.
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
from pathlib import Path
from vision import Vision, normalize


def analyze_video(path, model, output):
    from replay import replay,video_frames
    print(replay(video_frames(path),model,output))

from learning import DEFAULT, Episode, context_for, OUTCOME_LABELS
from neural import Trajectory


class PassiveInput:
    """No delegates to Win32 input. Observation is mechanically read-only."""
    def press(self):pass
    def release(self):pass
    def move(self,*args):pass
    def click(self,*args):pass
    def tap_navigation_toggle(self):return False
    def tap_enter(self):return False



class Controller:
    def __init__(self,io,cast_duration=.7,auto_cast=True,learner=None,retry_losses=True,on_event=None,confirm_reel=True,on_status=None,shake_method="mouse",coach=None,observe_only=False):
        self.observe_only=bool(observe_only);self.coach=coach;self.io=PassiveInput() if self.observe_only else io; self.cast_duration=cast_duration; self.auto_cast=auto_cast and not self.observe_only; self.learner=learner if not self.observe_only or coach else None;self.uid=None;self.last_event=None; self.retry_losses=retry_losses; self.on_event=on_event or (lambda event:None);self.confirm_reel=confirm_reel;self.on_status=on_status or (lambda msg:None)
        self.shake_method=shake_method;self.completed=0; self.losses=0; self.unknown=0; self.consecutive_losses=0; self.reset(time.monotonic())
    def reset(self,t):
        self.io.release(); self.phase='READY'; self.since=t; self.last_reel=t; self.progress=0.; self.last_shake=None; self.shake_candidate=None; self.last_click=-1e9; self.last_center=None; self.last_fish=None; self.last_t=t; self.reason=''; self.mode='AUTO';self.velocity=0.;self.fish_velocity=0.
        self.episode=None;self.policy=DEFAULT;self.attempt_started=False;self.attempt_start=t;self.reel_candidate=None;self.shake_seen=0;self.shake_last_time=-1e9;self.recovery_count=0;self.reel_progress_first=None;self.reel_progress_min=1.;self.recovery_shake=None;self.recovery_shake_seen=0;self.recovery_shake_time=-1e9
        self.reel_committed=False;self.cooldown_duration=1.8;self.last_reel_presence=t;self.idle_since=None;self.idle_frames=0;self.last_presence_notice=-1e9
        self.result_kind='';self.result_count=0;self.result_serial=0;self.result_floor=0
        self.result_first=-1e9;self.result_absent_since=None;self.result_absent_n=0;self.result_event=None
        self._reset_nav();self._reset_neural();self.ready_times=[];self.last_change=t;self.geometry=None;self.last_valid_progress=None;self.begin=t;self.down_at=None
    def _reset_neural(self):
        self.neural_trace=Trajectory(self.observe_only) if self.coach is not None else None
        self.neural_buffer=[];self.neural_action=False;self.neural_assisted=False
    def _neural_observe(self,r,t,action):
        if self.neural_trace is None:return
        _,row=self.neural_trace.observe(r,t,action)
        if row is not None:self.neural_buffer.append(row)
        if self._committed():
            for sample in self.neural_buffer:self.coach.add(sample,self.uid)
            self.neural_buffer.clear()
        elif len(self.neural_buffer)>200:self.neural_buffer=self.neural_buffer[-200:]
    def _neural_gap(self):
        if self.neural_trace is not None:self.neural_trace.clear_gap()
        self.neural_action=False
    def _control_gap(self,t):
        # Never use pre-gap velocities or stale actions on a reacquired target.
        self.io.release();self.down_at=None;self.last_center=None;self.last_fish=None
        self.last_t=t;self.velocity=0.;self.fish_velocity=0.;self._neural_gap()
    def _neural_end(self,outcome,t):
        if self.neural_trace is not None and self._committed():
            row=self.neural_trace.terminal(outcome,t)
            if row is not None:self.coach.add(row,self.uid)
            self.coach.outcome(outcome,self.observe_only,self.neural_assisted)
            link=getattr(self.coach,'community',None)
            if link and link.generation==getattr(self,'share_generation',None):
                link.submit(self.coach,self.uid,outcome,self.observe_only)
        self._reset_neural()
    def _reset_nav(self):
        self.nav_known_active=False;self.nav_attempts=0;self.nav_last_toggle=-1e9
        self.nav_last_ring=-1e9;self.nav_unselected_since=None;self.nav_retry_on_at=None
        self.nav_candidate=None;self.nav_seen=0;self.nav_warned=False;self.nav_lost_logged=False
    def _toggle_nav(self,t,reason):
        if self.io.tap_navigation_toggle():
            self.nav_last_toggle=t;self.nav_attempts+=1;self.on_status(reason)
            return True
        return False
    def _leave_nav(self,t):
        if self.shake_method=='nav' and self.nav_known_active:
            self._toggle_nav(t,'UI Navigation kikapcsolása a horgászcsíkhoz.')
        self._reset_nav()
    def _navigation_shake(self,d,t,strong):
        p=d.shake
        if d.selected and d.selection_confidence>=.78:
            previous=self.nav_candidate
            if previous and t-self.nav_last_ring<=.45 and max(abs(previous[0]-p[0]),abs(previous[1]-p[1]))<=12:self.nav_seen+=1
            else:self.nav_seen=1
            if self.nav_lost_logged:self.on_status('SHAKE kék kijelölés újra megtalálva.')
            self.nav_lost_logged=False;self.nav_candidate=p;self.nav_last_ring=t
            self.nav_known_active=True;self.nav_attempts=0;self.nav_warned=False
            self.nav_retry_on_at=None;self.nav_unselected_since=None
            same=self.last_shake and max(abs(self.last_shake[0]-p[0]),abs(self.last_shake[1]-p[1]))<10
            if self.nav_seen>=2 and t-self.last_click>(.38 if same else .085):
                if self.io.tap_enter():
                    self.last_shake=p;self.last_click=t
                    self.on_status(f'SHAKE Enter – kék körvonal ({d.selection_confidence:.0%})')
            return
        # The ring disappeared. Never send Enter on a stale or unselected target.
        if t-self.nav_last_ring>.45:self.nav_candidate=None;self.nav_seen=0
        if not strong:return
        if self.nav_unselected_since is None:self.nav_unselected_since=t
        # A controlled off/on reacquisition if we previously saw the focus ring.
        if self.nav_retry_on_at is not None:
            if t>=self.nav_retry_on_at:
                if self._toggle_nav(t,'UI Navigation újra bekapcsolása; kijelölés keresése.'):
                    self.nav_retry_on_at=None
            return
        if t-self.nav_unselected_since<.45 or t-self.nav_last_toggle<.95:return
        if self.nav_attempts>=4:
            if not self.nav_warned:
                self.on_status('SHAKE látható, de kék kijelölés nincs. Ellenőrizd: Roblox Settings → UI Navigation Toggle = On.')
                self.nav_warned=True
            return
        if self.nav_known_active:
            if t-self.nav_last_ring<1.10:return
            if self._toggle_nav(t,'SHAKE kijelölés elveszett – UI Navigation újraszinkronizálása.'):
                self.nav_known_active=False;self.nav_retry_on_at=t+.35
        else:self._toggle_nav(t,'UI Navigation váltása; kék SHAKE kijelölés keresése.')
    def _navigation_missing(self,t):
        # Missing images are a search state, not a click, loss, or pause.
        if t-self.nav_last_ring>.45:self.nav_candidate=None;self.nav_seen=0
        if t-self.shake_last_time>.65:self.nav_unselected_since=None
        if self.nav_known_active and t-self.nav_last_ring>.60 and not self.nav_lost_logged:
            self.on_status('A kék SHAKE kijelölés eltűnt; új cél keresése a teljes képernyőn.')
            self.nav_lost_logged=True
    def pause(self,reason):
        self.io.release();self.phase='PAUSED';self.reason=reason
    def _record(self,outcome,t,reason=''):
        ep=self.episode
        if self.learner is not None:
            if ep is not None:
                profile=self.coach.profile if self.coach else ''
                event=self.learner.record(ep.context,ep.policy,outcome,ep.metrics(t),reason,self.uid,profile,'human' if self.observe_only else 'auto')
                self.last_event=event
            else:
                context=('SHAKE' if self.mode=='SHAKE' else 'DIREKT')+' / nincs csík'
                event=self.learner.record(context,DEFAULT,outcome,{'seconds':round(max(0.,t-self.attempt_start),2),'samples':0,'tracked':0,'tracking_ratio':0.,'inside_ratio':0.,'mean_error':0.,'progress_max':0.,'progress_last':0.,'max_fish_speed':0.},reason)
            if event is not None:self.on_event(event)
        self.episode=None;self.attempt_started=False
    def cancel_episode(self,t,reason='Megszakítva.'):
        self.io.release()
        try:
            if self.episode is not None or self.attempt_started:self._record('interrupted',t,reason)
        finally:
            self.episode=None;self.attempt_started=False;self._reset_neural()
    def _observe_result(self,d,t):
        """Associate a notification with one episode; stale visible messages cannot
        count again. Two observations are required and brief flicker is tolerated."""
        if not d.result_sampled:return
        kind=d.result if d.result in ('success','loss') and d.result_confidence>=.70 else ''
        if not kind:
            if self.result_absent_since is None:self.result_absent_since=t
            self.result_absent_n+=1
            if self.result_absent_n>=3 and t-self.result_absent_since>=1.0:
                self.result_kind='';self.result_count=0
            return
        self.result_absent_since=None;self.result_absent_n=0
        if kind!=self.result_kind:
            self.result_kind=kind;self.result_serial+=1;self.result_first=t;self.result_count=1
        else:self.result_count+=1
        if self.result_count==2:
            self.result_event=(self.result_serial,kind,self.result_first,t)
    def _visual_outcome(self):
        event=self.result_event;ep=self.episode
        if not event or not ep:return None
        serial,kind,first,confirmed=event
        if self.now-confirmed>3 or self.now-first>4 or ep.last_progress_t is None or self.now-ep.last_progress_t>4 or confirmed-first>2.5:return None
        if serial<=self.result_floor or first<ep.start or first<self.last_reel_presence-2.0:return None
        # The message can come from the preceding catch. A success is only
        # accepted if the CURRENT progress also reached its terminal range.
        # In particular, the reported 86% must never be treated as success.
        if kind=='success':
            if ep.progress_samples<2 or ep.max_progress<.95 or ep.last_progress<.94:return None
            if len(ep.recent)<2 or ep.recent[-2]<.82:return None
            return 'confirmed_success'
        if ep.progress_samples>=2 and ep.last_progress<=.15:return 'confirmed_loss'
        return None
    def _estimated_outcome(self):
        visual=self._visual_outcome()
        if visual and self._idle_confirmed(self.now) and self.now-self.last_reel_presence>=1.8:return visual
        outcome=self.episode.outcome(self.last_reel+.8) if self.episode else 'uncertain'
        # High progress alone is not proof of a landed fish.
        return outcome if outcome=='estimated_loss' else 'uncertain'
    def _observe_presence(self,d,t):
        if d.kind=='REEL' or d.reel_visible:
            self.last_reel_presence=t;self.idle_since=None;self.idle_frames=0
        elif d.idle_visible:
            if self.idle_since is None:self.idle_since=t
            self.idle_frames+=1
        else:self.idle_since=None;self.idle_frames=0
    def _idle_confirmed(self,t):
        return self.idle_since is not None and self.idle_frames>=2 and t-self.idle_since>=.45
    def _finish(self,outcome,t,reason):
        self.io.release()
        if self.episode:
            m=self.episode.metrics(t)
            self.on_status(f"Eredmény: {OUTCOME_LABELS.get(outcome,outcome)} | maximum {m['progress_max']:.0%}, utolsó {m['progress_last']:.0%} | {reason}")
        self.down_at=None;self._neural_end(outcome,t);self._record(outcome,t,reason);self.reel_committed=False;self.mode='AUTO';self.reel_candidate=None
        self.result_floor=self.result_serial;self.last_fish=None;self.last_center=None;self.progress=0.
        if outcome in ('estimated_success','confirmed_success'):
            self.completed+=1;self.consecutive_losses=0;self.cooldown_duration=1.8
        else:
            if outcome in ('estimated_loss','confirmed_loss'):self.losses+=1
            else:self.unknown+=1
            self.consecutive_losses+=1
            if not self.retry_losses and self.auto_cast:
                self.pause('A veszteség vagy bizonytalan eredmény utáni újrapróbálkozás ki van kapcsolva.');return
            # Repeated losses slow down retries instead of ending the session.
            self.cooldown_duration=min(10.,1.8+1.25*max(0,self.consecutive_losses-1))
        if self.observe_only:self.cooldown_duration=.7
        self.phase='COOLDOWN';self.since=t
        self.on_status(f'Következő ciklus előtti várakozás: {self.cooldown_duration:.1f} mp.')
    def _start_reel(self,r,t):
        link=getattr(self.coach,'community',None)
        self.share_generation=link.generation if link and link.send else None
        self.uid=uuid.uuid4().hex;self.last_change=t;self._reset_neural();self._leave_nav(t);self.reel_committed=False;self.last_reel_presence=t;self.idle_since=None;self.idle_frames=0;self.result_floor=self.result_serial;self.phase='REEL'; self.since=t; self.last_center=None; self.last_fish=None; self.progress=0.; self.velocity=0.;self.fish_velocity=0.;self.last_t=t;self.geometry=None;self.last_valid_progress=None;self.down_at=None;self.reel_candidate=None;self.reel_progress_first=None;self.reel_progress_min=1.
        width=r.right-r.left;context=context_for(self.mode,width)
        if self.coach:context=self.coach.profile+' / '+context
        self.policy=self.learner.select(context) if self.learner is not None else DEFAULT
        self.episode=Episode(self.mode,width,self.policy,t);self.episode.context=context;self.attempt_started=True;self.on_status('REEL: horgászcsík megerősítve.')
    def _candidate_gap(self,t,visible,contradiction=False):
        """One short, independently supported dropout is not a new bite.

        Missing frames never count, refresh the last sample, or issue input.
        A real SHAKE/hotbar or a longer gap invalidates the candidate.
        """
        c=self.reel_candidate
        if (c and visible and not contradiction and 0<=t-c['last']<=.24
                and t-c['start']<=.65 and c['misses']==0):
            c['misses']=1;return
        self.reel_candidate=None
    def _confirm(self,r,t,visible=False):
        if not self.confirm_reel:return True
        width=r.right-r.left;c=self.reel_candidate
        matching=bool(c and 0<t-c['last']<=.45 and t-c['start']<=.65 and abs(r.y-c['y'])<=6
                      and abs(width-c['width'])<=max(12,c['width']*.28))
        if not matching:self.reel_candidate=None
        # A weak frame can continue only the SAME recent track, and only
        # with actual progress. Never borrow confidence from another shape.
        if r.fish is None or r.confidence<(.76 if matching and r.progress_valid else .80):
            self._candidate_gap(t,visible);return False
        if matching:
            c['count']+=1;c['last']=t;c['y']=r.y;c['width']=width;c['misses']=0;c['samples'].append((t,r));c['samples']=c['samples'][-6:]
        else:
            c={'start':t,'last':t,'count':1,'y':r.y,'width':width,'misses':0,'samples':[(t,r)]};self.reel_candidate=c
        return c['count']>=3 and t-c['start']>=.07
    def _committed(self):
        if not self.confirm_reel:return True
        if self.reel_committed:return True
        ep=self.episode
        if ep is None:return False
        self.reel_committed=bool(ep.good>=5 and ep.good/max(1,ep.samples)>=.60 and ep.last_t-ep.start>=.30 and (ep.max_progress-self.reel_progress_min>=.035 or ep.last_progress>=.91))
        return self.reel_committed
    def _process_shake(self,d,t):
        p=d.shake
        if p is None:return
        self.mode='SHAKE';self.phase='BITE';self.since=t;self.reel_candidate=None
        if not self.attempt_started:self.attempt_started=True;self.attempt_start=t
        if self.observe_only:return
        old=self.shake_candidate
        if old is not None and t-self.shake_last_time<.45 and abs(old[0]-p[0])<10 and abs(old[1]-p[1])<10:self.shake_seen+=1
        else:self.shake_seen=1
        self.shake_candidate=p;self.shake_last_time=t
        same=self.last_shake and abs(self.last_shake[0]-p[0])<9 and abs(self.last_shake[1]-p[1])<9
        if self.shake_method=='nav':
            self._navigation_shake(d,t,d.confidence>=.53 or self.shake_seen>=2);return
        # Strong matches can be clicked immediately; ambiguous ones need two observations.
        if (d.confidence>=.53 or self.shake_seen>=2) and t-self.last_click>(.38 if same else .065):
            self.io.click(*p); self.last_shake=p;self.last_click=t;self.on_status(f'SHAKE kattintás: {p[0]}, {p[1]} ({d.confidence:.2f})')
    def _discard_candidate(self,t,why):
        self.io.release();self._reset_neural();self.episode=None;self.reel_committed=False;self.reel_candidate=None;self.last_center=None;self.last_fish=None;self.progress=0.;self.recovery_count+=1;self.phase='BITE';self.since=t
        self.on_status(why+' Tovább keresem a SHAKE-et és a valódi horgászcsíkot.')
    def tick(self,d,t,observed_action=None):
        if self.phase=='PAUSED': return
        if not self.observe_only and self.auto_cast and self.phase=='READY' and t-self.since>20:self.pause('Nincs igazolt készenlét. Ellenőrizd a játékfelületet.');return
        if self.phase=='REEL':
            r=d.reel if d.kind=='REEL' else None
            if r is not None and r.fish is not None and r.confidence>=.72:
                g=(r.left,r.right,r.fish,r.y)
                p=round(r.progress,2) if r.progress_valid else None
                if g!=self.geometry or (p is not None and p!=self.last_valid_progress):self.last_change=t
                self.geometry=g
                if p is not None:self.last_valid_progress=p
            # A reliable moving marker is activity even without a progress stripe.
            # Keep the absolute and frozen-image timeouts; a long legitimate hold
            # is handled by a short release on a fresh frame, not by pausing.
            if t-self.last_change>12 or t-self.since>180:
                self.pause('A horgászcsík megállt vagy túl sokáig nem volt követhető.');return
        if self.phase=='COOLDOWN' and t-self.since<self.cooldown_duration:return
        if self.phase=='COOLDOWN' and d.kind=='SHAKE' and t-self.since<=self.cooldown_duration+.1:return
        if d.kind=='SHAKE' and t-self.begin<=.1:return
        if d.kind=='WAIT' and d.idle_visible and not d.reel_visible and self.phase=='READY':
            self.ready_times=[v for v in self.ready_times if t-v<=.65]+[t]
        else:self.ready_times=[]
        self.now=t;self._observe_result(d,t)
        if self.phase=='REEL':self._observe_presence(d,t)
        if not self.observe_only and self.attempt_started and t-self.attempt_start>75 and (self.phase=='BITE' or (self.phase=='REEL' and not self._committed())):
            self._record('no_reel',t,'A kapáskeresés időkorlátja lejárt.');self.pause('Nem található megerősített SHAKE vagy REEL. Küldj képernyőképet a játékról.');return
        if self.phase=='CAST':
            if t-self.since>=self.cast_duration:
                self.io.release(); self.phase='BITE'; self.since=t;self.cast_guard=t+.1;self.on_status('Horog bedobva. SHAKE vagy REEL keresése.')
            else:return
        if self.phase=='BITE' and d.kind=='SHAKE' and t<=getattr(self,'cast_guard',-1):return
        if d.kind=='REEL' and d.reel is not None:
            if self.phase=='COOLDOWN' and t-self.since<self.cooldown_duration:
                self.io.release();return  # old fading bar, not a new fishing cycle
            self.recovery_shake=None;self.recovery_shake_seen=0
            r=d.reel
            if self.phase!='REEL':
                if not self.attempt_started:self.attempt_started=True;self.attempt_start=t
                if self.phase!='BITE':self.phase='BITE';self.since=t
                if not self._confirm(r,t,d.reel_visible):self.io.release();return
                # Early reliable observations belong to the same catch. Keep
                # their measured progress/geometry after confirmation, without
                # retroactively training a synthetic mouse action.
                preliminary=list(self.reel_candidate['samples'][:-1]) if self.reel_candidate else []
                self._start_reel(r,t)
                if preliminary:
                    self.episode.start=preliminary[0][0]
                    for seen,sample in preliminary:
                        self.episode.observe(sample,seen)
                        if sample.progress_valid:
                            self.reel_progress_min=min(self.reel_progress_min,sample.progress)
                            self.progress=max(self.progress,sample.progress)
            self.last_reel=t; self.last_reel_presence=t; self.idle_since=None; self.idle_frames=0
            if r.progress_valid:self.progress=max(self.progress,r.progress)
            self.episode.observe(r,t)
            # A visible REEL always wins over a result message. Keep tracking
            # until the bar and its independent instructional prompt are gone.
            if r.fish is None or r.confidence<.72:
                self._control_gap(t);return
            if r.progress_valid:self.reel_progress_min=min(self.reel_progress_min,r.progress)
            if self.observe_only:
                # The actual left mouse button is read only by the focused
                # window's passive dashboard, not by this controller.
                if observed_action is not None:self._neural_observe(r,t,bool(observed_action))
                return
            # Measure elapsed time, not loop frequency. Clip sudden pixel jitter
            # before using it as velocity; never extrapolate across a frame gap.
            elapsed=t-self.last_t
            if self.last_center is None or not .012<=elapsed<=.30:
                self.velocity=self.fish_velocity=0.
            else:
                dt=elapsed;v=max(-420.,min(420.,(r.center-self.last_center)/dt))
                fv=max(-420.,min(420.,(r.fish-self.last_fish)/dt))
                alpha=dt/(.055+dt);fast=dt/(.035+dt)
                self.velocity+=(v-self.velocity)*alpha
                self.fish_velocity+=(fv-self.fish_velocity)*fast
            p=self.policy;width=r.right-r.left
            horizon=p.prediction+.04+(.025 if width<90 else 0.)
            prediction=max(194.,min(446.,r.fish+max(-p.max_prediction,min(p.max_prediction,self.fish_velocity*horizon))))
            # Anticipate braking when the bar is approaching the fish too fast.
            # Bound the correction by bar width; a sudden reversal must not
            # cause a large speculative move. The learned policy still sets
            # the base prediction, damping and deadband for each rod.
            relative=self.velocity-self.fish_velocity
            braking=.45*max(-.55*width,min(.55*width,relative*abs(relative)/520.))
            error=prediction-(r.center+(p.damping+.065)*self.velocity+braking)
            tolerance=max(1.5,min(8.,width*p.hysteresis))
            baseline=True if error>tolerance else (False if error<-tolerance else self.neural_action)
            action=baseline
            if self.neural_trace is not None:
                x=self.neural_trace.preview(r,t)
                action,influenced=self.coach.suggest(x,error,r.right-r.left,baseline)
                link=getattr(self.coach,'community',None)
                if link and influenced:
                    action=link.filter(x,action,baseline)
                    influenced=action!=baseline
                self.neural_assisted=self.neural_assisted or influenced
            # Keep the independent 6-second watchdog intact. A fresh, reliable
            # frame permits a single short release before that deadline.
            if action and self.down_at is not None and t-self.down_at>=4.8:action=False
            self._neural_observe(r,t,action)
            self.down_at=(self.down_at if self.down_at is not None else t) if action else None
            if action:self.io.press()
            else:self.io.release()
            self.neural_action=action
            self.last_center=r.center; self.last_fish=r.fish; self.last_t=t
            return
        if self.phase!='REEL':
            self._candidate_gap(t,d.kind=='WAIT' and d.reel_visible,d.kind=='SHAKE' or d.idle_visible)
        else:self.reel_candidate=None
        if self.phase=='REEL':
            self._control_gap(t)
            confirmed=self._committed()
            if d.reel_visible:
                if t-self.last_reel>.75 and t-self.last_presence_notice>3:
                    self.last_presence_notice=t;self.on_status('REEL még látható, a jelölőt újrakeresem; nincs lezárás vagy újradobás.')
                return
            gap=t-self.last_reel_presence
            visual=self._estimated_outcome()
            if visual in ('confirmed_success','confirmed_loss'):
                self._finish(visual,t,'Játékbeli eredményüzenet + végállapot ellenőrizve.');return
            shake_valid=False
            if self.confirm_reel and d.kind=='SHAKE' and d.shake is not None and d.confidence>=.39:
                pos=d.shake;old=self.recovery_shake
                if old and t-self.recovery_shake_time<.45 and abs(old[0]-pos[0])<10 and abs(old[1]-pos[1])<10:self.recovery_shake_seen+=1
                else:self.recovery_shake_seen=1
                self.recovery_shake=pos;self.recovery_shake_time=t
                shake_valid=d.confidence>=.45 or self.recovery_shake_seen>=2
            if shake_valid:
                # A visible SHAKE is direct evidence that the game is not currently in REEL.
                if self.recovery_shake_seen>=2:
                    self.shake_candidate=d.shake;self.shake_seen=1;self.shake_last_time=t-.01
                if not confirmed:
                    self._discard_candidate(t,'Korai téves REEL, SHAKE felismerve.');self._process_shake(d,t);return
                if gap>=1.8 and (d.selected or self.recovery_shake_seen>=2):
                    outcome=self._estimated_outcome()
                    self._finish(outcome,t,'Új SHAKE jelzés; előző ciklus lezárása.')
                    if self.phase!='PAUSED':self._process_shake(d,t)
                    return
            # Brief or extended frame dropouts do not prove a reel ended.
            if gap<(.8 if not self.confirm_reel else (1.8 if confirmed else .65)):return
            if self.confirm_reel and not confirmed:
                if gap<2.5:return
                self._discard_candidate(t,'Nem igazolható REEL-észlelés.');return
            outcome=self._estimated_outcome()
            if outcome=='estimated_loss' and gap>=1.8 and self._idle_confirmed(t):
                self._finish(outcome,t,'A horgászcsík eltűnt, a haladás lezuhant, az eszköztár visszatért.');return
            # No trustworthy conclusion: wait longer and recast only when the
            # hotbar has actually reappeared. Never infer success at 86% or
            # finish just because the detector lost the target.
            if gap>=7.0 and self._idle_confirmed(t):
                self._finish('uncertain',t,'REEL eltűnt és eszköztár visszatért; az eredmény bizonytalan.');return
            if gap>=3 and t-self.last_presence_notice>4:
                self.last_presence_notice=t;self.on_status('REEL végállapota nem igazolt. Tovább keresem; nincs újradobás.')
            return
        if d.kind=='SHAKE':
            self._process_shake(d,t);return
        if self.shake_method=='nav':self._navigation_missing(t)
        # Preserve a recent SHAKE candidate across one missing frame.
        if t-self.shake_last_time>.45:self.shake_candidate=None;self.shake_seen=0
        if self.phase=='COOLDOWN' and t-self.since>=self.cooldown_duration:self.phase='READY';self.since=t;self.begin=t
        if self.phase=='READY' and t-self.since>=1.0 and self.auto_cast and len(self.ready_times)>=3 and t-self.ready_times[0]>=.2:
            self._reset_nav();self.io.move(320,180);self.io.press();self.phase='CAST';self.since=t;self.mode='AUTO';self.progress=0.;self.attempt_started=True;self.attempt_start=t;self.recovery_count=0;self.last_shake=None;self.shake_candidate=None;self.shake_seen=0
        if not self.observe_only and self.phase=='BITE' and (t-self.since>35 or (self.attempt_started and t-self.attempt_start>75)):
            if self.attempt_started:self._record('no_reel',t,'Nem jelent meg megerősített horgászcsík a várakozási időn belül.')
            self.pause('Nem található megerősített SHAKE vagy REEL. Küldj képernyőképet a játékról.');return


class WindowsInput:
    def __init__(self,monitor,enabled=False,keys_enabled=False,resolver=None,target=None):
        import ctypes
        from roblox_windows import Win32Windows
        self.resolver=resolver or Win32Windows();self.target=target
        self.lock=threading.RLock();self.armed=True;self.frame=None;self.stamp=None;self.held_since=None;self.tap=None
        self.u=self.resolver.u;self.monitor=monitor;self.enabled=enabled;self.keys_enabled=keys_enabled;self.down=False;self.held=set();self.ctypes=ctypes
        self.u.GetAsyncKeyState.argtypes=[ctypes.c_int];self.u.GetAsyncKeyState.restype=ctypes.c_short
        self.u.SetCursorPos.argtypes=[ctypes.c_int,ctypes.c_int];self.u.SetCursorPos.restype=ctypes.c_int
    def focused(self,check_monitor=True):
        from roblox_windows import overlap_area
        target=self.target
        if not target or self.resolver.foreground()!=target.hwnd or not self.resolver.still_same(target):return False
        if not check_monitor:return True
        rect=self.resolver.rect(target.hwnd);area=max(0,rect[2]-rect[0])*max(0,rect[3]-rect[1])
        return area>0 and overlap_area(rect,self.monitor)>=area*.50
    def activate(self):return self.resolver.activate(self.target)
    def focus_reason(self):
        if not self.target or not self.resolver.still_same(self.target):return 'A kiválasztott Roblox-ablak bezárult. Keresd újra.'
        if self.resolver.foreground()!=self.target.hwnd:return 'A Roblox-ablak nincs előtérben. Válts át rá.'
        return 'A Roblox másik monitorra került. Indítsd újra automatikus monitorválasztással.'
    def view(self):return View(self.resolver.client(self.target.hwnd))
    def safe(self):
        now=time.monotonic()
        return self.focused() and (self.stamp is None or now-self.stamp<=.45) and (self.held_since is None or now-self.held_since<=6.0)
    def cursor(self):
        p=self.resolver.w.POINT()
        if not self.u.GetCursorPos(self.ctypes.byref(p)):raise ValueError('A kurzor nem mérhető.')
        return p.x,p.y
    def valid(self,point=None):
        if not self.armed or not self.safe():return False
        view=self.view()
        if self.frame and self.frame!=view:return False
        if point is None:return True
        x,y=point;m=view.box()
        self.u.WindowFromPoint.argtypes=[self.resolver.w.POINT];self.u.WindowFromPoint.restype=self.resolver.w.HWND
        h=self.u.WindowFromPoint(self.resolver.w.POINT(x,y))
        self.u.IsChild.argtypes=[self.resolver.w.HWND,self.resolver.w.HWND]
        return m['left']<=x<m['left']+m['width'] and m['top']<=y<m['top']+m['height'] and (h==self.target.hwnd or bool(self.u.IsChild(self.target.hwnd,h)))
    def move(self,x,y):
        with self.lock:
            xy=self.view().point(x,y)
            if not self.enabled or not self.valid(xy) or not self.u.SetCursorPos(*xy) or self.cursor()!=xy:raise ValueError('A kurzor mozgatása sikertelen.')
            self.expected=xy
    def press(self):
        with self.lock:
            if not self.enabled or self.down:return
            pos=self.cursor()
            if self.u.GetAsyncKeyState(1)&0x8000 or not self.valid(pos) or pos!=getattr(self,'expected',pos):raise ValueError('A célpont megváltozott.')
            self.down=True;self.held_since=time.monotonic();self.u.mouse_event(2,0,0,0,0)
            if hasattr(self,'expected'):del self.expected
    def release(self):
        with self.lock:
            if self.down:self.u.mouse_event(4,0,0,0,0);self.down=False;self.held_since=None
    def click(self,x,y):
        self.release();self.move(x,y);self.press();self.release()
    def _tap_fishing_key(self,vk,scan):
        with self.lock:
            if not self.enabled or not self.valid() or (self.tap is not None):return False
            if hasattr(self,'resolver') and self.key(vk):return False
            self.tap=(vk,scan);self.u.keybd_event(vk,scan,0,0)
        try:time.sleep(.035)
        finally:self.untap()
        return True
    def untap(self):
        with self.lock:
            if self.tap:self.u.keybd_event(*self.tap,2,0);self.tap=None
    def tap_navigation_toggle(self):return self._tap_fishing_key(0xDC,0x2B)
    def tap_enter(self):return self._tap_fishing_key(0x0D,0x1C)
    def key_down(self,key):
        with self.lock:
            if key in (0x57,0x41,0x53,0x44,0x20) and key not in self.held and self.keys_enabled and self.valid() and not self.key(key):
                self.held.add(key);self.u.keybd_event(key,0,0,0)
    def key_up(self,key):
        with self.lock:
            if key in self.held:self.u.keybd_event(key,0,2,0);self.held.discard(key)
    def release_all(self):
        with self.lock:
            for fn in [self.release,self.untap]+[lambda k=k:self.key_up(k) for k in tuple(self.held)]:
                try:fn()
                except Exception:pass
    def disarm(self):
        with self.lock:self.armed=False;self.release_all()
    def key(self,k):return bool(self.u.GetAsyncKeyState(k)&0x8000)


def main():
    p=argparse.ArgumentParser(description='Fisch AI Beta – képernyőfelismerés és opcionális helyi egérvezérlés.');p.add_argument('--video',type=Path);p.add_argument('--output',default='video_elemzes.csv');p.add_argument('--yolo',type=Path,help='Saját, Fisch osztályokra tanított YOLO best.pt');p.add_argument('--threshold',type=float,default=.45);p.add_argument('--monitor',type=int,default=0,help='0: automatikus monitorválasztás');p.add_argument('--cast-duration',type=float,default=.7);p.add_argument('--demo',action='store_true',help='Kezelőfelület bemutató, játékvezérlés nélkül');p.add_argument('--self-test',action='store_true');p.add_argument('--ui-test',action='store_true');p.add_argument('--tutorial-frames',type=Path,help='Demó képernyőképek készítése, csak játékvezérlés nélkül.');p.add_argument('--apply-update',type=Path,help=argparse.SUPPRESS);p.add_argument('--verify-version',help=argparse.SUPPRESS);args=p.parse_args()
    if args.ui_test or args.tutorial_frames:args.demo=True
    from preflight import startup,verify
    if args.apply_update:
        from auto_update import run_plan
        raise SystemExit(0 if run_plan(args.apply_update) else 1)
    if args.verify_version is not None:
        from version import VERSION
        if args.verify_version!=VERSION:raise SystemExit(1)
        startup();return
    if args.self_test:startup();return
    verify()
    model=Vision(args.yolo,args.threshold)
    if args.video:analyze_video(args.video,model,args.output)
    else:
        from dashboard import dashboard
        guard=None
        if sys.platform=='darwin' and not args.demo:
            from mac_backend import Instance
            guard=Instance()
            if not guard.primary:guard.close();return
        if sys.platform=='win32' and not args.demo:
            try:
                from instance_guard import WindowsInstance
                guard=WindowsInstance()
            except Exception:
                import ctypes
                ctypes.windll.user32.MessageBoxW(None,'A Fisch AI egyetlen példányának ellenőrzése nem sikerült. A program biztonsági okból nem indul el.','Fisch AI',0x10)
                return
            if not guard.primary:return
        try:dashboard(args,model,Controller,WindowsInput,instance=guard)
        finally:
            if guard:guard.close()

if __name__=='__main__':main()
