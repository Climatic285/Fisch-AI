import subprocess as sp,sys,tempfile
from pathlib import Path
from PIL import Image
import numpy as np
from vision import Vision
from replay import replay
def pts(f):
    cmd=['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time','-of','csv=p=0',f]
    ts=[float(s.split(',')[0]) for s in sp.check_output(cmd,text=True).splitlines() if s.split(',')[0]]
    with tempfile.TemporaryDirectory() as d:
        sp.run(['ffmpeg','-loglevel','error','-i',f,'-vf',r'select=not(mod(n\,15)),scale=640:360:flags=area','-vsync','0',d+'/%05d.png'],check=True)
        for i,t in enumerate(ts[::15],1):
            with Image.open(Path(d)/f'{i:05}.png') as img:yield t,np.asarray(img.convert('RGB'))
if __name__=='__main__':
    for i,f in enumerate(sys.argv[1:]):print(i,replay(pts(f),Vision(),f'evidence/pts{i}.csv'),flush=True)
