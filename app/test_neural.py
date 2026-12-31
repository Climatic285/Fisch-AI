import unittest,tempfile
from pathlib import Path
import numpy as np
from neural import (Coach,Trajectory,simulate,split_replay,weights,train_numpy,targets,score,
                    sample,A,IM,REAL,HUMAN,R,DONE,N,COL,forward)
from main import Controller
from vision import Detection,Reel
from test_controller import FakeIO

def reel(p,fish=320,confidence=.93,valid=True):
    return Detection('REEL',reel=Reel(260,380,fish,307,p,confidence,valid),confidence=confidence)
def result(kind):
    return Detection(result=kind,result_confidence=.95,idle_visible=True)

class TestNeural(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def coach(self,name='rod',persist=False):
        return Coach(self.root,name,persist=persist,prefer_gpu=False,background=False)
    def test_passive_observer_sends_no_input_and_collects(self):
        c=self.coach();io=FakeIO();ctrl=Controller(io,auto_cast=True,coach=c,observe_only=True);ctrl.reset(0)
        ctrl.tick(Detection('SHAKE',shake=(200,100),confidence=.9),.1,True)
        for i in range(32):
            ctrl.tick(reel(.08+i*.029,fish=300+i%8*5),.5+i*.1,observed_action=i%4<2)
        self.assertEqual(io.actions,[])
        self.assertGreater(c.human_total,12);self.assertGreater(c.demo_total,8)
        labels={int(r[A]) for r in c.rows};self.assertEqual(labels,{0,1})
        self.assertTrue(all(r[HUMAN] for r in c.rows))
        ctrl.tick(result('success'),3.8);ctrl.tick(result('success'),5.6)
        self.assertEqual(ctrl.completed,1);self.assertEqual(c.human_catches,1)
        self.assertTrue(any(r[DONE]==1 for r in c.rows));self.assertEqual(io.actions,[])
    def test_passive_idle_never_casts_or_times_out(self):
        c=self.coach();io=FakeIO();ctrl=Controller(io,coach=c,observe_only=True);ctrl.reset(0)
        for i in range(0,200,5):ctrl.tick(Detection(),i)
        self.assertEqual(ctrl.phase,'READY');self.assertEqual(io.actions,[]);self.assertEqual(c.human_total,0)
    def test_passive_failed_fish_has_negative_reward_not_imitation(self):
        c=self.coach();ctrl=Controller(FakeIO(),coach=c,observe_only=True);ctrl.reset(0)
        for i,p in enumerate([.09,.12,.17,.22,.26,.29,.30,.28,.24,.18,.12,.07,.02,.01]):
            ctrl.tick(reel(p,fish=395),.1+i*.1,observed_action=i%2==0)
        ctrl.tick(result('loss'),1.8);ctrl.tick(result('loss'),3.3)
        self.assertEqual(c.human_losses,1)
        self.assertTrue(any(r[R]<0 for r in c.rows))
        self.assertEqual(c.demo_total,0)
    def test_dropout_does_not_link_samples(self):
        t=Trajectory(True)
        self.assertIsNone(t.observe(reel(.4).reel,0,True)[1])
        self.assertIsNotNone(t.observe(reel(.43).reel,.1,False)[1])
        t.clear_gap()
        self.assertIsNone(t.observe(reel(.47).reel,.9,True)[1])
    def test_missing_progress_not_imitation(self):
        t=Trajectory(True);t.observe(reel(.4).reel,0,True)
        _,row=t.observe(reel(.99,valid=False).reel,.1,False)
        self.assertEqual(row[IM],0)
        self.assertLess(abs(row[R]),.2)
    def test_no_samples_from_provisional_reel(self):
        c=self.coach();ctrl=Controller(FakeIO(),coach=c,observe_only=True);ctrl.reset(0)
        for i in range(5):ctrl.tick(reel(.07),i*.1,True)
        ctrl.tick(Detection(),3.5)
        self.assertEqual(c.real_total,0)
    def test_training_reduces_heldout_loss(self):
        data=simulate(2400);data[:,REAL]=1
        tr,va=split_replay(data);w=weights();new=train_numpy(w,tr,va)
        y=targets(w,va)
        self.assertLess(score(new,va,y)[0],score(w,va,y)[0])
    def test_cpu_training_persistence_profile_isolation(self):
        c=self.coach('RodA',True)
        for i,row in enumerate(simulate(1600)):
            row[REAL]=1;c.add(row,str(i//80))
        self.assertTrue(c.request_training(force=True));self.assertTrue(c.poll())
        self.assertTrue(c.ready);self.assertEqual(c.trainings,1)
        saved=self.coach('RodA',True)
        self.assertEqual(saved.real_total,1600);self.assertTrue(saved.ready)
        for a,b in zip(saved.w,c.w):np.testing.assert_array_equal(a,b)
        other=self.coach('RodB',True);self.assertEqual(other.real_total,0);self.assertFalse(other.ready)
    def test_simulation_cannot_unlock_real_control(self):
        c=self.coach();c.add_simulation()
        self.assertTrue(c.request_training(force=True));self.assertTrue(c.poll())
        self.assertFalse(c.ready);self.assertEqual(c.real_total,0)
        self.assertGreater(c.trainings,0)
    def test_simulation_job_cannot_enable_after_real_rows_arrive(self):
        c=self.coach();c.add_simulation();self.assertTrue(c.request_training(force=True))
        for row in simulate(400):row[REAL]=1;c.add(row)
        self.assertTrue(c.poll());self.assertFalse(c.ready)
    def test_background_torch_failure_falls_back_to_numpy(self):
        import time
        from unittest.mock import patch
        c=self.coach();c.background=True;c.prefer_gpu=True
        for row in simulate(600):row[REAL]=1;c.add(row)
        with patch('neural.gpu_trainer',return_value=('fake','worker')),patch('neural.train_torch_external',side_effect=RuntimeError('GPU unavailable')):
            self.assertTrue(c.request_training(force=True))
            deadline=time.monotonic()+10
            while not c.poll() and time.monotonic()<deadline:time.sleep(.02)
        self.assertFalse(c.busy);self.assertEqual(c.last_device,'NumPy CPU')
        self.assertGreater(c.trainings,0)
    def test_neural_guard_preserves_large_correction(self):
        c=self.coach();c.ready=True;c.imitation_ready=True;c.q_ready=True;c.trainings=3;c.demo_total=100
        x=np.zeros(N,np.float32);c.w=list(weights());c.w[-1]=np.array([8.,-2.,2.],np.float32)
        self.assertEqual(c.suggest(x,-50,120,False),(False,False))
        self.assertEqual(c.suggest(x,0,120,False),(True,True))
        c.assist_enabled=False;self.assertEqual(c.suggest(x,0,120,False),(False,False))
    def test_rollback_after_repeated_actual_failures(self):
        c=self.coach();c.ready=True;c.backup_ready=True;c.w=list(weights());c.w[-1]+=2
        for _ in range(4):c.outcome('confirmed_success',False,False)
        for _ in range(4):c.outcome('confirmed_loss',False,True)
        self.assertFalse(c.ready);self.assertEqual(c.rejected,1)
        for a,b in zip(c.w,c.backup):np.testing.assert_array_equal(a,b)
    def test_auto_controller_collects_dense_samples(self):
        c=self.coach();ctrl=Controller(FakeIO(),coach=c,confirm_reel=False);ctrl.reset(0)
        for i in range(14):ctrl.tick(reel(.05+i*.06,fish=300+(i%2)*40),i*.1)
        self.assertGreater(c.real_total,8);self.assertEqual(c.human_total,0)
    def test_stale_success_does_not_finish_passive(self):
        c=self.coach();ctrl=Controller(FakeIO(),coach=c,observe_only=True);ctrl.reset(0)
        for i in range(15):ctrl.tick(reel(min(.86,.06+i*.07)),i*.1,i%2==0)
        for i in range(5):
            d=reel(.86);d.result='success';d.result_confidence=.95;ctrl.tick(d,2+i*.1,True)
        self.assertEqual(ctrl.completed,0);self.assertEqual(c.human_catches,0)
        ctrl.tick(Detection(reel_visible=True),3,False);ctrl.tick(Detection(reel_visible=True),12,False)
        self.assertEqual(ctrl.phase,'REEL')

if __name__=='__main__':unittest.main()
