"""Windows tray lifecycle. Tray callbacks only send events to the Tk thread."""
from pathlib import Path
import queue,threading,time,sys

class TrayBridge:
    def __init__(self,icon_path=None,factory=None,supported=None):
        self.icon_path=Path(icon_path or Path(__file__).with_name('icon.ico'))
        self.factory=factory;self.supported=sys.platform=='win32' if supported is None else supported
        self.events=queue.Queue();self.icon=None;self.thread=None;self.ready=False;self.starting=False;self.closed=False;self.error=''
    def post(self,action):
        if self.closed:return
        if action in ('stop','exit') and getattr(self,'emergency',None):
            try:self.emergency()
            finally:self.events.put(action)
        else:self.events.put(action)
    def _create(self):
        if self.factory:return self.factory(self)
        import pystray
        from PIL import Image
        with Image.open(self.icon_path) as f:image=f.convert('RGBA').resize((64,64))
        def item(label,action,default=False):
            return pystray.MenuItem(label,lambda icon,item:self.post(action),default=default)
        return pystray.Icon('FischAI',image,'Fisch AI',pystray.Menu(
            item('Fisch AI megnyitása','restore',True),
            item('Horgászat leállítása (F9)','stop'),
            item('Taktikakereső megnyitása','research'),
            item('Taktikakeresés indítása','search'),
            item('Kilépés','exit')))
    def start(self):
        if self.closed or not self.supported:return False
        if self.ready or self.starting:return True
        self.starting=True;self.error=''
        def worker():
            try:
                self.icon=self._create()
                if self.closed:return
                def setup(icon):
                    try:
                        if self.closed:icon.stop();return
                        icon.visible=True;self.post('ready')
                    except Exception as e:self.error=str(e);self.post('failed')
                self.icon.run(setup=setup)
            except Exception as e:self.error=str(e);self.post('failed')
            finally:
                if not self.closed:self.post('ended')
        self.thread=threading.Thread(target=worker,daemon=True,name='Fisch notification tray');self.thread.start()
        return True
    def poll(self):
        out=[]
        while True:
            try:event=self.events.get_nowait()
            except queue.Empty:break
            if event=='ready':self.ready=True;self.starting=False
            if event in ('failed','ended'):self.ready=False;self.starting=False
            out.append(event)
        return out
    def close(self):
        self.closed=True
        if self.icon is not None:
            try:self.icon.stop()
            except Exception:pass
        self.ready=False;self.starting=False
