"""One interactive Fisch AI process per Windows session; relaunch restores it."""
NAME='Local\\FischAI-ControlCenter-Single-v1'
ACTIVATE=NAME+'-Activate'

class Kernel:
    def __init__(self):
        import ctypes
        from ctypes import wintypes as w
        self.ctypes=ctypes;self.k=ctypes.WinDLL('kernel32',use_last_error=True)
        for n,args,restype in (
            ('CreateEventW',[w.LPVOID,w.BOOL,w.BOOL,w.LPCWSTR],w.HANDLE),
            ('CreateMutexW',[w.LPVOID,w.BOOL,w.LPCWSTR],w.HANDLE),
            ('SetEvent',[w.HANDLE],w.BOOL),
            ('WaitForSingleObject',[w.HANDLE,w.DWORD],w.DWORD),
            ('CloseHandle',[w.HANDLE],w.BOOL)):
            f=getattr(self.k,n);f.argtypes=args;f.restype=restype
    def create_event(self,name):
        h=self.k.CreateEventW(None,False,False,name)
        if not h:raise self.ctypes.WinError(self.ctypes.get_last_error())
        return h
    def create_mutex(self,name):
        self.ctypes.set_last_error(0)
        h=self.k.CreateMutexW(None,False,name);err=self.ctypes.get_last_error()
        if not h:raise self.ctypes.WinError(err)
        return h,err==183
    def signal(self,h):return bool(self.k.SetEvent(h))
    def pending(self,h):return self.k.WaitForSingleObject(h,0)==0
    def close(self,h):
        if h:self.k.CloseHandle(h)

class WindowsInstance:
    def __init__(self,api=None):
        self.api=api or Kernel();self.event=None;self.mutex=None;self.primary=False
        try:
            self.event=self.api.create_event(ACTIVATE)
            self.mutex,exists=self.api.create_mutex(NAME)
            self.primary=not exists
            if exists:
                if not self.api.signal(self.event):raise OSError('A meglévő Fisch AI példányt nem lehet aktiválni.')
                self.close()
        except Exception:
            self.close();raise
    def poll(self):
        return bool(self.primary and self.event and self.api.pending(self.event))
    def close(self):
        for h in (self.event,self.mutex):
            if h:self.api.close(h)
        self.event=None;self.mutex=None
