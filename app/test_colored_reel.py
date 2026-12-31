"""Regression for a disappearing warm reel bar; synthetic geometry only."""
import unittest
import numpy as np
from vision import Vision, Reel

def colored(left=243,width=124,fish=393,progress=.45,color=(79,69,55),y=307,edge_noise=False):
    a=np.full((360,640,3), (112,86,92), dtype=np.uint8)
    a[y-6:y+7,196:445]=(25,28,34)
    a[y-7:y+8,left:left+width]=color
    a[y-3:y+4,left+7:left+18]=(150,145,142)  # small directional arrow
    a[y-9:y+10,fish-1:fish+2]=(67,76,89)
    if edge_noise:a[y-9:y+10,445:449]=(120,140,160)
    a[y+18:y+21,248:392]=(23,24,29)
    a[y+18:y+21,252:252+max(2,round(140*progress))]=(240,240,240)
    return a

class TestColoredReel(unittest.TestCase):
    def setUp(self):
        self.v=Vision()
        self.v.prev_reel=Reel(268,392,386,307,.44,.9)
    def test_olive_and_red_recovery(self):
        for left,fish,prog,color in [(243,393,.45,(79,69,55)),(211,399,.42,(79,66,53)),(196,345,.025,(79,32,37))]:
            r=self.v.find_reel(colored(left=left,fish=fish,progress=prog,color=color,edge_noise=True))
            self.assertIsNotNone(r)
            self.assertLessEqual(abs(r.left-left),3);self.assertLessEqual(abs(r.fish-fish),3)
            self.assertAlmostEqual(r.progress,prog,delta=.035);self.v.prev_reel=r
    def test_no_new_reel_based_on_color_alone(self):
        self.v.prev_reel=None
        self.assertIsNone(self.v.find_reel(colored()))
    def test_weak_background_is_not_a_reel(self):
        a=colored()
        a[322:337,248:392]=(112,86,92)
        self.assertIsNone(self.v.find_reel(a))
    def test_hint_recovers_colored_bar_when_progress_missing(self):
        from unittest.mock import patch
        a=colored()
        a[322:337,248:392]=(112,86,92)
        with patch.object(self.v,'reel_hint',return_value=True):
            d=self.v.detect(a,reel_active=True,scan_result=False)
        self.assertTrue(d.reel_visible)
        self.assertEqual(d.kind,'REEL')
        self.assertFalse(d.reel.progress_valid)
        self.assertAlmostEqual(d.reel.progress,.44)
    def test_hint_keeps_presence_without_marker(self):
        from unittest.mock import patch
        with patch.object(self.v,'reel_hint',return_value=True):
            d=self.v.detect(np.zeros((360,640,3),dtype=np.uint8),reel_active=True,scan_result=False)
        self.assertTrue(d.reel_visible)
        self.assertFalse(d.idle_visible)
    def test_short_gap_reacquisition(self):
        empty=np.zeros((360,640,3),dtype=np.uint8)
        for _ in range(3):self.assertNotEqual(self.v.detect(empty,reel_active=True).kind,'REEL')
        self.assertEqual(self.v.detect(colored(),reel_active=True).kind,'REEL')
    def test_waiting_disallows_colored_background(self):
        self.assertNotEqual(self.v.detect(colored(),reel_active=False).kind,'REEL')

if __name__=='__main__':unittest.main()
