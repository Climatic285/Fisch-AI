"""Render a Hungarian tutorial from real, non-interactive demo mode captures."""
import argparse
import subprocess
import runpy
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
VERSION=runpy.run_path(str(Path(__file__).resolve().parents[1]/"app"/"version.py"))["VERSION"]

STEPS = [
    ('01_start', 'Válaszd ki a botot', 'Horgászat',
     'Nyisd meg a Robloxot és a Fisch AI-t. Válaszd ki az aktuális horgászbotodat. Egyedi botnévhez használd a Betöltés gombot.',
     'Az első próbához az automatika maradjon kikapcsolva.', 10),
    ('02_countdown', 'Indítás és leállítás', 'Horgászat',
     'Sikeres felismerési próba után az automatika külön engedélyezhető. Nyomd meg a START-ot, és válts a Robloxra az öt másodperc alatt.',
     'STOP vagy F9: bármikor leállíthatod a folyamatot.', 11),
    ('03_ai', 'Tanítsd a modellt', 'AI',
     'Kattints a Tanulj tőlem gombra, vagy nyomj F6-ot. Horgássz kézzel. A program megfigyeli a horgászcsíkot, így valós mintákat gyűjthet.',
     'A tanulás botprofilonként történik. A rásegítéshez ellenőrzött minták kellenek.', 12),
    ('04_prompt', 'Adj meg egy utasítást', 'Prompt',
     'Írd be az utasítást. Készíts tervet, ellenőrizd a lépéseket, majd hagyd jóvá. Csak ezután használható a START vagy az F7.',
     'A mozgás külön engedélyt igényel.', 10),
    ('05_settings', 'Szabd személyre', 'Beállítások',
     'A háttér és az animáció itt állítható be. Az automatikus frissítés külön engedélyezhető: szünetben letölt, telepít és újraindul.',
     'A Robloxnak vezérlés közben előtérben kell maradnia.', 10),
    ('06_advanced', 'További eszközök', 'Haladó beállítások',
     'Nyisd meg a Haladó beállításokat. Itt találod az ablakválasztást, a SHAKE módot, a felismerési próbát, a naplót és az adatkezelést.',
     'Megosztás csak külön engedéllyel. Központi szerver még nincs.', 11),
]

def font(n, bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans' + ('-Bold' if bold else '') + '.ttf', n)

def wrapped(draw, content, xy, width, f, color, spacing=12):
    x,y=xy
    line=''
    for word in content.split():
        trial=(line+' '+word).strip()
        if line and draw.textlength(trial,font=f)>width:
            draw.text((x,y),line,font=f,fill=color);y+=f.size+spacing;line=word
        else:line=trial
    if line:draw.text((x,y),line,font=f,fill=color);y+=f.size+spacing
    return y

def base():
    im=Image.new('RGB',(1920,1080),'#0b1020');d=ImageDraw.Draw(im)
    d.rectangle((0,0,1920,8),fill='#53e6c6')
    d.text((48,36),'FISCH AI',font=font(39,True),fill='#edf5ff')
    d.text((272,45),f'v{VERSION} BETA  /  GYORS ÚTMUTATÓ',font=font(23,True),fill='#a3afc6')
    d.text((48,1024),'BEMUTATÓ MÓD • nincs élő játékvezérlés',font=font(21),fill='#a3afc6')
    d.text((1872,1024),'github.com/Climatic285/Fisch-AI',font=font(21),fill='#a3afc6',anchor='ra')
    return im,d

def render(source, dest):
    dest=dest.resolve(); dest.parent.mkdir(parents=True,exist_ok=True)
    work=dest.parent/'tutorial-slides';work.mkdir(exist_ok=True)
    entries=[]
    for i,(name,heading,tab,body,note,duration) in enumerate(STEPS,1):
        im,d=base()
        shot=Image.open(source/(name+'.png')).convert('RGB')
        shot.thumbnail((1220,892),Image.Resampling.LANCZOS)
        x=48+(1220-shot.width)//2;y=112+(888-shot.height)//2
        d.rounded_rectangle((36,100,1280,1008),radius=22,fill='#111a2b',outline='#24354c',width=2)
        im.paste(shot,(x,y))
        d.rounded_rectangle((1300,100,1872,1008),radius=22,fill='#111a2b',outline='#24354c',width=2)
        d.text((1340,145),f'{i:02} / {len(STEPS):02}   ·   {tab}',font=font(23,True),fill='#53e6c6')
        y=wrapped(d,heading,(1340,210),490,font(48,True),'#edf5ff',10)+34
        y=wrapped(d,body,(1340,y),490,font(34),'#edf5ff',14)+42
        d.line((1340,y,1832,y),fill='#24354c',width=2);y+=24
        bottom=wrapped(d,note,(1340,y),490,font(27,True),'#53e6c6',12)
        if bottom>958:raise ValueError(f'Text overflow: {name}, {bottom}')
        for j in range(len(STEPS)):
            x=1340+j*84
            d.rounded_rectangle((x,970,x+72,978),radius=4,fill='#53e6c6' if j<i else '#24354c')
        path=work/f'{i:02}.png';im.save(path);entries.append((path,duration))
    manifest=work/'concat.txt'
    manifest.write_text(''.join(f"file '{p.name}'\nduration {t}\n" for p,t in entries)+f"file '{entries[-1][0].name}'\n",encoding='utf-8')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(manifest),'-t',str(sum(t for _,t in entries)),'-vf','fps=30,format=yuv420p','-c:v','libx264','-preset','medium','-crf','20','-movflags','+faststart',str(dest)],check=True)
    print(f'{dest.name}: {sum(t for _,t in entries)} seconds, {dest.stat().st_size} bytes')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('frames',type=Path);p.add_argument('output',type=Path);a=p.parse_args();render(a.frames,a.output)
