import json,tempfile,unittest
from pathlib import Path
from learning import Learner, Episode, DEFAULT, POLICIES, context_for
from main import Controller
from vision import Detection, Reel
from test_controller import FakeIO

def reel(progress,fish=325,conf=.9):return Reel(260,340,fish,295,progress,conf)
def detected(progress,fish=325,conf=.9):return Detection('REEL',reel=reel(progress,fish,conf),confidence=conf)

def feed(ep,values,fish=325):
    for i,p in enumerate(values):ep.observe(reel(p,fish),ep.start+i*.1)
    return ep.start+(len(values)-1)*.1+.85

class TestLearning(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/'learning.json';self.l=Learner(self.path)
    def tearDown(self):self.tmp.cleanup()
    def test_outcome_success(self):
        x=Episode('AUTO',80,DEFAULT,0);end=feed(x,[.1,.3,.5,.75,.93,.97]);self.assertEqual(x.outcome(end),'estimated_success');self.assertEqual(x.metrics(end)['inside_ratio'],1.)
    def test_outcome_loss(self):
        x=Episode('SHAKE',80,DEFAULT,0);end=feed(x,[.35,.3,.21,.12,.08,.04,.02],fish=355);self.assertEqual(x.outcome(end),'estimated_loss')
    def test_missing_ui_not_loss(self):
        x=Episode('AUTO',80,DEFAULT,0);end=feed(x,[.1,.24,.3,.38,.45,.51]);self.assertEqual(x.outcome(end),'uncertain')
    def test_unreliable_not_labelled(self):
        x=Episode('AUTO',80,DEFAULT,0)
        for i in range(10):x.observe(reel(.99,None,.4),i*.1)
        self.assertEqual(x.outcome(1.75),'uncertain');self.assertEqual(self.l.reward('uncertain',x.metrics(1.75))[1],0)
    def test_loss_changes_policy_and_persists(self):
        x=Episode('AUTO',80,DEFAULT,0);end=feed(x,[.4,.33,.2,.1,.06,.02],fish=355);event=self.l.record(x.context,x.policy,x.outcome(end),x.metrics(end));self.assertNotEqual(self.l.select(x.context),DEFAULT)
        reloaded=Learner(self.path);self.assertEqual(reloaded.summary()['loss'],1);self.assertEqual(reloaded.state['recent'][-1]['id'],event['id']);self.assertEqual(reloaded.select(x.context),self.l.select(x.context))
    def test_contexts_separate(self):
        x=Episode('SHAKE',80,DEFAULT,0);end=feed(x,[.4,.3,.2,.1,.05,.02],fish=355);self.l.record(x.context,x.policy,x.outcome(end),x.metrics(end));self.assertEqual(self.l.select(context_for('AUTO',80)),DEFAULT);self.assertEqual(self.l.select(context_for('SHAKE',130)),DEFAULT)
    def test_manual_feedback_correction_no_double_count(self):
        x=Episode('AUTO',80,DEFAULT,0);end=feed(x,[.1,.24,.3,.38,.45,.51]);self.l.record(x.context,x.policy,x.outcome(end),x.metrics(end));self.l.confirm_latest('confirmed_loss');self.l.confirm_latest('confirmed_loss');self.assertEqual(self.l.summary()['loss'],1);self.assertEqual(self.l.summary()['total'],1);self.assertEqual(self.l.state['contexts'][x.context][DEFAULT.name]['weight'],1.)
        self.l.confirm_latest('confirmed_success');self.assertEqual(self.l.summary()['loss'],0);self.assertEqual(self.l.summary()['success'],1);self.assertEqual(self.l.state['contexts'][x.context][DEFAULT.name]['weight'],1.)
    def test_corrupt_file_preserved(self):
        self.path.write_text('{bad json');other=Learner(self.path);self.assertTrue(other.blocked);other.record('test',DEFAULT,'uncertain',{});self.assertEqual(self.path.read_text(),'{bad json')
    def test_disabled_learning_no_write(self):
        other=Learner(self.path,enabled=False);self.assertIsNone(other.record('a',DEFAULT,'uncertain',{}));self.assertFalse(self.path.exists())
    def test_controller_retries_probable_loss(self):
        io=FakeIO();c=Controller(io,learner=self.l,confirm_reel=False);c.reset(0)
        for i,p in enumerate([.35,.3,.21,.1,.08,.04,.02]):c.tick(detected(p,355),i*.1)
        c.tick(Detection(idle_visible=True),1.5);c.tick(Detection(idle_visible=True),2.5);self.assertEqual(c.phase,'COOLDOWN');self.assertEqual(self.l.summary()['loss'],1);self.assertEqual(c.losses,1);self.assertFalse(io.down)
        c.tick(Detection(),4.4);c.tick(Detection(idle_visible=True),5.2);c.tick(Detection(idle_visible=True),5.35);c.tick(Detection(idle_visible=True),5.5);self.assertEqual(c.phase,'CAST')
    def test_controller_uncertain_recovers(self):
        io=FakeIO();c=Controller(io,learner=self.l,confirm_reel=False);c.reset(0)
        for i,p in enumerate([.1,.2,.3,.35,.4,.5]):c.tick(detected(p),i*.1)
        c.tick(Detection(idle_visible=True),1.4);c.tick(Detection(idle_visible=True),7.7);self.assertEqual(c.phase,'COOLDOWN');self.assertEqual(self.l.summary()['uncertain'],1);self.assertFalse(io.down);self.assertEqual(self.l.state['recent'][-1]['weight'],0.)
    def test_success_updates_and_counts(self):
        c=Controller(FakeIO(),learner=self.l,confirm_reel=False);c.reset(0)
        for i,p in enumerate([.1,.3,.5,.7,.92,.97]):c.tick(detected(p),i*.1)
        c.tick(Detection(result='success',result_confidence=.95,idle_visible=True),1.4);c.tick(Detection(result='success',result_confidence=.95,idle_visible=True),2.4);self.assertEqual(c.completed,1);self.assertEqual(c.phase,'COOLDOWN');self.assertEqual(self.l.summary()['success'],1)
    def test_retry_backoff_instead_of_pause(self):
        c=Controller(FakeIO(),learner=self.l,confirm_reel=False);c.reset(0)
        for cycle in range(3):
            t=cycle*12
            for i,p in enumerate([.35,.3,.21,.1,.08,.04,.02]):c.tick(detected(p,355),t+i*.1)
            c.tick(Detection(idle_visible=True),t+1.5);c.tick(Detection(idle_visible=True),t+2.5)
        self.assertEqual(c.phase,'COOLDOWN');self.assertEqual(self.l.summary()['loss'],3);self.assertGreater(c.cooldown_duration,1.8)
    def test_legacy_false_success_is_neutralized_and_backed_up(self):
        reason='Játékbeli eredményüzenet (automatikus).'
        m={'progress_max':.86,'progress_last':.86}
        self.l.record('DIREKT / széles',DEFAULT,'confirmed_success',m,reason)
        self.l.record('DIREKT / széles',DEFAULT,'confirmed_success',{'progress_max':.98},reason)
        self.l.record('DIREKT / széles',DEFAULT,'confirmed_success',m,'Kézi visszajelzés.')
        new=Learner(self.path)
        self.assertEqual(new.repaired,1)
        self.assertEqual(new.summary()['success'],2)
        self.assertEqual(new.summary()['uncertain'],1)
        self.assertEqual(new.state['recent'][0]['weight'],0.)
        self.assertEqual(new.state['contexts']['DIREKT / széles'][DEFAULT.name]['weight'],2.)
        backups=list(self.path.parent.glob('learning.before-v092-*.json'))
        self.assertEqual(len(backups),1)
        self.assertEqual(json.loads(backups[0].read_text())['counts']['confirmed_success'],3)
        self.assertEqual(Learner(self.path).repaired,0)
    def test_interruption_unrated(self):
        c=Controller(FakeIO(),learner=self.l,confirm_reel=False);c.reset(0);c.tick(detected(.2),1);c.cancel_episode(1.1);c.cancel_episode(1.2);self.assertEqual(self.l.summary()['total'],1);self.assertEqual(self.l.state['recent'][-1]['weight'],0.)
    def test_timeout_without_reel_ignored_for_policy(self):
        c=Controller(FakeIO(),learner=self.l,confirm_reel=False);c.reset(0);c.tick(Detection(idle_visible=True),.7);c.tick(Detection(idle_visible=True),.85);c.tick(Detection(idle_visible=True),1);c.tick(Detection(),2);c.tick(Detection(),38);self.assertEqual(self.l.state['recent'][-1]['outcome'],'no_reel');self.assertEqual(self.l.state['recent'][-1]['weight'],0.)

if __name__=='__main__':unittest.main()
