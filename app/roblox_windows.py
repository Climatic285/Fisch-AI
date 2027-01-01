"""Roblox desktop-window discovery using public Windows metadata only.
No process memory reading, injection, privilege escalation or protection bypass.
Pure selection helpers can be tested without Windows.
"""
from dataclasses import dataclass
import ntpath, os

PLAYER_EXES={'robloxplayerbeta.exe','robloxplayer.exe','robloxapp.exe','roblox.exe'}
STORE_HOSTS={'applicationframehost.exe','windows10universal.exe'}

def basename(path):return ntpath.basename(path or '').casefold()

def title_hint(title):
    s=(title or '').casefold()
    return 'roblox' in s or 'fisch' in s

@dataclass(frozen=True)
class WindowInfo:
    hwnd:int
    pid:int
    title:str
    exe:str
    rect:tuple[int,int,int,int]
    visible:bool=True
    minimized:bool=False
    children:tuple[str,...]=()
    cls:str=''
    @property
    def area(self):
        x,y,r,b=self.rect;return max(0,r-x)*max(0,b-y)
    @property
    def display(self):return f'{self.title or "Roblox"} — {basename(self.exe) or "folyamat"} [{self.hwnd:X}]'


def is_player(w):
    if not w or not w.visible:return False
    exe=basename(w.exe); title=w.title.casefold()
    if 'roblox studio' in title or 'studio' in exe:return False
    if not w.minimized and w.area<300*180:return False
    # The executable identity is stronger than the user-visible window title.
    if w.cls=='macOS' and exe=='robloxplayer':return True
    if exe in PLAYER_EXES:return True
    # Store/UWP windows may be owned by a host; the child process identifies the app.
    if exe in STORE_HOSTS:
        children={basename(c) for c in w.children}
        if children & PLAYER_EXES:return True
        if exe=='windows10universal.exe' and title_hint(w.title):return True
        if 'windows10universal.exe' in children and title_hint(w.title):return True
    return False


def choose_window(windows,foreground=0,selected=None):
    candidates=[w for w in windows if is_player(w)]
    if selected is not None:
        return next((w for w in candidates if w.hwnd==selected),None)
    current=next((w for w in candidates if w.hwnd==foreground),None)
    if current:return current
    if not candidates:return None
    # Prefer visible, non-minimized play windows over background instances.
    return max(candidates,key=lambda w:(not w.minimized,w.area))


def overlap_area(rect,monitor):
    x,y,r,b=rect;mx,my=monitor['left'],monitor['top'];mr,mb=mx+monitor['width'],my+monitor['height']
    return max(0,min(r,mr)-max(x,mx))*max(0,min(b,mb)-max(y,my))


def choose_monitor(rect,monitors):
    # MSS monitor 0 is the virtual desktop; not a valid single capture target.
    if len(monitors)<2:return None
    best=max(range(1,len(monitors)),key=lambda i:overlap_area(rect,monitors[i]))
    return best if overlap_area(rect,monitors[best])>0 else None


class Win32Windows:
    def __init__(self):
        import ctypes as c
        from ctypes import wintypes as w
        self.c=c;self.w=w;self.u=c.windll.user32;self.k=c.windll.kernel32
        self.cb=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
        self.u.EnumWindows.argtypes=[self.cb,w.LPARAM];self.u.EnumWindows.restype=w.BOOL
        self.u.EnumChildWindows.argtypes=[w.HWND,self.cb,w.LPARAM];self.u.EnumChildWindows.restype=w.BOOL
        self.u.GetForegroundWindow.restype=w.HWND
        self.u.GetWindowTextW.argtypes=[w.HWND,w.LPWSTR,c.c_int];self.u.GetWindowTextW.restype=c.c_int
        self.u.GetClassNameW.argtypes=[w.HWND,w.LPWSTR,c.c_int];self.u.GetClassNameW.restype=c.c_int
        self.u.GetWindowThreadProcessId.argtypes=[w.HWND,c.POINTER(w.DWORD)];self.u.GetWindowThreadProcessId.restype=w.DWORD
        self.u.GetWindowRect.argtypes=[w.HWND,c.POINTER(w.RECT)];self.u.GetWindowRect.restype=w.BOOL
        for fn in ('IsWindowVisible','IsIconic','IsWindow','SetForegroundWindow'):
            f=getattr(self.u,fn);f.argtypes=[w.HWND];f.restype=w.BOOL
        self.u.ShowWindow.argtypes=[w.HWND,c.c_int];self.u.ShowWindow.restype=w.BOOL
        self.k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD];self.k.OpenProcess.restype=w.HANDLE
        self.k.QueryFullProcessImageNameW.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,c.POINTER(w.DWORD)];self.k.QueryFullProcessImageNameW.restype=w.BOOL
        self.k.CloseHandle.argtypes=[w.HANDLE];self.k.CloseHandle.restype=w.BOOL
        self.k.CreateToolhelp32Snapshot.argtypes=[w.DWORD,w.DWORD];self.k.CreateToolhelp32Snapshot.restype=w.HANDLE
        class PROCESSENTRY32W(c.Structure):
            _fields_=[('dwSize',w.DWORD),('cntUsage',w.DWORD),('th32ProcessID',w.DWORD),('th32DefaultHeapID',c.c_size_t),('th32ModuleID',w.DWORD),('cntThreads',w.DWORD),('th32ParentProcessID',w.DWORD),('pcPriClassBase',w.LONG),('dwFlags',w.DWORD),('szExeFile',w.WCHAR*260)]
        self.PROCESSENTRY32W=PROCESSENTRY32W
        for fn in ('Process32FirstW','Process32NextW'):
            f=getattr(self.k,fn);f.argtypes=[w.HANDLE,c.POINTER(PROCESSENTRY32W)];f.restype=w.BOOL
        self.process_names={}
    def snapshot_names(self):
        """Standard OS process listing; works even when a process path query is denied."""
        h=self.k.CreateToolhelp32Snapshot(0x00000002,0)
        if not h or h==self.c.c_void_p(-1).value:return {}
        names={};e=self.PROCESSENTRY32W();e.dwSize=self.c.sizeof(e)
        try:
            ok=self.k.Process32FirstW(h,self.c.byref(e))
            while ok:
                names[int(e.th32ProcessID)]=str(e.szExeFile);ok=self.k.Process32NextW(h,self.c.byref(e))
        finally:self.k.CloseHandle(h)
        return names
    def foreground(self):return int(self.u.GetForegroundWindow() or 0)
    def pid(self,hwnd):
        p=self.w.DWORD();self.u.GetWindowThreadProcessId(hwnd,self.c.byref(p));return int(p.value)
    def client(self,hwnd):
        w=self.w;c=self.c;r=w.RECT();pt=w.POINT()
        self.u.GetClientRect.argtypes=[w.HWND,c.POINTER(w.RECT)]
        self.u.ClientToScreen.argtypes=[w.HWND,c.POINTER(w.POINT)]
        if self.u.IsIconic(hwnd) or not self.u.GetClientRect(hwnd,c.byref(r)) or not self.u.ClientToScreen(hwnd,c.byref(pt)):raise ValueError('A kliens nem látható.')
        return pt.x,pt.y,pt.x+r.right,pt.y+r.bottom
    def rect(self,hwnd):
        r=self.w.RECT()
        if not self.u.GetWindowRect(hwnd,self.c.byref(r)):return (0,0,0,0)
        return (int(r.left),int(r.top),int(r.right),int(r.bottom))
    def exe(self,pid):
        h=self.k.OpenProcess(0x1000,False,pid)
        if h:
            try:
                buf=self.c.create_unicode_buffer(2048);size=self.w.DWORD(len(buf))
                if self.k.QueryFullProcessImageNameW(h,0,buf,self.c.byref(size)):return ntpath.basename(buf.value)
            finally:self.k.CloseHandle(h)
        return self.process_names.get(pid,'')
    def _children(self,hwnd):
        children=set()
        @self.cb
        def visit(child,lparam):
            try:
                exe=self.exe(self.pid(child))
                if exe:children.add(exe)
            except Exception:pass
            return True
        self.u.EnumChildWindows(hwnd,visit,0);return tuple(sorted(children))
    def inspect(self,hwnd):
        if not hwnd or not self.u.IsWindow(hwnd):return None
        title=self.c.create_unicode_buffer(1024);cls=self.c.create_unicode_buffer(256)
        self.u.GetWindowTextW(hwnd,title,len(title));self.u.GetClassNameW(hwnd,cls,len(cls))
        pid=self.pid(hwnd);exe=self.exe(pid);kids=self._children(hwnd) if basename(exe) in STORE_HOSTS and (title_hint(title.value) or basename(exe)=='applicationframehost.exe') else ()
        return WindowInfo(int(hwnd),pid,title.value,exe,self.rect(hwnd),bool(self.u.IsWindowVisible(hwnd)),bool(self.u.IsIconic(hwnd)),kids,cls.value)
    def enumerate(self):
        self.process_names=self.snapshot_names();out=[]
        @self.cb
        def visit(hwnd,lparam):
            try:
                if self.u.IsWindowVisible(hwnd):
                    info=self.inspect(hwnd)
                    if info and info.pid!=os.getpid() and (is_player(info) or title_hint(info.title) or 'roblox' in basename(info.exe)):out.append(info)
            except Exception:pass
            return True
        self.u.EnumWindows(visit,0);return out
    def still_same(self,target):
        return bool(target and self.u.IsWindow(target.hwnd) and self.pid(target.hwnd)==target.pid)
    def activate(self,target):
        if not self.still_same(target):return False
        if self.u.IsIconic(target.hwnd):self.u.ShowWindow(target.hwnd,9) # SW_RESTORE
        self.u.SetForegroundWindow(target.hwnd)
        return self.foreground()==target.hwnd
