"""Synthetic, color-independent and effect-occlusion regressions. No game inputs."""
import unittest
from unittest.mock import patch
import numpy as np
from vision import Vision,Reel,Detection
from test_colored_reel import colored
from main import Controller
from test_controller import FakeIO
from diagnostics import DetectionTrace


def empty(color=(110,50,160),fish=393):
    a=colored(color=color,y=295,fish=fish)
    a[313:316,248:392]=(23,24,29)
    return a


class InitialReel(unittest.TestCase):
    def test_empty_trough_four_hues(self):
        for color in [(20,180,190),(110,50,160),(240,240,240),(79,69,55)]:
            v=Vision()
            with patch.object(v,'reel_hint',return_value=True):r=v.detect(empty(color),False,False,1.).reel
            self.assertIsNotNone(r,color);self.assertFalse(r.progress_valid);self.assertEqual(r.source,'empty_track')
            self.assertLessEqual(abs(r.fish-393),2)
    def test_empty_trough_requires_hint(self):
        v=Vision()
        with patch.object(v,'reel_hint',return_value=False):self.assertIsNone(v.detect(empty(),False,False,1.).reel)
    def test_empty_trough_requires_actual_strip(self):
        a=empty();a[310:328,248:392]=(112,86,92)
        v=Vision()
        with patch.object(v,'reel_hint',return_value=True):self.assertIsNone(v.detect(a,False,False,1.).reel)
    def test_empty_trough_requires_marker(self):
        a=empty();a[286:304,392:395]=(25,28,34);a[286:289,392:395]=(112,86,92);a[302:306,392:395]=(112,86,92)
        v=Vision()
        with patch.object(v,'reel_hint',return_value=True):self.assertIsNone(v.detect(a,False,False,1.).reel)
    def test_thick_fake_marker_no_acquisition(self):
        a=empty();a[286:305,388:400]=(67,76,89)
        with patch.object(Vision,'reel_hint',return_value=True):self.assertIsNone(Vision().detect(a,False,False,1.).reel)
    def test_empty_trough_edge_marker(self):
        for x in (243,367):
            with patch.object(Vision,'reel_hint',return_value=True):r=Vision().detect(empty(fish=x),False,False,1.).reel
            self.assertIsNotNone(r);self.assertLessEqual(abs(r.fish-x),2);self.assertFalse(r.progress_valid)
    def test_ordinary_colored_edge_marker(self):
        for x in (243,367):
            with patch.object(Vision,'reel_hint',return_value=True):r=Vision().detect(colored(color=(110,50,160),y=295,fish=x),False,False,1.).reel
            self.assertIsNotNone(r);self.assertLessEqual(abs(r.fish-x),2);self.assertTrue(r.progress_valid)
    def test_initial_empty_to_live_control(self):
        for color in [(20,180,190),(110,50,160),(240,240,240),(79,69,55)]:
            v=Vision();io=FakeIO();c=Controller(io,auto_cast=False);c.reset(0)
            with patch.object(v,'reel_hint',return_value=True):
                for i in range(3):
                    t=1+i*.12;c.tick(v.detect(empty(color),c.phase=='REEL',False,t),t)
                self.assertEqual(c.phase,'REEL',color);self.assertTrue(io.down);self.assertEqual(c.episode.progress_samples,0)
                for i in range(7):
                    t=1.4+i*.12;c.tick(v.detect(colored(color=color,y=295,progress=.1+i*.03),True,False,t),t)
            self.assertTrue(c._committed(),color);self.assertEqual(c.episode.progress_samples,7);self.assertEqual(c.completed,0)


class TemporaryEffect(unittest.TestCase):
    def setUp(self):
        self.v=Vision();self.a=colored(color=(110,50,160),y=295)
        with patch.object(self.v,'reel_hint',return_value=True):self.assertIsNotNone(self.v.detect(self.a,False,False,1.).reel)
    def test_recent_anchor_can_bridge_hint_occlusion(self):
        with patch.object(self.v,'reel_hint',return_value=False):
            d=self.v.detect(self.a,True,False,1.3)
        self.assertIsNotNone(d.reel);self.assertTrue(d.reel.progress_valid);self.assertEqual(d.reel.source,'recent_geometry')
    def test_recent_fallback_cannot_refresh_self(self):
        with patch.object(self.v,'reel_hint',return_value=False):
            self.assertIsNotNone(self.v.detect(self.a,True,False,1.4).reel)
            self.assertEqual(self.v.reel_anchor_stamp,1.)
            self.assertIsNone(self.v.detect(self.a,True,False,1.81).reel)
    def test_fallback_requires_real_progress(self):
        with patch.object(self.v,'reel_hint',return_value=False):self.assertIsNone(self.v.detect(empty(),True,False,1.4).reel)
    def test_fallback_requires_marker(self):
        a=self.a.copy();a[286:305,392:395]=(25,28,34);a[286:289,392:395]=(112,86,92);a[302:306,392:395]=(112,86,92)
        with patch.object(self.v,'reel_hint',return_value=False):self.assertIsNone(self.v.detect(a,True,False,1.4).reel)
    def test_no_anchor_without_stamp(self):
        with patch.object(self.v,'reel_hint',return_value=False):self.assertIsNone(self.v.detect(self.a,True,False).reel)
    def test_false_waiting_frame_clears_anchor(self):
        with patch.object(self.v,'reel_hint',return_value=False):
            self.v.detect(np.zeros_like(self.a),False,False,2.)
            self.assertIsNone(self.v.detect(self.a,True,False,2.1).reel)


class Trace(unittest.TestCase):
    def test_trace_bounded_and_unknown_progress_not_fabricated(self):
        trace=DetectionTrace();trace.begin('FISH','Black Fairy Rod')
        for i in range(1200):trace.add(1234+i*.1,Detection('REEL',reel=Reel(250,344,330,295,.86,.82,False,'empty_track'),confidence=.82,reel_visible=True),'REEL')
        data=trace.export();self.assertLessEqual(len(data['frames']),900);self.assertLessEqual(data['frames'][-1]['t']-data['frames'][0]['t'],90)
        self.assertIsNone(data['frames'][-1]['reel']['progress']);self.assertEqual(data['rod'],'Black Fairy Rod')
        self.assertNotIn('image',data['frames'][-1]);self.assertEqual(data['frames'][-1]['reel']['source'],'empty_track')
    def test_trace_resets_and_has_no_absolute_time(self):
        trace=DetectionTrace();trace.add(100000.,Detection(),'READY');self.assertEqual(trace.export()['frames'][0]['t'],0.)
        trace.begin('OBSERVE');self.assertEqual(trace.export()['frames'],[])
    def test_trace_does_not_store_arbitrary_text_from_detectors(self):
        trace=DetectionTrace();trace.add(100.,Detection('other',reel=Reel(1,2,1,1,.5,.9,True,'unknown'),result='name'), 'unknown')
        d=trace.export()['frames'][0];self.assertEqual(d['kind'],'WAIT');self.assertEqual(d['phase'],'READY');self.assertIsNone(d['result']);self.assertEqual(d['reel']['source'],'standard')

if __name__=='__main__':unittest.main()
