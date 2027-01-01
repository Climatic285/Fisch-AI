"""Regression tests for marker-edge, recovery, braking and safety.
Synthetic pixels/geometry only; no Roblox control or network use.
"""
import unittest
from unittest.mock import Mock,patch
import numpy as np
from main import Controller
from safety import Watch
from vision import Vision,Detection,Reel
from test_controller import FakeIO
from test_colored_reel import colored


def white_edge(marker=None,left=245,right=365,y=295,progress=True):
    a=np.full((360,640,3),(114,108,124),dtype=np.uint8)
    a[y-5:y+6,194:446]=(25,28,34)
    a[y-7:y+8,left:right]=(240,240,240)
    if marker is not None:a[y-10:y+11,marker-1:marker+2]=(70,74,90)
    a[y+18:y+21,248:392]=(25,28,34)
    if progress:a[y+18:y+21,252:312]=(240,240,240)
    return a


def reel(x=320,p=.45,confidence=.9,valid=True,center=320):
    return Detection('REEL',reel=Reel(center-40,center+40,x,295,p,confidence,valid),reel_visible=True)


class EdgeMarker(unittest.TestCase):
    def test_both_bar_edges(self):
        for x in (245,365):
            v=Vision();v.prev_reel=Reel(245,365,x,295,.43,.9)
            r=v.find_reel(white_edge(x))
            self.assertIsNotNone(r.fish);self.assertLessEqual(abs(r.fish-x),2)
            self.assertGreaterEqual(r.confidence,.80);self.assertTrue(r.progress_valid)
    def test_plain_border_is_not_a_marker(self):
        v=Vision();v.prev_reel=Reel(245,365,364,295,.43,.9)
        self.assertIsNone(v.find_reel(white_edge()).fish)
    def test_edge_requires_known_reel(self):
        self.assertIsNone(Vision().find_reel(white_edge(365),allow_brown=False).fish)
    def test_edge_requires_vertical_extension(self):
        a=white_edge();a[292:299,362:365]=(70,74,90)
        v=Vision();v.prev_reel=Reel(245,365,360,295,.43,.9)
        self.assertIsNone(v.find_reel(a).fish)
    def test_missing_progress_color_recovered_only_with_hint(self):
        a=colored(color=(20,180,190),y=295,progress=.45);a[310:328,248:392]=(112,86,92)
        v=Vision();v.prev_reel=Reel(243,367,390,295,.45,.84)
        with patch.object(v,'reel_hint',return_value=True):
            r=v.detect(a,reel_active=True,scan_result=False).reel
        self.assertIsNotNone(r);self.assertFalse(r.progress_valid)
        self.assertAlmostEqual(r.progress,.45);self.assertLessEqual(abs(r.fish-393),2)
        with patch.object(v,'reel_hint',return_value=False):
            self.assertIsNone(v.detect(a,reel_active=True,scan_result=False).reel)


class ControlRecovery(unittest.TestCase):
    def setUp(self):
        self.io=FakeIO();self.c=Controller(self.io,auto_cast=False,confirm_reel=False);self.c.reset(0)
    def test_no_stale_velocity_after_missing_marker(self):
        self.c.tick(reel(340,center=320),1.)
        self.c.tick(reel(350,center=326),1.1)
        self.assertNotEqual(self.c.fish_velocity,0)
        self.c.tick(reel(None,confidence=.62),1.2)
        self.assertFalse(self.io.down);self.assertEqual(self.c.velocity,0);self.assertIsNone(self.c.last_fish)
        self.c.tick(reel(300,center=320),1.5)
        self.assertEqual(self.c.fish_velocity,0);self.assertFalse(self.io.down)
    def test_motion_without_progress_does_not_pause(self):
        for i in range(160):
            self.c.tick(reel(x=315+(i%12),center=318+(i%7),valid=False),1+i*.1)
        self.assertEqual(self.c.phase,'REEL');self.assertEqual(self.c.completed,0)
    def test_captured_long_hold_releases_then_continues(self):
        for i in range(100):self.c.tick(reel(x=390,center=320+(i%2)),1+i*.1)
        self.assertEqual(self.c.phase,'REEL');self.assertTrue(self.io.down)
        self.assertIn('release',self.io.actions[3:]);self.assertEqual(self.c.completed,0)
        self.assertLess(self.c.last_t-self.c.down_at,4.8)
    def test_identical_frame_still_pauses(self):
        self.c.tick(reel(340),1.);self.c.tick(reel(340),1.1)
        self.c.tick(reel(340),13.3)
        self.assertEqual(self.c.phase,'PAUSED');self.assertFalse(self.io.down)
    def test_fresh_moving_frame_cancels_stale_motion_timeout(self):
        self.c.tick(reel(340),1.);self.c.tick(reel(341),1.1)
        self.c.tick(reel(301),13.4)
        self.assertEqual(self.c.phase,'REEL');self.assertFalse(self.io.down)
    def test_brake_for_fast_approach(self):
        self.c.tick(reel(345,center=280),1.)
        self.c.tick(reel(345,center=304),1.1)
        self.c.tick(reel(345,center=330),1.2)
        self.assertFalse(self.io.down)
    def test_uncertain_marker_cannot_control_or_train(self):
        self.c.tick(reel(350,confidence=.65),1.)
        self.assertFalse(self.io.down);self.assertEqual(self.c.episode.good,0)


class CaptureWatch(unittest.TestCase):
    def setUp(self):
        self.io=Mock(armed=True,recover_frames=True,stamp=9.4,frame='view')
        self.io.safe.return_value=False;self.io.focused.return_value=True;self.io.view.return_value='view'
        self.watch=Watch(lambda _:False);self.watch.io=self.io
    def test_short_gap_releases_without_disarming(self):
        with patch('safety.time.monotonic',return_value=10.):
            self.watch.sample();self.watch.sample()
        self.io.release_all.assert_called_once();self.io.disarm.assert_not_called()
        self.io.safe.return_value=True;self.watch.sample()
        self.assertIsNone(self.watch.recovering)
    def test_long_gap_disarms(self):
        with patch('safety.time.monotonic',return_value=12.):self.watch.sample()
        self.io.disarm.assert_called_once()
    def test_focus_loss_disarms_even_during_a_gap(self):
        self.io.focused.return_value=False
        with patch('safety.time.monotonic',return_value=10.):self.watch.sample()
        self.io.disarm.assert_called_once()
    def test_changed_window_disarms(self):
        self.io.view.return_value='other'
        with patch('safety.time.monotonic',return_value=10.):self.watch.sample()
        self.io.disarm.assert_called_once()
    def test_other_modes_do_not_recover_stale_capture(self):
        self.io.recover_frames=False
        with patch('safety.time.monotonic',return_value=10.):self.watch.sample()
        self.io.disarm.assert_called_once()
    def test_f9_disarms_during_recovery(self):
        with patch('safety.time.monotonic',return_value=10.):self.watch.sample()
        self.watch.read=lambda k:k==120;self.watch.sample()
        self.io.disarm.assert_called_once();self.assertTrue(self.watch.block)

if __name__=='__main__':unittest.main()
