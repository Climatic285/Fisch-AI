import unittest
from unittest.mock import Mock
from mac_backend import Input,KEYS,content_rect
from roblox_windows import WindowInfo,is_player

class MacTests(unittest.TestCase):
    def setUp(self):
        self.r=Mock()
        self.r.front.return_value=(-640,0,0,388)
        self.r.key.return_value=False
        self.r.cursor.return_value=(-320,208)
        self.r.point_owner.return_value=5
        self.w=WindowInfo(5,9,'Roblox','RobloxPlayer',self.r.front(),cls='macOS')
        self.io=Input(dict(left=-640,top=0,width=640,height=400),True,True,self.r,self.w)
    def test_view(self):
        self.assertTrue(is_player(self.w))
        self.assertEqual(self.io.view().point(320,180),(-320,208))
        self.assertEqual(content_rect((0,0,1440,900)),(0,0,1440,900))
        self.assertEqual(KEYS[120],101)
    def test_stop(self):
        self.io.press();self.io.key_down(87)
        self.r.front.return_value=None
        self.assertFalse(self.io.safe())
        self.io.disarm();self.io.disarm()
        self.r.keyboard.assert_called_with(87,False)
        self.r.mouse.assert_called_with(2,(-320,208))
        self.assertFalse(self.io.held or self.io.down)
        with self.assertRaises(ValueError):self.io.press()
    def test_passive(self):
        self.io.enabled=self.io.keys_enabled=False
        self.io.click(320,180);self.io.tap_enter();self.io.key_down(87)
        self.r.mouse.assert_not_called();self.r.keyboard.assert_not_called()
    def test_blocked(self):
        self.r.point_owner.return_value=8
        with self.assertRaises(ValueError):self.io.press()
        self.r.mouse.assert_not_called()
    def test_permissions(self):
        self.r.permissions.side_effect=ValueError()
        with self.assertRaises(ValueError):self.io.tap_enter()
        self.r.keyboard.assert_not_called()
    def test_resized(self):
        self.io.frame=self.io.view();self.r.front.return_value=(-600,0,0,350)
        self.assertFalse(self.io.safe())
