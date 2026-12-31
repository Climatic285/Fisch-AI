"""Optional custom YOLO data preparation. Review labels before training."""
import argparse
from pathlib import Path
import random


def prepare(videos, root):
    import cv2
    from vision import Vision,normalize
    root=root.resolve();rnd=random.Random(42)
    for split in ('train','val'):
        for kind in ('images','labels'):(root/kind/split).mkdir(parents=True,exist_ok=True)
    total=0
    for vi,path in enumerate(videos):
        model=Vision();cap=cv2.VideoCapture(str(path));fps=cap.get(cv2.CAP_PROP_FPS) or 30;step=max(1,int(fps/4));i=0
        if not cap.isOpened():raise SystemExit(f'Nem nyitható meg: {path}')
        while True:
            ok,bgr=cap.read()
            if not ok:break
            if i%step==0:
                rgb=normalize(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB));d=model.detect(rgb)
                # Only confidence-qualified positive annotations, plus some background.
                if (d.kind=='SHAKE' and d.confidence>=.50) or (d.kind=='WAIT' and rnd.random()<.12):
                    split='val' if (vi==len(videos)-1 if len(videos)>1 else int(i/fps)//8%5==4) else 'train'
                    name=f'v{vi:03}_{i:07}';image=root/'images'/split/(name+'.jpg');label=root/'labels'/split/(name+'.txt')
                    cv2.imwrite(str(image),cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR))
                    if d.shake:
                        x,y=d.shake;label.write_text(f'0 {x/640:.6f} {y/360:.6f} {36/640:.6f} {36/360:.6f}\n')
                    else:label.write_text('')
                    total+=1
            i+=1
        cap.release()
    yaml=root/'data.yaml';yaml.write_text(f'path: "{root.as_posix()}"\ntrain: images/train\nval: images/val\nnames:\n  0: shake\n',encoding='utf-8')
    print(f'{total} automatikusan előcímkézett kép. Ellenőrizd a címkéket (pl. LabelImg) a tanítás előtt!\n{yaml}')


def train(root,epochs):
    from ultralytics import YOLO
    yaml=root.resolve()/'data.yaml'
    if not yaml.exists():raise SystemExit('Előbb készíts és ellenőrizz egy adatkészletet.')
    m=YOLO('yolo11n.pt');result=m.train(data=str(yaml),epochs=epochs,imgsz=640,project='runs',name='fisch_shake');print(result.save_dir)


if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True);a=sub.add_parser('prepare');a.add_argument('videos',nargs='+',type=Path);a.add_argument('--root',type=Path,default=Path('dataset'));b=sub.add_parser('train');b.add_argument('--root',type=Path,default=Path('dataset'));b.add_argument('--epochs',type=int,default=40);args=p.parse_args()
    if args.cmd=='prepare':prepare(args.videos,args.root)
    else:train(args.root,args.epochs)
