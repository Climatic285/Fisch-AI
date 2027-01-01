import unittest
from unittest.mock import patch
import numpy as np
from vision import Vision
from test_colored_reel import colored

class Geometry(unittest.TestCase):
    def setUp(self):self.v=Vision()
    def test_colors_need_hint(self):
        for c in [(20,180,190),(110,50,160),(180,80,40),(79,69,55)]:
            a=colored(color=c,y=295,progress=.45)
            with patch.object(self.v,'reel_hint',return_value=False):
                self.assertNotEqual(self.v.detect(a,reel_active=False,scan_result=False).kind,'REEL')
            with patch.object(self.v,'reel_hint',return_value=True):
                d=self.v.detect(a,reel_active=False,scan_result=False)
            self.assertEqual(d.kind,'REEL')
            self.assertAlmostEqual(d.reel.progress,.45,delta=.035)
            self.assertLessEqual(abs(d.reel.fish-393),3)
            self.assertLessEqual(abs(d.reel.left-243),3)
    def test_unknown_progress_not_full(self):
        a=colored(color=(20,180,190),y=295,progress=.86)
        with patch.object(self.v,'reel_hint',return_value=True):
            r=self.v.detect(a,reel_active=False,scan_result=False).reel
            self.assertAlmostEqual(r.progress,.86,delta=.035)
            a[310:328,248:392]=(112,86,92)
            self.assertIsNone(self.v.detect(a,reel_active=False,scan_result=False).reel)
    def test_background_with_hint_is_not_reel(self):
        a=np.random.default_rng(42).integers(0,255,(360,640,3),dtype=np.uint8)
        with patch.object(self.v,'reel_hint',return_value=True):
            self.assertNotEqual(self.v.detect(a,reel_active=False,scan_result=False).kind,'REEL')
    def test_marker_missing(self):
        a=colored(color=(20,180,190),y=295,progress=.42)
        a[286:305,392:395]=(25,28,34)
        # Border/arrow is not enough to acquire a fish marker on the track.
        with patch.object(self.v,'reel_hint',return_value=True):
            self.assertIsNone(self.v.detect(a,reel_active=False,scan_result=False).reel)
