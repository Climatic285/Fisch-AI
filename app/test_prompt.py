import unittest
from prompt_engine import parse_prompt, validate_plan, PromptRunner
from main import Controller
from vision import Detection, Reel
class FakeIO:
    def __init__(self):self.held=set();self.mouse=False;self.focus=True;self.events=[]
    def focused(self):return self.focus
    def key_down(self,k):self.held.add(k);self.events.append(('down',k))
    def key_up(self,k):self.held.discard(k);self.events.append(('up',k))
    def press(self):self.mouse=True
    def release(self):self.mouse=False
    def release_all(self):
        self.release()
        for k in tuple(self.held):self.key_up(k)
    def move(self,*a):pass
    def click(self,*a):pass
class TestPrompt(unittest.TestCase):
    def test_hungarian_sequence(self):
        p=parse_prompt('Menj előre 3 másodpercet, majd jobbra 1 mp, ugorj, horgássz 1 halat.')
        self.assertEqual([x.kind for x in p],['move','move','jump','fish']);self.assertEqual(p[0].seconds,3);self.assertEqual(p[1].direction,'right')
    def test_decimal(self):self.assertEqual(parse_prompt('balra 1,5 mp')[0].seconds,1.5)
    def test_english(self):self.assertEqual(parse_prompt('forward 3 seconds then wait 2 then jump')[1].kind,'wait')
    def test_unknown(self):
        for x in ('Menj a kikötőbe','fordulj jobbra','ne menj előre','w 100','menj előre -1','fogj 10 halat'):
            with self.subTest(x=x),self.assertRaises(ValueError):parse_prompt(x)
    def test_model_validation(self):
        for x in [[{'kind':'run_shell'}],[{'kind':'move','direction':'forward','seconds':999}],[{'kind':'fish','count':True}],[{'kind':'move','direction':'forward','seconds':float('nan')}]]:
            with self.subTest(x=x),self.assertRaises(ValueError):validate_plan(x)
    def test_timing(self):
        io=FakeIO();r=PromptRunner(io,lambda:Controller(io,confirm_reel=False));r.start(parse_prompt('előre 2 mp, balra 1 mp, várj 1 mp'),0);self.assertEqual(io.held,{0x57});r.tick(2);self.assertEqual(io.held,{0x41});r.tick(3);self.assertFalse(io.held);r.tick(4);self.assertEqual(r.phase,'DONE')
    def test_focus_loss_releases(self):
        io=FakeIO();r=PromptRunner(io,lambda:Controller(io,confirm_reel=False));r.start(parse_prompt('előre 3 mp'),0);io.focus=False;r.tick(.5);self.assertFalse(io.held);self.assertEqual(r.phase,'STOPPED')
    def test_jump_cancel_releases(self):
        io=FakeIO();r=PromptRunner(io,lambda:Controller(io,confirm_reel=False));r.start(parse_prompt('ugorj 2'),0);self.assertEqual(io.held,{0x20});r.cancel();self.assertFalse(io.held);self.assertEqual(r.phase,'STOPPED')
    def test_fish_then_move(self):
        io=FakeIO();r=PromptRunner(io,lambda:Controller(io,confirm_reel=False));r.start(parse_prompt('horgássz 1 halat, jobbra 2 mp'),0);self.assertTrue(r.needs_vision);r.tick(1,Detection('REEL',reel=Reel(260,340,330,295,.92,.9)));r.tick(1.1,Detection('REEL',reel=Reel(260,340,330,295,.98,.9)));r.tick(1.5,Detection(result='success',result_confidence=.95,idle_visible=True));r.tick(3.1,Detection(result='success',result_confidence=.95,idle_visible=True));self.assertEqual(r.fish_total,1);self.assertEqual(io.held,{0x44});r.tick(5.1);self.assertEqual(r.phase,'DONE')
if __name__=='__main__':unittest.main()
