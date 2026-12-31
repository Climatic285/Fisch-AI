import unittest
from roblox_windows import WindowInfo, is_player, choose_window, choose_monitor, overlap_area
from main import WindowsInput

def win(hwnd=1,pid=100,title='Roblox',exe='RobloxPlayerBeta.exe',rect=(0,0,1920,1080),visible=True,minimized=False,children=()):
    return WindowInfo(hwnd,pid,title,exe,rect,visible,minimized,children)

MONITORS=[{'left':-1280,'top':0,'width':3200,'height':1080},{'left':0,'top':0,'width':1920,'height':1080},{'left':-1280,'top':0,'width':1280,'height':1024}]
class FakeResolver:
    def __init__(self,w):self.w=w;self.active=w.hwnd;self.same=True;self.bounds=w.rect
    def foreground(self):return self.active
    def still_same(self,target):return self.same
    def rect(self,hwnd):return self.bounds

class TestRobloxWindow(unittest.TestCase):
    def test_title_not_required(self):
        self.assertTrue(is_player(win(title='Fisch')));self.assertTrue(is_player(win(title='')))
    def test_browser_is_not_player(self):
        self.assertFalse(is_player(win(title='Fisch – Roblox',exe='chrome.exe')))
        self.assertFalse(is_player(win(title='Roblox',exe='msedge.exe')))
    def test_studio_and_launcher_excluded(self):
        self.assertFalse(is_player(win(title='Roblox Studio',exe='RobloxStudioBeta.exe')))
        self.assertFalse(is_player(win(title='Roblox',exe='RobloxPlayerLauncher.exe')))
    def test_store_host(self):
        self.assertTrue(is_player(win(title='Fisch',exe='ApplicationFrameHost.exe',children=('RobloxPlayerBeta.exe',))))
        self.assertTrue(is_player(win(title='Roblox',exe='Windows10Universal.exe')))
        self.assertTrue(is_player(win(title='Roblox',exe='ApplicationFrameHost.exe',children=('Windows10Universal.exe',))))
        self.assertFalse(is_player(win(title='Roblox',exe='ApplicationFrameHost.exe',children=('MicrosoftEdge.exe',))))
    def test_minimized_detectable(self):
        self.assertTrue(is_player(win(rect=(-32000,-32000,-31840,-31900),minimized=True)))
        self.assertFalse(is_player(win(visible=False)))
    def test_explicit_and_foreground_selection(self):
        a=win(hwnd=1);b=win(hwnd=2,rect=(0,0,1024,768));fake=win(hwnd=3,exe='chrome.exe')
        self.assertEqual(choose_window([a,b,fake],foreground=2),b)
        self.assertEqual(choose_window([a,b],selected=1),a)
        self.assertIsNone(choose_window([a,b],selected=99))
        self.assertEqual(choose_window([a,b,fake],foreground=3),a)
    def test_auto_monitor_negative_coordinates(self):
        self.assertEqual(choose_monitor((-1280,0,0,1024),MONITORS),2)
        self.assertEqual(choose_monitor((0,0,1920,1080),MONITORS),1)
        self.assertEqual(choose_monitor((-100,0,1500,1000),MONITORS),1)
        self.assertIsNone(choose_monitor((6000,0,7000,1000),MONITORS))
    def test_bound_window_focus_guard(self):
        w=win();io=WindowsInput.__new__(WindowsInput);io.target=w;io.resolver=FakeResolver(w);io.monitor=MONITORS[1]
        self.assertTrue(io.focused());io.resolver.active=2;self.assertFalse(io.focused());io.resolver.active=1;io.resolver.same=False;self.assertFalse(io.focused())
    def test_countdown_can_follow_window_monitor_change(self):
        w=win();io=WindowsInput.__new__(WindowsInput);io.target=w;io.resolver=FakeResolver(w);io.monitor=MONITORS[1];io.resolver.bounds=(-1280,0,0,1024)
        self.assertFalse(io.focused());self.assertTrue(io.focused(check_monitor=False))

if __name__=='__main__':unittest.main()
