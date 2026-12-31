import unittest
from main import Controller
from vision import Detection, Reel, Vision
from learning import Learner, Episode, DEFAULT
from test_controller import FakeIO
import numpy as np

def reel(p,fish=320,confidence=.9,**kwargs):return Detection('REEL',reel=Reel(260,380,fish,307,p,confidence),confidence=confidence,**kwargs)
def notice(kind,**kwargs):return Detection(result=kind,result_confidence=.95,**kwargs)

class TestAutoOutcome(unittest.TestCase):
    def setUp(self):
        self.io=FakeIO();self.l=Learner(persist=False);self.c=Controller(self.io,learner=self.l,auto_cast=True);self.c.reset(0)
    def feed(self,start=0,progress=(.05,.07,.10,.15,.25,.35,.45,.55)):
        for i,p in enumerate(progress):self.c.tick(reel(p),start+i*.1)
        return start+(len(progress)-1)*.1
    def finish_notice(self,t,kind):
        self.c.tick(notice(kind,idle_visible=True),t+.15)
        self.c.tick(notice(kind,idle_visible=True),t+.7)
        self.c.tick(notice(kind,idle_visible=True),t+2.)
    def test_86_percent_even_with_success_message_stays_reel(self):
        t=self.feed(progress=(.05,.1,.2,.4,.6,.75,.83,.86))
        for j in range(1,5):
            self.c.tick(reel(.86,result='success',result_confidence=.95),t+j*.2)
        self.assertEqual(self.c.completed,0)
        self.c.tick(notice('success',reel_visible=True),t+1.5)
        self.c.tick(notice('success',reel_visible=True),t+8.5)
        self.assertEqual(self.c.phase,'REEL')
        self.c.tick(reel(.86,result='success',result_confidence=.95),t+8.7)
        self.assertEqual(self.l.summary()['total'],0)
    def test_86_percent_and_message_then_idle_is_not_success(self):
        t=self.feed(progress=(.05,.1,.2,.4,.6,.75,.83,.86))
        self.finish_notice(t,'success')
        self.assertEqual(self.c.phase,'REEL')
        self.c.tick(notice('success',idle_visible=True),t+7.1)
        self.assertEqual(self.c.completed,0)
        self.assertEqual(self.l.state['recent'][-1]['outcome'],'uncertain')
    def test_no_recast_on_dropout_without_idle(self):
        t=self.feed()
        self.c.tick(Detection(),t+1)
        self.c.tick(Detection(),t+10)
        self.assertEqual(self.c.phase,'REEL')
        self.assertEqual(self.l.summary()['total'],0)
        self.c.tick(reel(.6),t+10.1)
        self.assertTrue(self.c._committed())
    def test_high_progress_message_without_idle_does_not_close(self):
        t=self.feed(progress=(.05,.1,.2,.4,.7,.91,.96,.98))
        self.c.tick(notice('success'),t+.15)
        self.c.tick(notice('success'),t+.7)
        self.c.tick(notice('success'),t+8)
        self.assertEqual(self.c.phase,'REEL')
        self.assertEqual(self.c.completed,0)
    def test_valid_success_after_end(self):
        t=self.feed(progress=(.05,.1,.2,.4,.7,.91,.96,.98))
        self.finish_notice(t,'success')
        self.assertEqual(self.c.completed,1)
        self.assertEqual(self.l.state['recent'][-1]['outcome'],'confirmed_success')
        self.assertEqual(self.c.phase,'COOLDOWN');self.assertFalse(self.io.down)
    def test_visual_loss_with_progress_collapse(self):
        t=self.feed(progress=(.05,.1,.35,.3,.2,.12,.04,.02))
        self.finish_notice(t,'loss')
        self.assertEqual(self.c.losses,1)
        self.assertEqual(self.l.state['recent'][-1]['outcome'],'confirmed_loss')
    def test_stale_success_does_not_count_twice(self):
        self.c.tick(notice('success'),0);self.c.tick(notice('success'),.1)
        for i,p in enumerate((.05,.1,.2,.4,.7,.91,.96,.98)):
            self.c.tick(reel(p,result='success',result_confidence=.95),1+i*.1)
        self.finish_notice(1.7,'success')
        self.assertEqual(self.c.completed,0)
        self.c.tick(notice('success',idle_visible=True),9.0)
        self.assertEqual(self.l.state['recent'][-1]['outcome'],'uncertain')
    def test_single_false_notification_not_enough(self):
        t=self.feed()
        self.c.tick(notice('success',idle_visible=True),t+.2)
        self.c.tick(Detection(idle_visible=True),t+.8)
        self.assertEqual(self.c.completed,0)
        self.c.tick(Detection(idle_visible=True),t+7.3)
        self.assertEqual(self.l.state['recent'][-1]['outcome'],'uncertain')
    def test_skipped_sample_is_not_confirmation(self):
        t=self.feed(progress=(.05,.1,.2,.4,.7,.91,.96,.98))
        self.c.tick(notice('success',idle_visible=True),t+.2)
        self.c.tick(notice('success',result_sampled=False,idle_visible=True),t+2)
        self.assertEqual(self.c.completed,0)
        self.c.tick(notice('success',idle_visible=True),t+2.2)
        self.assertEqual(self.c.completed,1)
    def test_fresh_notice_after_old_message_disappeared(self):
        self.c.auto_cast=False
        self.c.tick(notice('success'),0);self.c.tick(notice('success'),.1)
        self.c.tick(Detection(),.2);self.c.tick(Detection(),.6);self.c.tick(Detection(),1.3)
        t=self.feed(1.4,progress=(.05,.1,.2,.4,.7,.91,.96,.98))
        self.finish_notice(t,'success')
        self.assertEqual(self.c.completed,1)
    def test_faded_reel_does_not_reopen_cycle(self):
        t=self.feed(progress=(.05,.1,.2,.4,.7,.91,.96,.98))
        self.finish_notice(t,'success')
        self.c.tick(reel(.98,result='success',result_confidence=.95),t+2.3)
        self.assertEqual(self.c.phase,'COOLDOWN');self.assertEqual(self.l.summary()['total'],1)
    def test_missing_progress_is_not_fabricated(self):
        ep=Episode('AUTO',120,DEFAULT,0)
        ep.observe(Reel(260,380,320,307,.86,.9),0)
        ep.observe(Reel(260,380,320,307,.99,.9,progress_valid=False),.1)
        self.assertEqual(ep.max_progress,.86)
        self.assertEqual(ep.progress_samples,1)
    def test_progress_without_marker_at_end(self):
        ep=Episode('AUTO',120,DEFAULT,0)
        for i,p in enumerate((.1,.2,.4,.6,.75)):ep.observe(Reel(260,380,320,307,p,.9),i*.1)
        ep.observe(Reel(260,380,None,307,.92,.62),.5)
        ep.observe(Reel(260,380,None,307,.98,.62),.6)
        self.assertEqual(ep.outcome(1.4),'estimated_success')
    def test_commit_latches_through_marker_dropout(self):
        t=self.feed();self.assertTrue(self.c._committed())
        for i in range(20):self.c.tick(reel(.6,fish=None,confidence=.62),t+.1*(i+1))
        self.assertTrue(self.c._committed())
    def test_reel_arrow_is_not_shake(self):
        from unittest.mock import patch
        v=Vision();a=np.zeros((360,640,3),np.uint8)
        with patch.object(v,'find_selected_shake',return_value=(None,0.)),patch.object(v,'find_shake',return_value=((344,295),.58)),patch.object(v,'find_reel',return_value=Reel(260,380,320,295,.35,.9)):
            self.assertEqual(v.detect(a,reel_active=False,scan_result=False).kind,'REEL')
        with patch.object(v,'find_selected_shake',return_value=(None,0.)),patch.object(v,'find_shake',return_value=((344,110),.58)),patch.object(v,'find_reel',return_value=Reel(260,380,320,295,.35,.9)):
            self.assertEqual(v.detect(a,reel_active=False,scan_result=False).kind,'SHAKE')
    def test_blank_not_result(self):
        self.assertEqual(Vision().find_result(np.zeros((360,640,3),np.uint8)),('',0.))

if __name__=='__main__':unittest.main()
