import csv
from learning import Learner
def replay(frames,model,output):
    from main import Controller,PassiveInput
    reason=[];l=Learner(persist=False)
    c=Controller(PassiveInput(),auto_cast=False,learner=l,on_status=reason.append,observe_only=False)
    c.reset(0);prev=-1
    with open(output,'w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f);out.writerow('ido_mp felismeres fazis minoseg haladas progress_valid ok eredmeny esemenyazonosito hal_x bal jobb'.split())
        for t,img in frames:
            if t<=prev:raise ValueError('Hiányzó vagy hibás videó-időbélyeg.')
            prev=t;reason.clear();c.last_event=None
            d=model.detect(img,c.phase=='REEL' and c._committed(),stamp=t)
            c.tick(d,t);r=d.reel;e=c.last_event or {}
            out.writerow([t,d.kind,c.phase,d.confidence,r.progress if r and r.progress_valid else '',int(bool(r and r.progress_valid)),c.reason or ' '.join(reason) or d.kind,e.get('outcome',''),e.get('id',c.uid if c.phase=='REEL' else ''),r.fish if r else '',r.left if r else '',r.right if r else ''])
    return l.summary()
def video_frames(path):
    import cv2
    cap=cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():raise ValueError('A videó nem nyitható meg.')
        while True:
            ok,bgr=cap.read()
            if not ok:break
            yield cap.get(cv2.CAP_PROP_POS_MSEC)/1000,cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)
    finally:cap.release()
