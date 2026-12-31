import unittest
from start_gate import StartGate

class TestStartGate(unittest.TestCase):
    def test_countdown_even_if_focused(self):
        g=StartGate();self.assertTrue(g.arm('fish',10));self.assertEqual(g.poll(14,True).state,'COUNTDOWN');self.assertEqual(g.poll(15,True).state,'READY');self.assertFalse(g.pending)
    def test_focus_required(self):
        g=StartGate();g.arm('fish',0);self.assertEqual(g.poll(5,False).state,'WAIT_FOCUS');self.assertEqual(g.poll(9,True).state,'READY')
    def test_timeout_prevents_late_start(self):
        g=StartGate();g.arm('fish',0);self.assertEqual(g.poll(15,True).state,'TIMEOUT');self.assertEqual(g.poll(16,True).state,'IDLE')
    def test_cancel_prevents_start(self):
        g=StartGate();g.arm('prompt',0);g.cancel();self.assertEqual(g.poll(10,True).state,'IDLE')
    def test_single_request(self):
        g=StartGate();self.assertTrue(g.arm('fish',0));self.assertFalse(g.arm('prompt',2));self.assertEqual(g.poll(6,True).kind,'fish');self.assertEqual(g.poll(7,True).state,'IDLE')
    def test_observe_mode_requires_focus(self):
        g=StartGate();g.arm('observe',0);self.assertEqual(g.poll(5,False).state,'WAIT_FOCUS');self.assertEqual(g.poll(6,True).kind,'observe')
    def test_prompt_mode(self):
        g=StartGate();g.arm('prompt',0);self.assertEqual(g.poll(6,True).kind,'prompt')

if __name__=='__main__':unittest.main()
