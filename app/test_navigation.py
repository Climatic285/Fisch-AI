"""Navigation selection, false positives and reacquisition tests (no game input)."""
import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw
import numpy as np
from vision import Vision, Detection
from main import Controller, WindowsInput
from test_controller import FakeIO
from test_shake_recovery import reel

class NavIO(FakeIO):
    def tap_enter(self):self.actions.append('enter');return True
    def tap_navigation_toggle(self):self.actions.append('toggle');return True

def shake(x=200,y=100,selected=True,quality=.95):
    return Detection('SHAKE',shake=(x,y),confidence=.90 if selected else .58,
                     selected=selected,selection_confidence=quality if selected else 0.)

class TestNavigation(unittest.TestCase):
    def setUp(self):
        self.io=NavIO();self.logs=[]
        self.c=Controller(self.io,auto_cast=False,shake_method='nav',on_status=self.logs.append);self.c.reset(0)
    def tick(self,t,d=None):self.c.tick(d if d is not None else Detection(),t)
    def test_enter_only_confirmed_blue_ring(self):
        self.tick(1,shake(selected=False));self.tick(1.5,shake(selected=False))
        self.assertIn('toggle',self.io.actions);self.assertNotIn('enter',self.io.actions)
        self.tick(1.6,shake());self.assertNotIn('enter',self.io.actions)
        self.tick(1.72,shake());self.assertEqual(self.io.actions.count('enter'),1)
        self.assertFalse(any(isinstance(a,tuple) and a[0]=='click' for a in self.io.actions))
    def test_weak_ring_never_enters(self):
        self.tick(1,shake(quality=.70));self.tick(1.1,shake(quality=.70))
        self.assertNotIn('enter',self.io.actions)
    def test_lost_target_and_reacquire(self):
        self.tick(1,shake());self.tick(1.1,shake())
        self.tick(1.2);self.tick(1.8);self.assertEqual(self.io.actions.count('enter'),1)
        self.assertEqual(self.c.phase,'BITE')
        self.tick(1.9,shake(450,210));self.tick(2,shake(450,210));self.assertEqual(self.io.actions.count('enter'),2)
        self.assertTrue(any('újra megtalálva' in m for m in self.logs))
    def test_single_missing_frame_allowed_no_stale_enter(self):
        self.tick(1,shake());self.tick(1.1);self.assertNotIn('enter',self.io.actions)
        self.tick(1.2,shake());self.assertEqual(self.io.actions.count('enter'),1)
    def test_intermittent_unselected_shake_still_requests_navigation(self):
        for t in (1,1.2,1.4,1.6):
            self.tick(t,shake(selected=False));self.tick(t+.1)
        self.assertIn('toggle',self.io.actions);self.assertNotIn('enter',self.io.actions)
    def test_same_position_debounced(self):
        for t in (1,1.1,1.15,1.20,1.24,1.3,1.4):self.tick(t,shake())
        self.assertEqual(self.io.actions.count('enter'),1)
        self.tick(1.56,shake());self.assertEqual(self.io.actions.count('enter'),2)
    def test_reacquisition_off_on(self):
        self.tick(1,shake());self.tick(1.1,shake())
        self.tick(1.2,shake(selected=False));self.tick(2.3,shake(selected=False))
        self.assertEqual(self.io.actions.count('toggle'),1)
        self.tick(2.45,shake(selected=False));self.assertEqual(self.io.actions.count('toggle'),1)
        self.tick(2.7,shake(selected=False));self.assertEqual(self.io.actions.count('toggle'),2)
        self.assertEqual(self.io.actions.count('enter'),1)
    def test_no_ring_toggle_bounded(self):
        for i in range(40):self.tick(1+i*.2,shake(selected=False))
        self.assertEqual(self.io.actions.count('toggle'),4);self.assertNotIn('enter',self.io.actions)
        self.assertTrue(any('UI Navigation Toggle = On' in m for m in self.logs))
    def test_no_toggle_or_enter_without_detection(self):
        for i in range(20):self.tick(i*.1)
        self.assertNotIn('toggle',self.io.actions);self.assertNotIn('enter',self.io.actions)
    def test_reel_disables_known_navigation(self):
        self.tick(1,shake());self.tick(1.1,shake())
        for t in (1.3,1.4,1.5):self.tick(t,reel())
        self.assertEqual(self.c.phase,'REEL');self.assertEqual(self.io.actions.count('toggle'),1)
    def test_direct_reel_no_toggle(self):
        for t in (1.3,1.4,1.5):self.tick(t,reel())
        self.assertEqual(self.c.phase,'REEL');self.assertNotIn('toggle',self.io.actions)

class TestSelectionVision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.model=Vision()
    def sample(self,shape='circle',text='SHAKE',center=(320,140)):
        x,y=center;im=Image.new('RGB',(640,360),(75,72,76));draw=ImageDraw.Draw(im)
        if shape=='circle':draw.ellipse((x-22,y-22,x+22,y+22),(21,20,20),(108,205,255),width=2)
        elif shape=='square':draw.rectangle((x-22,y-22,x+22,y+22),(21,20,20),(108,205,255),width=2)
        elif shape=='gray':draw.ellipse((x-22,y-22,x+22,y+22),(21,20,20),(140,140,140),width=2)
        if text=='SHAKE':
            rgb=np.asarray(im).copy();p=self.model.prototypes[0];a=np.clip((p-p.min())/(p.max()-p.min())*105+20,0,255).astype('uint8')
            h,w=a.shape;rgb[y-h//2:y-h//2+h,x-w//2:x-w//2+w]=a[:,:,None];return rgb
        if text:draw.text((x-17,y-6),text,fill=(130,130,130))
        return np.asarray(im)
    def test_blue_ring_verified_even_if_global_text_search_fails(self):
        with patch.object(self.model,'find_shake',return_value=(None,0.)):
            d=self.model.detect(self.sample(),reel_active=False)
        self.assertTrue(d.selected);self.assertEqual(d.shake,(320,140))
    def test_relocated_ring(self):
        d=self.model.detect(self.sample(center=(460,210)),reel_active=False)
        self.assertTrue(d.selected);self.assertEqual(d.shake,(460,210))
    def test_different_text_and_empty_ring(self):
        for text in ('OTHER',''):
            self.assertIsNone(self.model.find_selected_shake(self.sample(text=text))[0])
    def test_square_and_gray_ring_not_selected(self):
        for shape in ('square','gray'):
            self.assertIsNone(self.model.find_selected_shake(self.sample(shape=shape))[0])

class TestKeyGate(unittest.TestCase):
    def test_disabled_or_unfocused_never_sends_keys(self):
        io=WindowsInput.__new__(WindowsInput);io.lock=__import__('threading').RLock();io.armed=True;io.tap=None;io.valid=lambda:io.focused()
        from unittest.mock import Mock
        io.u=Mock();io.enabled=False;io.focused=lambda:True
        self.assertFalse(io.tap_enter());io.enabled=True;io.focused=lambda:False
        self.assertFalse(io.tap_navigation_toggle());io.u.keybd_event.assert_not_called()
    def test_enter_and_toggle_key_release(self):
        io=WindowsInput.__new__(WindowsInput);io.lock=__import__('threading').RLock();io.armed=True;io.tap=None;io.valid=lambda:io.focused()
        from unittest.mock import Mock,call
        io.u=Mock();io.enabled=True;io.focused=lambda:True
        with patch('main.time.sleep'):
            self.assertTrue(io.tap_enter());self.assertTrue(io.tap_navigation_toggle())
        self.assertEqual(io.u.keybd_event.call_args_list,[call(0x0D,0x1C,0,0),call(0x0D,0x1C,2,0),call(0xDC,0x2B,0,0),call(0xDC,0x2B,2,0)])

if __name__=='__main__':unittest.main()
