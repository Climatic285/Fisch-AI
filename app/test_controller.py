import unittest
from main import Controller
from vision import Detection, Reel
class FakeIO:
    def __init__(self):self.actions=[];self.down=False
    def press(self):self.actions.append('press');self.down=True
    def release(self):self.actions.append('release');self.down=False
    def move(self,x,y):self.actions.append(('move',x,y))
    def click(self,x,y):self.actions.append(('click',x,y))
class Test(unittest.TestCase):
    def setUp(self):self.io=FakeIO();self.c=Controller(self.io,confirm_reel=False);self.c.reset(0)
    def test_direct_reel(self):
        self.c.tick(Detection('REEL',reel=Reel(260,340,330,295,.2,.9)),1)
        self.assertEqual(self.c.phase,'REEL');self.assertTrue(self.io.down)
    def test_shake_then_reel(self):
        self.c.tick(Detection('SHAKE',shake=(200,100)),1);self.c.tick(Detection('SHAKE',shake=(200,100)),1.05)
        self.assertIn(('click',200,100),self.io.actions);self.c.tick(Detection('REEL',reel=Reel(260,340,270,295,.3,.9)),1.1);self.assertEqual(self.c.phase,'REEL')
    def test_cast_and_pause(self):
        self.c.tick(Detection(idle_visible=True),0.7);self.c.tick(Detection(idle_visible=True),0.85);self.c.tick(Detection(idle_visible=True),1);self.assertEqual(self.c.phase,'CAST');self.c.tick(Detection(),2);self.assertFalse(self.io.down);self.c.tick(Detection(),38);self.assertEqual(self.c.phase,'PAUSED')
    def test_uncertain_end(self):
        self.c.tick(Detection('REEL',reel=Reel(260,340,330,295,.5,.9)),1);self.c.tick(Detection(idle_visible=True),2);self.c.tick(Detection(idle_visible=True),8.2);self.assertEqual(self.c.phase,'COOLDOWN');self.assertFalse(self.io.down)
    def test_completed_cycle(self):
        self.c.tick(Detection('REEL',reel=Reel(260,340,330,295,.92,.9)),1);self.c.tick(Detection('REEL',reel=Reel(260,340,330,295,.98,.9)),1.1);self.c.tick(Detection(result='success',result_confidence=.95,idle_visible=True),1.5);self.c.tick(Detection(result='success',result_confidence=.95,idle_visible=True),3.1);self.assertEqual(self.c.completed,1);self.assertEqual(self.c.phase,'COOLDOWN')
if __name__=='__main__':unittest.main()
