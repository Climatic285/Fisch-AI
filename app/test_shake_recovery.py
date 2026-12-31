import unittest
from main import Controller
from vision import Detection, Reel
from learning import Learner
from test_controller import FakeIO

def reel(p=.05,fish=325,conf=.9):return Detection('REEL',reel=Reel(260,340,fish,295,p,conf),confidence=conf)
def shake(x=200,y=100,conf=.56):return Detection('SHAKE',shake=(x,y),confidence=conf)

class TestShakeRecovery(unittest.TestCase):
    def setUp(self):
        self.io=FakeIO();self.learner=Learner(persist=False);self.logs=[];self.c=Controller(self.io,learner=self.learner,on_status=self.logs.append);self.c.reset(0)
    def acquire(self,values,t=0.):
        for i,p in enumerate(values):self.c.tick(reel(p),t+i*.10)
        return t+(len(values)-1)*.10
    def test_spurious_single_frame_does_not_enter_reel(self):
        self.c.tick(Detection(idle_visible=True),0.7);self.c.tick(Detection(idle_visible=True),0.85);self.c.tick(Detection(idle_visible=True),1);self.c.tick(Detection(),1.8);self.c.tick(reel(),1.9);self.c.tick(Detection(),2.8)
        self.assertEqual(self.c.phase,'BITE');self.assertEqual(self.learner.summary()['total'],0)
        self.c.tick(shake(),2.9);self.assertIn(('click',200,100),self.io.actions)
    def test_three_static_frames_then_disappear_recovers(self):
        self.acquire([.08,.08,.08,.08,.08,.08,.08],1.)
        self.assertEqual(self.c.phase,'REEL');self.assertFalse(self.c._committed())
        self.c.tick(Detection(),4.2);self.assertEqual(self.c.phase,'BITE');self.assertEqual(self.learner.summary()['total'],0)
        self.c.tick(shake(),4.3);self.assertIn(('click',200,100),self.io.actions)
    def test_shake_recovers_immediately_from_provisional_reel(self):
        self.acquire([.06,.06,.06],1.);self.assertEqual(self.c.phase,'REEL')
        self.c.tick(shake(),1.3);self.assertEqual(self.c.phase,'BITE');self.assertIn(('click',200,100),self.io.actions);self.assertEqual(self.learner.summary()['total'],0)
    def test_weak_shake_requires_confirmation_across_one_missing_frame(self):
        self.c.tick(shake(conf=.45),1.);self.assertNotIn(('click',200,100),self.io.actions)
        self.c.tick(Detection(),1.10);self.c.tick(shake(conf=.45),1.20);self.assertIn(('click',200,100),self.io.actions)
    def test_true_reel_does_not_pause_on_temporary_gap(self):
        t=self.acquire([.04,.05,.06,.09,.13,.18,.22,.28,.35],0.)
        self.assertTrue(self.c._committed());self.c.tick(Detection(),t+.9);self.assertEqual(self.c.phase,'REEL')
        self.c.tick(reel(.42),t+1.);self.assertEqual(self.c.phase,'REEL')
    def test_real_success_recorded_after_grace(self):
        t=self.acquire([.04,.05,.06,.1,.2,.3,.5,.75,.93,.97],0.)
        self.assertTrue(self.c._committed());self.c.tick(Detection(result='success',result_confidence=.95,idle_visible=True),t+.2);self.c.tick(Detection(result='success',result_confidence=.95,idle_visible=True),t+2);self.assertEqual(self.c.completed,1);self.assertEqual(self.learner.summary()['success'],1);self.assertEqual(self.c.phase,'COOLDOWN')
    def test_real_loss_recorded(self):
        t=self.acquire([.05,.06,.07,.15,.25,.35,.30,.21,.08,.04,.02],0.)
        self.assertTrue(self.c._committed());self.c.tick(Detection(idle_visible=True),t+1.2);self.c.tick(Detection(idle_visible=True),t+2);self.assertEqual(self.c.losses,1);self.assertEqual(self.learner.summary()['loss'],1);self.assertEqual(self.c.phase,'COOLDOWN')
    def test_true_ambiguous_automatically_recovers(self):
        t=self.acquire([.03,.04,.05,.12,.20,.30,.40,.48,.5],0.)
        self.assertTrue(self.c._committed());self.c.tick(Detection(idle_visible=True),t+1.7);self.assertEqual(self.c.phase,'REEL');self.c.tick(Detection(idle_visible=True),t+7.3);self.assertEqual(self.c.phase,'COOLDOWN');self.assertEqual(self.learner.summary()['uncertain'],1);self.assertEqual(self.learner.state['recent'][-1]['weight'],0.)
    def test_weak_shake_recovery_after_confirmed_reel(self):
        t=self.acquire([.05,.06,.07,.12,.2,.31,.36,.4,.5],0.);self.assertTrue(self.c._committed());self.c.tick(shake(conf=.42),t+1.65);self.c.tick(shake(conf=.42),t+1.90);self.assertEqual(self.c.phase,'BITE');self.assertIn(('click',200,100),self.io.actions)
    def test_new_shake_after_confirmed_reel_does_not_stop(self):
        t=self.acquire([.05,.06,.07,.12,.2,.31,.36,.4,.5],0.);self.assertTrue(self.c._committed());self.c.tick(shake(),t+1.65);self.c.tick(shake(),t+1.90);self.assertEqual(self.c.phase,'BITE');self.assertIn(('click',200,100),self.io.actions)

if __name__=='__main__':unittest.main()
