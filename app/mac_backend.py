"""macOS Quartz desktop adapter. All window and pointer coordinates are points."""
import threading,time
from pathlib import Path
from roblox_windows import WindowInfo,overlap_area
from safety import View

KEYS={117:97,118:98,119:100,120:101,0x57:13,0x41:0,0x53:1,0x44:2,32:49,13:36,220:42}

class Instance:
    def __init__(self):
        import fcntl
        path=Path.home()/'Library'/'Application Support'/'FischAI'
        path.mkdir(parents=True,exist_ok=True)
        self.file=(path/'instance.lock').open('a')
        try:fcntl.flock(self.file,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:self.primary=False
        else:self.primary=True
    def close(self):self.file.close()
    def poll(self):return False

def contains(r,p):
    return r[0]<=p[0]<r[2] and r[1]<=p[1]<r[3]

def content_rect(rect):
    l,t,r,b=rect
    # In a 16:9 game window, exclude top decoration, not a strip at both ends.
    extra=b-t-round((r-l)*9/16)
    return (l,t+extra,r,b) if 18<=extra<=44 else rect

class Desktop:
    def __init__(self):
        import Quartz as q
        import AppKit
        self.q=q;self.kit=AppKit;self.process_names={}
    def permissions(self,control,request=False):
        q=self.q
        for pre,ask,name in [('CGPreflightScreenCaptureAccess','CGRequestScreenCaptureAccess','Képernyőfelvétel'),
                             ('CGPreflightListenEventAccess','CGRequestListenEventAccess','Bevitel figyelése'),
                             ('CGPreflightPostEventAccess','CGRequestPostEventAccess','Kisegítő lehetőségek')][:3 if control else 2]:
            if not getattr(q,pre)():
                if request:getattr(q,ask)()
                raise ValueError('macOS engedély szükséges – '+name+'. Engedélyezd, majd indítsd újra az appot.')
    def key(self,vk):
        q=self.q
        if vk==1:return bool(q.CGEventSourceButtonState(0,0))
        return bool(q.CGEventSourceKeyState(0,KEYS[vk]))
    def windows(self):
        q=self.q
        for w in q.CGWindowListCopyWindowInfo(q.kCGWindowListOptionOnScreenOnly|q.kCGWindowListExcludeDesktopElements,0) or ():
            if w.get('kCGWindowAlpha',1)<=0:continue
            b=w['kCGWindowBounds'];x,y=int(b['X']),int(b['Y'])
            yield w,(x,y,x+int(b['Width']),y+int(b['Height']))
    def app(self,pid):
        return self.kit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    def enumerate(self):
        result=[]
        for w,rect in self.windows():
            if w['kCGWindowLayer']!=0 or 'roblox' not in str(w.get('kCGWindowOwnerName','')).lower():continue
            pid=int(w['kCGWindowOwnerPID']);app=self.app(pid)
            if not app or str(app.bundleIdentifier()).lower()!='com.roblox.robloxplayer':continue
            result.append(WindowInfo(int(w['kCGWindowNumber']),pid,str(w.get('kCGWindowName') or 'Roblox'),'RobloxPlayer',rect,cls='macOS'))
        return result
    def foreground(self):
        active=self.kit.NSWorkspace.sharedWorkspace().frontmostApplication()
        if not active:return 0
        pid=active.processIdentifier()
        return next((w.hwnd for w in self.enumerate() if w.pid==pid),0)
    def still_same(self,target):
        return any(w.hwnd==target.hwnd and w.pid==target.pid for w in self.enumerate())
    def front(self,target):
        active=self.kit.NSWorkspace.sharedWorkspace().frontmostApplication()
        if active and active.processIdentifier()==target.pid:
            for w in self.enumerate():
                if w.pid==target.pid:return w.rect if w.hwnd==target.hwnd else None
        return None
    def activate(self,target):
        app=self.app(target.pid)
        return bool(self.still_same(target) and app and app.activateWithOptions_(self.kit.NSApplicationActivateIgnoringOtherApps))
    def point_owner(self,p):
        return next((int(w['kCGWindowNumber']) for w,r in self.windows() if contains(r,p)),0)
    def cursor(self):
        pos=self.q.CGEventGetLocation(self.q.CGEventCreate(None))
        return round(pos.x),round(pos.y)
    def post(self,event):
        if event is None:raise ValueError('Nem hozható létre a macOS-esemény.')
        self.q.CGEventPost(self.q.kCGHIDEventTap,event)
    def keyboard(self,key,down):self.post(self.q.CGEventCreateKeyboardEvent(None,KEYS[key],down))
    def mouse(self,kind,p):self.post(self.q.CGEventCreateMouseEvent(None,kind,p,0))

class Input:
    def __init__(self,monitor,enabled,keys_enabled,resolver,target):
        self.monitor,self.enabled,self.keys_enabled,self.resolver,self.target=monitor,enabled,keys_enabled,resolver,target
        self.lock=threading.RLock();self.armed=True;self.held=set();self.down=False
        self.frame=self.stamp=self.held_since=self.expected=None
        resolver.permissions(enabled or keys_enabled,True)
    def activate(self):return self.resolver.activate(self.target)
    def key(self,vk):return self.resolver.key(vk)
    def focused(self,check_monitor=True):
        rect=self.resolver.front(self.target)
        if not rect:return False
        return not check_monitor or overlap_area(rect,self.monitor)>=(rect[2]-rect[0])*(rect[3]-rect[1])*.5
    def view(self):
        rect=self.resolver.front(self.target)
        if not rect:raise ValueError(self.focus_reason())
        return View(content_rect(rect))
    def focus_reason(self):return 'A Roblox ablaka vagy a fókusz megváltozott. Válts vissza a játékra.'
    def safe(self):
        now=time.monotonic()
        if (self.stamp is not None and now-self.stamp>.45) or (self.held_since is not None and now-self.held_since>6):return False
        return self.focused() and (self.frame is None or self.view()==self.frame)
    def check(self,p=None):
        self.resolver.permissions(True)
        if not self.armed or not self.safe():raise ValueError(self.focus_reason())
        if p is not None:
            b=self.view().box()
            if not (b['left']<=p[0]<b['left']+b['width'] and b['top']<=p[1]<b['top']+b['height'] and self.resolver.point_owner(p)==self.target.hwnd):
                raise ValueError('A célpont takarásban van vagy az ablakon kívül esik.')
    def move(self,x,y):
        with self.lock:
            if not self.enabled:return
            p=self.view().point(x,y);self.check(p)
            self.resolver.mouse(5,p)
            for _ in range(6):
                if self.resolver.cursor()==p:self.expected=p;return
                time.sleep(.003)
            raise ValueError('A kurzor nem érte el a célpontot.')
    def press(self):
        with self.lock:
            if not self.enabled or self.down:return
            p=self.resolver.cursor();self.check(p)
            if self.key(1) or (self.expected is not None and p!=self.expected) or self.resolver.cursor()!=p:raise ValueError('Az egér állapota megváltozott.')
            self.down=True;self.held_since=time.monotonic();self.expected=None
            self.resolver.mouse(1,p)
    def release(self):
        with self.lock:
            if self.down:
                self.resolver.mouse(2,self.resolver.cursor());self.down=False;self.held_since=None
    def click(self,x,y):self.release();self.move(x,y);self.press();self.release()
    def _down(self,k):
        with self.lock:
            self.check()
            if k in self.held or self.key(k):return False
            self.held.add(k);self.resolver.keyboard(k,True);return True
    def key_down(self,k):
        if self.keys_enabled and k in (87,65,83,68,32):self._down(k)
    def key_up(self,k):
        with self.lock:
            if k in self.held:self.resolver.keyboard(k,False);self.held.remove(k)
    def tap(self,k):
        if not self.enabled or not self._down(k):return False
        try:time.sleep(.035)
        finally:self.key_up(k)
        return True
    def tap_navigation_toggle(self):return self.tap(220)
    def tap_enter(self):return self.tap(13)
    def release_all(self):
        with self.lock:
            try:self.release()
            finally:
                for k in tuple(self.held):
                    try:self.key_up(k)
                    except Exception:pass
    def disarm(self):
        with self.lock:self.armed=False;self.release_all()
