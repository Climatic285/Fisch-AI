"""Fast/large/small reel regressions, using synthetic images and fake input only."""
import unittest
from unittest.mock import patch
import numpy as np
from main import Controller
from vision import Detection,Reel,Vision,grayscale
from learning import Learner
from test_controller import FakeIO
from test_reel_quality import white_edge


def detected(p=.1,confidence=.9,fish=330,left=270,right=350,y=295,valid=True):
    return Detection('REEL',reel=Reel(left,right,fish,y,p,confidence,valid),confidence=confidence,reel_visible=True)


class Acquisition(unittest.TestCase):
    def setUp(self):
        self.io=FakeIO();self.learner=Learner(persist=False);self.c=Controller(self.io,auto_cast=False,learner=self.learner);self.c.reset(0)
    def tick(self,t,d=None):self.c.tick(d if d is not None else detected(),t)
    def test_one_independently_visible_dropout(self):
        self.tick(1.0);self.tick(1.1,Detection(reel_visible=True));self.tick(1.2)
        self.assertEqual(self.c.phase,'BITE');self.assertFalse(self.io.down)
        self.tick(1.3);self.assertEqual(self.c.phase,'REEL');self.assertTrue(self.io.down);self.assertEqual(self.c.episode.samples,3)
    def test_missing_marker_not_a_sample(self):
        self.tick(1.0);self.tick(1.1,detected(fish=None,confidence=.62));self.tick(1.2)
        self.assertEqual(self.c.phase,'BITE');self.tick(1.3);self.assertEqual(self.c.phase,'REEL');self.assertEqual(self.c.episode.samples,3)
    def test_unverified_wait_resets_candidate(self):
        self.tick(1);self.tick(1.1,Detection());self.tick(1.2);self.tick(1.3)
        self.assertEqual(self.c.phase,'BITE');self.assertFalse(self.io.down)
    def test_second_gap_resets(self):
        self.tick(1);self.tick(1.1,Detection(reel_visible=True));self.tick(1.2,Detection(reel_visible=True));self.tick(1.3);self.tick(1.4)
        self.assertEqual(self.c.phase,'BITE');self.assertFalse(self.io.down)
    def test_late_gap_resets(self):
        self.tick(1);self.tick(1.3,Detection(reel_visible=True));self.tick(1.4);self.tick(1.5)
        self.assertEqual(self.c.phase,'BITE');self.assertFalse(self.io.down)
    def test_idle_contradiction_resets(self):
        self.tick(1);self.tick(1.1,Detection(reel_visible=True,idle_visible=True));self.tick(1.2);self.tick(1.3)
        self.assertEqual(self.c.phase,'BITE');self.assertFalse(self.io.down)
    def test_confirmed_shake_resets(self):
        self.tick(1);self.tick(1.1,Detection('SHAKE',shake=(200,100),confidence=.9));self.tick(1.2);self.tick(1.3)
        self.assertEqual(self.c.phase,'BITE');self.assertFalse(self.io.down);self.assertIn(('click',200,100),self.io.actions)
    def test_new_shape_does_not_inherit_weak_confidence(self):
        self.tick(1);self.tick(1.1,detected(confidence=.77,left=220,right=380,y=307))
        self.assertIsNone(self.c.reel_candidate);self.assertFalse(self.io.down)
    def test_duplicate_stamp_cannot_confirm(self):
        self.tick(1);self.tick(1);self.tick(1);self.tick(1.1)
        self.assertEqual(self.c.phase,'BITE');self.assertFalse(self.io.down)
    def test_preliminary_progress_is_only_counted_after_confirmation(self):
        self.tick(1,detected(.1));self.tick(1.1,detected(.25));self.assertIsNone(self.c.episode)
        self.tick(1.2,detected(.4));self.assertEqual(self.c.phase,'REEL');self.assertEqual(self.c.episode.progress_samples,3)
        self.assertAlmostEqual(self.c.episode.start,1);self.assertAlmostEqual(self.c.reel_progress_min,.1)
    def test_preliminary_unknown_progress_does_not_become_real(self):
        self.tick(1,detected(.99,valid=False));self.tick(1.1,detected(.99,valid=False));self.tick(1.2,detected(.4));self.assertEqual(self.c.episode.progress_samples,1);self.assertEqual(self.c.episode.max_progress,.4)
    def test_quick_confirmed_catch_with_three_reliable_frames(self):
        self.tick(1,detected(.75));self.tick(1.1,detected(.93));self.tick(1.2,detected(.99))
        self.tick(1.4,Detection(result='success',result_confidence=.95,idle_visible=True))
        self.tick(3.2,Detection(result='success',result_confidence=.95,idle_visible=True))
        self.assertEqual(self.c.completed,1);self.assertEqual(self.learner.summary()['success'],1)
    def test_86_percent_still_not_success(self):
        self.tick(1,detected(.75));self.tick(1.1,detected(.82));self.tick(1.2,detected(.86))
        self.tick(1.4,Detection(result='success',result_confidence=.95,idle_visible=True))
        self.tick(3.2,Detection(result='success',result_confidence=.95,idle_visible=True))
        self.assertEqual(self.c.completed,0);self.assertFalse(self.io.down)
    def test_extremely_short_false_reel_never_clicks(self):
        self.tick(1,detected(.99));self.tick(1.1,Detection(idle_visible=True));self.tick(1.2,detected(.99))
        self.assertFalse(self.io.down);self.assertEqual(self.c.completed,0)


class ExtremeWidths(unittest.TestCase):
    def test_extreme_widths_with_hint(self):
        for w in (16,20,25,29,220,225):
            v=Vision();l=320-w//2;a=white_edge(320,left=l,right=l+w)
            with patch.object(v,'reel_hint',return_value=True):r=v.detect(a,False,False,1.).reel
            self.assertIsNotNone(r,w);self.assertLessEqual(abs(r.right-r.left-w),2);self.assertLessEqual(abs(r.fish-320),2)
            self.assertTrue(r.progress_valid)
    def test_extreme_width_requires_hint(self):
        for w in (20,225):
            v=Vision();l=320-w//2;a=white_edge(320,left=l,right=l+w)
            with patch.object(v,'reel_hint',return_value=False):self.assertIsNone(v.detect(a,False,False,1.).reel)
    def test_extreme_width_plain_bar_not_marker(self):
        for w in (20,225):
            v=Vision();l=320-w//2;a=white_edge(left=l,right=l+w)
            with patch.object(v,'reel_hint',return_value=True):self.assertIsNone(v.detect(a,False,False,1.).reel)
    def test_extreme_width_thick_graphic_does_not_count(self):
        v=Vision();a=white_edge(left=208,right=433);a[285:306,315:325]=(70,74,90)
        with patch.object(v,'reel_hint',return_value=True):self.assertIsNone(v.detect(a,False,False,1.).reel)


class VectorizedMarker(unittest.TestCase):
    def test_white_matches_scalar_on_random_stripes(self):
        rng=np.random.default_rng(42)
        for _ in range(20):
            a=rng.uniform(0,255,(360,640)).astype(np.float32);left,right,y=245,365,295
            a[y-6:y+7,left:right]=240
            x=int(rng.integers(left+4,right-4));a[y-6:y+7,x]=70
            row=a[y-4:y+5].mean(0);candidates=[]
            for i in range(left+4,right-4):
                v=a[y-6:y+7,i];side=(row[i-4:i-2].mean()+row[i+2:i+4].mean())/2
                contrast=side-float(v.mean())
                if contrast>24 and np.std(v)<36:candidates.append((contrast,i))
            self.assertEqual(Vision._white_interior_marker(a,left,right,y),max(candidates)[1] if candidates else None)


    def test_idle_slot_vector_matches_scalar(self):
        def reference(rgb):
            g=grayscale(rgb[315:360,185:456])
            for y in range(0,37,3):
                edges=np.percentile(np.abs(np.diff(g[y:y+9],axis=1)),40,axis=0)
                for width in (20.,21.,22.,23.,24.,25.,26.,27.):
                    for center in (318.,320.,322.):
                        xs=np.rint(center-185+(np.arange(10)-4.5)*width).astype(int)
                        if xs[0]<2 or xs[-1]>=len(edges)-2:continue
                        vals=np.max(edges[xs[:,None]+np.arange(-2,3)[None,:]],axis=1)
                        if (vals>=15).sum()>=8 and vals[0]>=12 and vals[-1]>=12:return True
            return False
        rng=np.random.default_rng(42);frames=[np.zeros((360,640,3),dtype=np.uint8)]
        for width in (20,24,27):
            a=np.full((360,640,3),40,dtype=np.uint8)
            for x in np.rint(320+(np.arange(10)-4.5)*width).astype(int):a[325:355,x:x+2]=230
            frames.append(a)
        frames.append(rng.integers(0,255,(360,640,3),dtype=np.uint8))
        for frame in frames:self.assertEqual(Vision.idle_hotbar(frame),reference(frame))
    def test_bottom_full_progress_stripe_tracks(self):
        a=white_edge(320,left=245,right=365,y=307);a[325:328,252:392]=240
        r=Vision().find_reel(a)
        self.assertIsNotNone(r);self.assertEqual(r.progress,1.);self.assertTrue(r.progress_valid)

if __name__=='__main__':unittest.main()
