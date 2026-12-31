import unittest,time,threading,tempfile,json
from unittest.mock import Mock,patch
from pathlib import Path
from main import Controller,WindowsInput
from test_controller import FakeIO
from vision import Detection,Reel
from prompt_engine import parse_prompt
from learning import Learner,DEFAULT
from neural import Coach,simulate,REAL
class Fix(unittest.TestCase):
 def setUp(self):
    self.io=FakeIO();self.c=Controller(self.io,confirm_reel=False);self.c.reset(0)
 def test_wait(self):
    self.c.tick(Detection(),1.1);self.assertFalse(self.io.down)
 def test_freeze(self):
    d=Detection('REEL',reel=Reel(260,340,350,295,.9,.9,False))
    self.c.tick(d,.2);self.c.tick(d,360);self.assertFalse(self.io.down);self.assertEqual(self.c.phase,'PAUSED')
 def test_old(self):
    for i in range(10):self.c.tick(Detection('REEL',reel=Reel(260,340,330,295,.98,.9)),i*.1)
    for t in (1,1.2,60,61):self.c.tick(Detection(result='success',result_confidence=.95,idle_visible=t>=60),t)
    self.assertEqual(self.c.completed,0)
 def test_flash(self):
    self.c.tick(Detection('SHAKE',shake=(100,100),confidence=.99),.1);self.assertNotIn(('click',100,100),self.io.actions)
 def test_parser(self):
    for q in ('Várj 2 percet','Előre 2 vagy 5 mp','várj - 3 mp','horgássz 2 percig'):
        with self.subTest(q=q),self.assertRaises(ValueError):parse_prompt(q)
    self.assertEqual(parse_prompt('Ugorj kétszer')[0].count,2);self.assertEqual(parse_prompt('Állítsd le')[0].kind,'stop')
 def test_bad_metric(self):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'l';l=Learner(p);l.record('r',DEFAULT,'uncertain',{});s=json.loads(p.read_text());s['recent'][0]['metrics']['inside_ratio']='nan';p.write_text(json.dumps(s));self.assertTrue(Learner(p).blocked)
 def test_reload(self):
    with tempfile.TemporaryDirectory() as d:
        c=Coach(d,background=False)
        for r in simulate(320):r[REAL]=1;c.add(r)
        c.save();c=Coach(d,background=False);self.assertTrue(c.request_training(force=True))
 def test_estimates(self):
    c=Coach('.',persist=False);c.ready=True
    for _ in range(4):c.outcome('estimated_loss',False,True)
    self.assertTrue(c.ready)
 def test_release(self):
    from safety import shutdown
    io=Mock();gate=Mock();c=Mock();c.cancel_episode.side_effect=OSError();save=Mock(side_effect=OSError())
    for _ in range(2):shutdown(io,gate,c,save)
    io.disarm.assert_called();gate.cancel.assert_called()
class Safety(unittest.TestCase):
 def test_slow(self):
    from safety import Watch
    keys=set();event=threading.Event();io=Mock(armed=True);io.safe.return_value=True;io.disarm.side_effect=event.set
    w=Watch(keys.__contains__);w.io=io;w.start()
    slow=threading.Thread(target=time.sleep,args=(.5,));slow.start()
    t=time.perf_counter();keys.update((119,120));self.assertTrue(event.wait(.2));ms=1000*(time.perf_counter()-t)
    print('F9 idő ms',round(ms,2));keys.clear();self.assertTrue(slow.is_alive());w.done.set();slow.join();self.assertIsInstance(w.events.get()[1],str)
 def test_focus(self):
    from safety import Watch
    w=Watch(lambda k:False);w.io=Mock(armed=True);w.io.safe.return_value=False;w.sample();w.io.disarm.assert_called_once()
 def test_bad_cursor(self):
    from safety import View
    v=View((10,20,650,380));self.assertEqual(v.point(320,180),(330,200))
    self.assertEqual(View((-650,0,-10,360)).point(320,180),(-330,180))
    io=WindowsInput.__new__(WindowsInput);io.lock=threading.RLock();io.u=Mock();io.enabled=True;io.down=False;io.valid=lambda p:True;io.view=lambda:v;io.u.SetCursorPos.return_value=0
    for xy in [(960,540),(320,180)]:
        with self.assertRaises(ValueError):io.click(*xy)
    io.u.mouse_event.assert_not_called()
 def test_real_stop(self):
    from safety import shutdown
    from start_gate import StartGate
    io=FakeIO();io.disarm=io.release;io.release_all=io.release;g=StartGate();g.arm('fish',0)
    l=Learner(persist=False);c=Controller(io,learner=l,confirm_reel=False);c.reset(0);c.tick(Detection('REEL',reel=Reel(260,340,350,295,.2,.9)),1)
    def fail(*a):self.assertFalse(io.down);raise IOError()
    l.record=Mock(side_effect=fail)
    for _ in range(2):shutdown(io,g,c,fail)
    self.assertFalse(io.down);self.assertFalse(g.pending);l.record.assert_called_once()
