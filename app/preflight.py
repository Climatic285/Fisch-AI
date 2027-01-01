from pathlib import Path
import numpy as np
import hashlib,json
BASE=Path(__file__).resolve().parent
def verify(root=BASE):
    manifest=json.loads((root/'models.json').read_text(encoding='ascii'))
    for name in ('shake_model','shake_prototypes','result_model','reel_hint_model'):
        p=root/(name+'.npz')
        if hashlib.sha256(p.read_bytes()).hexdigest()!=manifest[p.name]:raise ValueError('Hibás felismerő: '+name)
        with np.load(p,allow_pickle=False) as data:
            if not all(np.isfinite(v).all() for v in data.values()):raise ValueError('Hibás érték.')
def startup():
    import cv2,mss,sys,tkinter as tk
    if sys.platform=='darwin':
        from mac_backend import Desktop
        desktop=Desktop()
        for name in ('CGPreflightScreenCaptureAccess','CGPreflightListenEventAccess','CGPreflightPostEventAccess','CGWindowListCopyWindowInfo'):
            getattr(desktop.q,name)
    else:import pystray
    from vision import Vision
    from dashboard import dashboard
    from rod_catalog import load
    load();verify();Vision().detect(np.zeros((360,640,3),np.uint8),False)
    r=tk.Tk();r.withdraw();r.update_idletasks();r.destroy()
