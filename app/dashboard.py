"""Dark animated desktop dashboard, prompt planning, bounded live operations."""
import json,re,os
from storage import pool,write_json,backup,restore
import math, queue, random, sys, threading, time
from prompt_engine import PromptRunner, parse_prompt, ollama_plan
from learning import Learner, OUTCOME_LABELS
from neural import Coach, gpu_trainer
from research import TOPICS, DEFAULT_TOPIC, History, ResearchService, browser_query, public_url
from tray_bridge import TrayBridge
from version import VERSION
import rod_catalog,updater,auto_update
from safety import Camera,Watch,shutdown
from diagnostics import DetectionTrace
from pathlib import Path
from start_gate import StartGate
from roblox_windows import Win32Windows, is_player, choose_window, choose_monitor, basename

BG='#0b1020'; PANEL='#111a2b'; PANEL2='#162238'; LINE='#24354c'; TEXT='#edf5ff'; SUB='#a3afc6'; TEAL='#53e6c6'; PURPLE='#a99aff'; WARN='#f9b979'; RED='#ff7896'


def can_edit(visible,focused,selected):
    return bool(visible and focused and selected)

def dashboard(args,model,Controller,WindowsInput,instance=None):
    import tkinter as tk
    from tkinter import ttk
    mac=sys.platform=='darwin'
    demo=args.demo or sys.platform not in ('win32','darwin')
    if demo:
        cap=None;monitors=[None,{'left':0,'top':0,'width':1920,'height':1080}];u=None;resolver=None
    elif mac:
        import mss
        from mac_backend import Desktop,Input
        WindowsInput=Input;resolver=Desktop();cap=None
        with mss.mss() as inventory:monitors=inventory.monitors
    else:
        import ctypes,mss,numpy as np
        try:ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except Exception:pass
        u=ctypes.windll.user32;cap=None;resolver=Win32Windows()
        with mss.mss() as inventory:monitors=inventory.monitors
    watch=Watch(resolver.key if mac and not demo else lambda k:bool(u.GetAsyncKeyState(k)&0x8000));camera=Camera(model);trace=DetectionTrace()
    learner=Learner(persist=not demo,enabled=not demo)
    profile_file=learner.path.parent/'neural_profile.txt'
    initial_profile='Alapértelmezett'
    if not demo:
        try:initial_profile=profile_file.read_text(encoding='utf-8').strip()[:70] or initial_profile
        except (OSError,UnicodeError):pass
    coach=Coach(learner.path.parent,initial_profile,persist=not demo)
    catalog_cache=learner.path.parent/'rod_catalog.json'
    catalog=rod_catalog.load(None if demo else catalog_cache)
    research_service=ResearchService(History(learner.path.parent/'tactics_history.json',persist=not demo))
    tray=TrayBridge(supported=not demo and sys.platform=='win32')
    tray.emergency=lambda:watch.halt('Tálca – leállítva.')
    root=tk.Tk();root.title('Fisch AI — Control Center');root.geometry(f'{min(1080,root.winfo_screenwidth()-40)}x{min(790,root.winfo_screenheight()-90)}');root.minsize(690,460);root.configure(bg=BG)
    try:
        from pathlib import Path
        root.iconbitmap(str(Path(__file__).with_name('icon.ico')))
    except tk.TclError:pass
    root.option_add('*Font',('Segoe UI',10));style=ttk.Style(root)
    try:style.theme_use('clam')
    except tk.TclError:pass
    style.configure('TCombobox',fieldbackground=PANEL2,background=PANEL2,foreground=TEXT,arrowcolor=TEAL,bordercolor=LINE,lightcolor=LINE,darkcolor=LINE)
    style.map('TCombobox',fieldbackground=[('readonly',PANEL2)],foreground=[('readonly',TEXT)])
    style.configure('TSpinbox',fieldbackground=PANEL2,background=PANEL2,foreground=TEXT,arrowcolor=TEAL,bordercolor=LINE)
    style.configure('Live.Horizontal.TProgressbar',background=TEAL,troughcolor=LINE,bordercolor=LINE,lightcolor=TEAL,darkcolor=TEAL,thickness=9)
    def frame(parent,bg=PANEL,**kw):return tk.Frame(parent,bg=bg,**kw)
    def label(parent,text='',size=10,fg=TEXT,bg=PANEL,bold=False,**kw):return tk.Label(parent,text=text,font=('Segoe UI',size,'bold' if bold else 'normal'),fg=fg,bg=bg,anchor='w',**kw)
    def button(parent,text,cmd,primary=False):
        b=tk.Button(parent,text=text,command=cmd,font=('Segoe UI',10,'bold'),bg=TEAL if primary else PANEL2,fg=BG if primary else TEXT,activebackground='#8bf4df' if primary else LINE,activeforeground=BG if primary else TEXT,bd=0,highlightthickness=0,cursor='hand2',padx=15,pady=10);return b
    def check(parent,text,var):return tk.Checkbutton(parent,text=text,variable=var,bg=PANEL,fg=TEXT,activebackground=PANEL,activeforeground=TEXT,selectcolor=PANEL2,highlightthickness=0,anchor='w')
    prefs=learner.path.parent/'preferences12.json'
    try:config=json.loads(prefs.read_text(encoding='utf8')) if not demo else {}
    except Exception:config={}
    if type(config)!=dict:config={}
    animation=tk.BooleanVar(value=config.get('animation',True) is True)
    collect=tk.BooleanVar(value=True);background=tk.BooleanVar(value=True)
    permanent=frame(root,PANEL2);permanent.pack(fill='x',side='top')
    live_mode=tk.StringVar(value='Szünet')
    button(permanent,'STOP · F9',lambda:stop('Leállítva.'),True).pack(side='left')
    button(permanent,'Kilépés',lambda:close()).pack(side='right')
    label(permanent,'',11,TEAL,PANEL2,True,textvariable=live_mode).pack(side='left',padx=14)
    shell=frame(root,BG);shell.pack(fill='both',expand=True)
    side=frame(shell,'#0e1627',width=182);side.pack(side='left',fill='y');side.pack_propagate(False)
    content=frame(shell,BG);content.pack(side='left',fill='both',expand=True,padx=22,pady=18)
    logo=frame(side,'#0e1627');logo.pack(fill='x',padx=20,pady=(10,8));label(logo,'FISCH',22,TEAL,'#0e1627',True).pack(anchor='w');label(logo,'CONTROL CENTER',9,SUB,'#0e1627',True).pack(anchor='w')
    nav=frame(side,'#0e1627');nav.pack(fill='x',padx=12)
    pages={};nav_buttons={};selection=tk.StringVar(value='dashboard')
    def show(name):
        for f in pages.values():f.pack_forget()
        pages[name].pack(fill='both',expand=True)
        selection.set(name);viewport.yview_moveto(0)
        primary={'learning':'neural','research':'settings','data':'settings','logs':'settings'}.get(name,name)
        for k,b in nav_buttons.items():b.configure(bg=PANEL2 if k==primary else '#0e1627',fg=TEAL if k==primary else SUB)
    for key,text in [('dashboard','Horgászat'),('neural','AI'),('prompt','Prompt'),('settings','Beállítások')]:
        b=tk.Button(nav,text=text,command=lambda k=key:show(k),font=('Segoe UI',11,'bold'),anchor='w',padx=15,pady=5,bg='#0e1627',fg=SUB,activebackground=PANEL2,activeforeground=TEXT,bd=0,highlightthickness=0,cursor='hand2');b.pack(fill='x',pady=3);nav_buttons[key]=b
    foot=frame(side,'#0e1627');foot.pack(side='bottom',fill='x',padx=14,pady=14)
    label(foot,'F6  Tanulj tőlem',10,SUB,'#0e1627').pack(anchor='w',pady=3)
    label(foot,'F8  Horgászat',10,SUB,'#0e1627').pack(anchor='w',pady=3)
    label(foot,'F9  Vészleállítás',10,RED,'#0e1627',True).pack(anchor='w',pady=3)
    button(foot,'Háttérbe',lambda:hide_window()).pack(fill='x',pady=(7,3))
    label(foot,f'v{VERSION} · Beta',9,SUB,'#0e1627').pack(anchor='w',pady=(7,0))
    viewport=tk.Canvas(content,bg=BG,highlightthickness=0)
    vs=ttk.Scrollbar(content,orient='vertical',command=viewport.yview);vs.pack(side='right',fill='y')
    hs=ttk.Scrollbar(content,orient='horizontal',command=viewport.xview);hs.pack(side='bottom',fill='x')
    viewport.configure(yscrollcommand=vs.set,xscrollcommand=hs.set);viewport.pack(fill='both',expand=True)
    content=frame(viewport,BG);inner=viewport.create_window(0,0,anchor='nw',window=content)
    content.bind('<Configure>',lambda e:viewport.configure(scrollregion=viewport.bbox('all')))
    viewport.bind('<Configure>',lambda e:viewport.itemconfigure(inner,width=max(e.width,content.winfo_reqwidth())))
    root.bind('<MouseWheel>',lambda e:viewport.yview_scroll(-int(e.delta/120),'units'))
    hero=tk.Canvas(content,height=86,bg='#102135',highlightthickness=0);hero.pack(fill='x',pady=(0,16));hero.bind('<Configure>',lambda e:None)
    phase=0.;rng=random.Random(28);particles=[(rng.random(),rng.random(),rng.uniform(.003,.015),rng.randint(2,4)) for i in range(34)]
    def animate():
        nonlocal phase
        if not root.winfo_exists():return
        if (phase and not animation.get()) or root.state() in ('withdrawn','iconic'):
            root.after(250,animate);return
        phase+=.055;w=max(1,hero.winfo_width());h=max(1,hero.winfo_height());hero.delete('animated')
        # Smooth ocean current, layered sweeping paths and drifting particles.
        for i,col in enumerate(('#15364d','#17445a','#1a5b68','#277575')):
            coords=[]
            for x in range(0,w+20,16):
                y=h*.64+i*16+15*math.sin(x/90+phase+i*.8)+7*math.sin(x/44-phase*.75);coords.extend((x,y))
            hero.create_line(*coords,fill=col,width=2,smooth=True,tags='animated')
        for px,py,speed,r in particles:
            x=(px+phase*speed)%1*w;y=py*h+5*math.sin(phase*1.6+px*10);hero.create_oval(x-r,y-r,x+r,y+r,fill='#285d70' if r<4 else '#3f8d93',outline='',tags='animated')
        hero.create_rectangle(0,0,min(w*.53,430),h,fill='#102135',outline='',stipple='gray50',tags='animated')
        hero.create_text(22,16,text='Fisch AI',font=('Segoe UI',23,'bold'),fill=TEXT,anchor='nw',tags='animated');hero.create_text(24,57,text='Horgászat és AI-tanulás',font=('Segoe UI',11),fill=SUB,anchor='nw',tags='animated')
        hero.create_text(w-22,27,text='BEMUTATÓ' if demo else ('KÖZÖSSÉGI MÓD' if link.config else 'HELYI ÜZEMMÓD'),fill=TEAL,font=('Segoe UI',9,'bold'),anchor='ne',tags='animated')
        root.after(42,animate)
    body=frame(content,BG);body.pack(fill='both',expand=True)
    for name in ('dashboard','prompt','learning','neural','research','data','settings','logs'):pages[name]=frame(body,BG)
    status=tk.StringVar(value='Szünet');description=tk.StringVar(value='Kattints a START gombra, majd válts át a Roblox ablakba.');detect=tk.StringVar(value='–');confidence=tk.StringVar(value='–');cycles=tk.StringVar(value='0');mode=tk.StringVar(value='–');plan_state=tk.StringVar(value='Adj meg egy utasítást.');countdown=tk.StringVar(value='');enabled=tk.BooleanVar(value=False);keys_enabled=tk.BooleanVar(value=False);autocast=tk.BooleanVar(value=True);shake_method=tk.StringVar(value='UI Navigation (Enter)');monitor_var=tk.StringVar(value='Auto' if args.monitor==0 else str(args.monitor));window_var=tk.StringVar(value='Automatikus Roblox-keresés');window_status=tk.StringVar(value='Roblox: keresésre vár');duration=tk.DoubleVar(value=args.cast_duration);engine=tk.StringVar(value='offline');ollama_model=tk.StringVar(value='qwen2.5:3b');learning_enabled=tk.BooleanVar(value=True);retry_losses=tk.BooleanVar(value=True);learn_total=tk.StringVar(value='0');learn_success=tk.StringVar(value='0');learn_loss=tk.StringVar(value='0');learn_unknown=tk.StringVar(value='0');learn_detail=tk.StringVar(value='Még nincs tanulási tapasztalat.');learn_path=tk.StringVar(value='');policy_text=tk.StringVar(value='Kiegyensúlyozott')
    hide_after_start=tk.BooleanVar(value=True);hide_on_close=tk.BooleanVar(value=True)
    research_topic=tk.StringVar(value=DEFAULT_TOPIC);research_query=tk.StringVar(value='')
    research_auto=tk.BooleanVar(value=False);research_ai=tk.BooleanVar(value=False)
    research_status=tk.StringVar(value='A kereséshez internetkapcsolat szükséges.')
    research_history=tk.StringVar(value='Korábbi kutatások')
    research_source=tk.StringVar(value='Válassz egy forrást a részletekhez.')
    rod_profile=tk.StringVar(value=coach.profile);active_profile=tk.StringVar(value=coach.profile)
    rod_info=tk.StringVar(value=rod_catalog.describe(catalog,coach.profile))
    catalog_status=tk.StringVar(value=f"{len(catalog['rods'])} bot · wiki-adatok: {catalog['updated']}")
    update_notice=tk.StringVar(value=f'v{VERSION} · Nincs még ellenőrizve')
    update_auto=tk.BooleanVar(value=config.get('update_auto',True) is True)
    update_target=None if demo else auto_update.installed_target()
    update_install=tk.BooleanVar(value=bool(update_target) and config.get('update_install',False) is True)
    last_auto_attempt=config.get('last_auto_attempt','') if isinstance(config.get('last_auto_attempt',''),str) else ''
    auto_deadline=0.;staged=None;auto_idle=auto_update.IdleGate();cleanup_next=time.monotonic()+70
    catalog_auto=tk.BooleanVar(value=config.get('catalog_auto',True) is True)
    update_queue=queue.Queue();update_busy=set();update_next={'check':0.,'catalog':0.};release=None;downloaded=None
    update_cancel=threading.Event()
    updates_dir=learner.path.parent/'Updates'
    if not demo:
        try:update_next['catalog']=time.monotonic()+max(0.,86400-max(0.,time.time()-catalog_cache.stat().st_mtime))
        except OSError:pass
    ai_real=tk.StringVar(value='0');ai_human=tk.StringVar(value='0');ai_training=tk.StringVar(value='0')
    ai_status=tk.StringVar(value='Mintagyűjtés');ai_detail=tk.StringVar(value='');ai_backend=tk.StringVar(value='');observe_info=tk.StringVar(value='A saját horgászatod mintáiból tanul.')
    neural_assist=tk.BooleanVar(value=True);gpu_enabled=tk.BooleanVar(value=True)
    for key,var in [('hide',hide_after_start),('x',hide_on_close)]:
        if type(config.get(key))==bool:var.set(config[key])
    coach.async_save=True
    def card(parent,title):
        c=frame(parent,PANEL,highlightbackground=LINE,highlightthickness=1);label(c,title,11,SUB,bold=True).pack(anchor='w',padx=18,pady=(15,7));return c
    def stat(parent,title,var):
        c=card(parent,title);c.pack(side='left',fill='both',expand=True,padx=(0,8));label(c,'',25,TEAL,bold=True,textvariable=var).pack(anchor='w',padx=18,pady=(0,15));return c
    overview=pages['dashboard']
    live=card(overview,'Horgászbot és indítás');live.pack(fill='x',pady=(0,12))
    pr=frame(live);pr.pack(fill='x',padx=18,pady=(0,5))
    label(pr,'Horgászbot:',10,SUB).pack(side='left')
    profile_entry=ttk.Combobox(pr,textvariable=rod_profile,values=rod_catalog.choices(catalog),width=28)
    profile_entry.pack(side='left',fill='x',expand=True,padx=8,ipady=6)
    profile_entry.bind('<<ComboboxSelected>>',lambda e:switch_profile())
    profile_entry.bind('<Return>',lambda e:switch_profile())
    profile_button=button(pr,'Betöltés',lambda:switch_profile());profile_button.pack(side='left')
    label(live,'',9,SUB,textvariable=rod_info,wraplength=620,justify='left').pack(anchor='w',padx=18,pady=(0,5))
    rod_profile.trace_add('write',lambda *_:rod_info.set(rod_catalog.describe(catalog,rod_profile.get())))
    check(live,'Automatikus horgászat engedélyezése',enabled).pack(anchor='w',padx=18,pady=(2,0))
    label(live,'Kikapcsolva a START csak felismerési próbát indít.',9,SUB,wraplength=620).pack(anchor='w',padx=18,pady=(0,4))
    r=frame(live);r.pack(fill='x',padx=18,pady=(3,12));main_actions=r
    start_button=button(r,'▶  START',lambda:request_start('fish'),True);start_button.pack(side='left',fill='x',expand=True)
    button(r,'STOP · F9',lambda:stop('Kézi leállítás.')).pack(side='left',padx=8)
    observe_button=button(r,'Tanulj tőlem · F6',lambda:request_start('observe'));observe_button.pack(side='left')
    state_card=card(overview,'Élő állapot');state_card.pack(fill='x',pady=(0,12))
    label(state_card,'',23,TEXT,bold=True,textvariable=status).pack(anchor='w',padx=18,pady=(0,4))
    label(state_card,'',10,SUB,textvariable=description,wraplength=620,justify='left').pack(anchor='w',padx=18,pady=(0,10))
    prog=ttk.Progressbar(state_card,maximum=100,style='Live.Horizontal.TProgressbar');prog.pack(fill='x',padx=18,pady=(0,10))
    label(state_card,'',10,TEAL,textvariable=window_status,wraplength=620,justify='left').pack(anchor='w',padx=18,pady=(0,12))
    row=frame(overview,BG);row.pack(fill='x')
    stat(row,'Felismerés',detect);stat(row,'Bizalom',confidence);stat(row,'Fogási ciklus',cycles)
    label(overview,'Roblox előtérben · F9 bármikor leállítja a vezérlést.',9,WARN,BG,wraplength=650).pack(anchor='w',pady=7)
    label(overview,'',9,TEAL,BG,textvariable=update_notice,wraplength=620).pack(anchor='w',pady=(0,5))
    # Prompt page
    prompt_page=pages['prompt'];pbox=card(prompt_page,'Utasítás');pbox.pack(fill='both',expand=True)
    prompt=tk.Text(pbox,height=4,wrap='word',bg=PANEL2,fg=TEXT,insertbackground=TEAL,selectbackground='#294f62',relief='flat',bd=0,padx=12,pady=10,font=('Segoe UI',12));prompt.pack(fill='x',padx=18,pady=(2,10));prompt.insert('1.0','Menj előre 3 másodpercet, majd jobbra 1 mp, ugorj, horgássz 1 halat.')
    erow=frame(pbox);erow.pack(fill='x',padx=18,pady=(0,5))
    for value,txt in [('offline','Offline magyar/angol'),('ollama','Ollama helyi AI')]:tk.Radiobutton(erow,text=txt,variable=engine,value=value,bg=PANEL,fg=TEXT,activebackground=PANEL,activeforeground=TEXT,selectcolor=PANEL2,highlightthickness=0).pack(side='left',padx=(0,10))
    check(pbox,'Mozgás engedélyezése (WASD és ugrás)',keys_enabled).pack(anchor='w',padx=18,pady=(0,4))
    r=frame(pbox);r.pack(fill='x',padx=18,pady=(3,8));button(r,'Terv készítése',lambda:prepare_plan(),True).pack(side='left');button(r,'Terv jóváhagyása',lambda:arm()).pack(side='left',padx=8);prompt_start_button=button(r,'▶ START',lambda:request_start('prompt'));prompt_start_button.pack(side='left');button(r,'Törlés',lambda:clear_plan()).pack(side='right')
    label(pbox,'',10,TEAL,textvariable=plan_state,wraplength=610,justify='left').pack(anchor='w',padx=18,pady=(0,7));label(pbox,'Tervezett lépések',10,SUB,bold=True).pack(anchor='w',padx=18)
    plan_view=tk.Listbox(pbox,height=5,bg=PANEL2,fg=TEXT,selectbackground=LINE,selectforeground=TEXT,bd=0,highlightthickness=0,font=('Segoe UI',11));plan_view.pack(fill='both',expand=True,padx=18,pady=(5,10));label(pbox,'Jóváhagyás után START, vagy F7 a Roblox ablakban.',10,SUB,wraplength=620,justify='left').pack(anchor='w',padx=18,pady=(0,14))
    # Persistent experience, automatic estimates and manual correction.
    learn_page=pages['learning'];lr=frame(learn_page,BG);lr.pack(fill='x');stat(lr,'Próbák',learn_total);stat(lr,'Siker*',learn_success);stat(lr,'Veszteség*',learn_loss);stat(lr,'Egyéb',learn_unknown)
    lc=card(learn_page,'Folyamatos tanulás');lc.pack(fill='x',pady=(12,8));lcrow=frame(lc);lcrow.pack(fill='x',padx=18);check(lcrow,'Automatikus tanulás kézi visszajelzés nélkül',learning_enabled).pack(anchor='w');check(lcrow,'Veszteség vagy bizonytalan eredmény után folytassa',retry_losses).pack(anchor='w');label(lc,'',11,TEAL,bold=True,textvariable=policy_text,wraplength=620).pack(anchor='w',padx=18,pady=(8,3));label(lc,'',10,SUB,textvariable=learn_detail,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(0,8));label(lc,'',9,SUB,textvariable=learn_path,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(0,12))
    recent=card(learn_page,'Legutóbbi tapasztalatok');recent.pack(fill='both',expand=True);learn_list=tk.Listbox(recent,height=4,bg=PANEL2,fg=TEXT,selectbackground=LINE,selectforeground=TEXT,bd=0,highlightthickness=0,font=('Segoe UI',10));learn_list.pack(fill='both',expand=True,padx=18,pady=(0,8));label(recent,'* A képi eredményjelzés automatikusan megerősít, a haladásjelző alapján becslés készül. A kézi javítás csak opcionális.',9,SUB,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(0,6));br=frame(recent);br.pack(fill='x',padx=18,pady=(0,12));button(br,'Javítás: siker',lambda:confirm_outcome('confirmed_success'),True).pack(side='left');button(br,'Javítás: veszteség',lambda:confirm_outcome('confirmed_loss')).pack(side='left',padx=8);button(br,'Tanulás törlése',lambda:reset_learning()).pack(side='right')
    button(recent,'Kijelölt javítás visszavonása',lambda:confirm_outcome(None)).pack(anchor='w',padx=15)
    learn_list.configure(exportselection=False)
    for key,value in [('F10','confirmed_loss'),('F11','confirmed_success')]:
        learn_list.bind('<'+key+'>',lambda e,v=value:confirm_outcome(v) if can_edit(learn_list.winfo_viewable() and selection.get()=='learning',root.focus_displayof()==learn_list,learn_list.curselection()) else None)
    # Separate neural teaching workspace: no input in observation mode.
    neural_page=pages['neural'];nr=frame(neural_page,BG);nr.pack(fill='x')
    stat(nr,'Valós minták',ai_real);stat(nr,'Tőled tanult',ai_human);stat(nr,'Modellfrissítés',ai_training)
    teach=card(neural_page,'Tanulj tőlem');teach.pack(fill='x',pady=(12,8))
    label(teach,'Horgássz kézzel a Robloxban. Csak a REEL képi adatait és a bal egérgomb állapotát figyeli; nem kattint, nem nyom Entert és nem mozgat.',10,SUB,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(0,8))
    teach_row=frame(teach);teach_row.pack(fill='x',padx=18,pady=(0,7))
    teach_button=button(teach_row,'▶ TANULJ TŐLEM',lambda:request_start('observe'),True);teach_button.pack(side='left')
    button(teach_row,'STOP / F9',lambda:stop('Megfigyelés leállítva.')).pack(side='left',padx=8)
    label(teach,'',10,TEAL,textvariable=observe_info,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(0,12))
    net=card(neural_page,'Modell állapota');net.pack(fill='x',pady=(0,8))
    label(net,'',11,TEAL,bold=True,textvariable=ai_status,wraplength=650).pack(anchor='w',padx=18,pady=(0,4))
    label(net,'',10,SUB,textvariable=ai_detail,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(0,4))
    label(net,'',9,SUB,textvariable=ai_backend,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(0,6))
    label(net,'',9,SUB,textvariable=catalog_status).pack(anchor='w',padx=18,pady=(0,3))
    button(net,'Fogások és eredmények',lambda:show('learning')).pack(anchor='w',padx=18,pady=(0,10))
    ai_advanced=tk.BooleanVar(value=False)
    # Pack the actual disclosure separately; hidden controls retain their original values.
    ai_toggle=check(neural_page,'Haladó AI-beállítások',ai_advanced);ai_toggle.configure(bg=BG,activebackground=BG);ai_toggle.pack(anchor='w',pady=4)
    tuning=card(neural_page,'AI finomhangolás')
    optrow=frame(tuning);optrow.pack(fill='x',padx=14)
    check(optrow,'Neurális rásegítés automatikus horgászatnál',neural_assist).pack(anchor='w')
    check(optrow,'PyTorch / CUDA tanító használata, ha elérhető',gpu_enabled).pack(anchor='w')
    check(optrow,'Mintagyűjtés a horgászat során',collect).pack(anchor='w')
    check(optrow,'Háttértanítás',background).pack(anchor='w')
    nbuttons=frame(tuning);nbuttons.pack(fill='x',padx=18,pady=(8,12))
    train_button=button(nbuttons,'Tanítás most',lambda:force_training());train_button.pack(side='left')
    simulation_button=button(nbuttons,'Szimulációs gyakorlás',lambda:simulate_training());simulation_button.pack(side='left',padx=8)
    button(nbuttons,'Modell visszaállítása',lambda:reset_neural()).pack(side='right')
    button(tuning,'Wiki-adatok frissítése',lambda:start_update('catalog')).pack(anchor='w',padx=18,pady=(0,10))
    def toggle_ai(*_):
        if ai_advanced.get():tuning.pack(fill='x',pady=4)
        else:tuning.pack_forget()
    ai_advanced.trace_add('write',toggle_ai)
    # Internet tactics always remain advice, never executable plans.
    research_page=pages['research'];search_card=card(research_page,'Taktikák a Roblox Fisch játékhoz');search_card.pack(fill='x')
    sr=frame(search_card);sr.pack(fill='x',padx=18,pady=(0,5));label(sr,'Téma:',10,SUB).pack(side='left')
    ttk.Combobox(sr,textvariable=research_topic,values=list(TOPICS),state='readonly',width=30).pack(side='left',padx=8)
    rr=frame(search_card);rr.pack(fill='x',padx=18,pady=(0,5));label(rr,'Bot / hal / hely (opcionális):',9,SUB).pack(side='left')
    research_entry=tk.Entry(rr,textvariable=research_query,bg=PANEL2,fg=TEXT,insertbackground=TEAL,relief='flat');research_entry.pack(side='left',fill='x',expand=True,padx=8,ipady=6)
    rb=frame(search_card);rb.pack(fill='x',padx=18,pady=(0,4))
    search_button=button(rb,'Keresés az interneten',lambda:research_go(),True);search_button.pack(side='left')
    button(rb,'Böngészős keresés',lambda:open_search()).pack(side='left',padx=8)
    opt=frame(search_card);opt.pack(fill='x',padx=14,pady=(0,0))
    check(opt,'Automatikus kutatás 30 percenként',research_auto).pack(anchor='w')
    check(opt,'Magyar összefoglaló helyi Ollamával (opcionális)',research_ai).pack(anchor='w')
    label(search_card,'Csak a keresőszöveg kerül a webre. Találatokból nem indulhat játékparancs.',9,SUB,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(0,9))
    res_card=card(research_page,'Találatok és javaslatok');res_card.pack(fill='both',expand=True,pady=(9,0))
    histrow=frame(res_card);histrow.pack(fill='x',padx=18,pady=(0,4))
    histbox=ttk.Combobox(histrow,textvariable=research_history,values=[],state='readonly',width=35);histbox.pack(side='left',fill='x',expand=True)
    histbox.bind('<<ComboboxSelected>>',lambda _e:show_history())
    label(res_card,'',10,TEAL,textvariable=research_status,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(0,4))
    summary_frame=frame(res_card,PANEL2);summary_frame.pack(fill='both',expand=True,padx=18,pady=(0,5))
    summary_view=tk.Text(summary_frame,height=5,wrap='word',bg=PANEL2,fg=TEXT,relief='flat',bd=0,padx=8,pady=5,font=('Segoe UI',10),state='disabled')
    summary_scroll=ttk.Scrollbar(summary_frame,orient='vertical',command=summary_view.yview);summary_view.configure(yscrollcommand=summary_scroll.set);summary_scroll.pack(side='right',fill='y');summary_view.pack(side='left',fill='both',expand=True)
    source_list=tk.Listbox(res_card,height=3,bg=PANEL2,fg=TEXT,selectbackground=LINE,selectforeground=TEXT,bd=0,highlightthickness=0,font=('Segoe UI',10));source_list.pack(fill='x',padx=18,pady=(0,4))
    source_list.bind('<<ListboxSelect>>',lambda _e:select_source())
    source_row=frame(res_card);source_row.pack(fill='x',padx=18,pady=(0,10))
    open_source_button=button(source_row,'Forrás megnyitása',lambda:open_source());open_source_button.pack(side='left')
    label(source_row,'',9,SUB,textvariable=research_source,wraplength=440,justify='left').pack(side='left',fill='x',expand=True,padx=10)
    outgoing=tk.StringVar()
    label(search_card,'',9,SUB,textvariable=outgoing,wraplength=630,justify='left').pack(anchor='w',padx=14)
    def cancel_search():
        research_auto.set(False);research_service.cancel();search_button.configure(state='normal');research_status.set('Keresés leállítva.')
    def clear_history():
        nonlocal current_report
        from tkinter import messagebox
        if not messagebox.askyesno('Előzmények','Törlöd a korábbi kutatásokat?'):return
        cancel_search();h=research_service.history
        if h.persist and not h.blocked:h.path.unlink(missing_ok=True)
        h.reports.clear();refresh_history();current_report=None;source_list.delete(0,'end');select_source()
        summary_view.configure(state='normal');summary_view.delete('1.0','end');summary_view.configure(state='disabled');research_history.set('')
    button(search_card,'Keresés megszakítása',cancel_search).pack(anchor='w',padx=14)
    from community import Link,RODS
    link=Link();link.allowed_rods=rod_catalog.choices(catalog)
    panel=card(pages['data'],'Közösségi tanulás · választható')
    panel.pack(fill='x',pady=8)
    address=tk.StringVar(value='http://127.0.0.1:8765')
    secret=tk.StringVar()
    rod=tk.StringVar(value=next((v for v in link.allowed_rods if rod_catalog.key(v)==rod_catalog.key(coach.profile)),''))
    share=tk.BooleanVar(value=False)
    receive=tk.BooleanVar(value=False)
    net_state=tk.StringVar(value=link.status)
    label(panel,'Csak megbízható szervert használj. A szerver látja az IP-címedet és a kulcsodhoz rendelt azonosítót. Megosztáskor az új, igazolt fogások eredményét, a bot típusát, a módot és összesített mozgásmintákat küldünk. Korábbi fogásokat nem töltünk fel.',9,SUB,wraplength=560,justify='left').pack(anchor='w',padx=16)
    for title,var in [('Szerver',address),('Hozzáférési kulcs',secret),('Horgászbot a közös modellhez',rod)]:
        label(panel,title,9,SUB).pack(anchor='w',padx=16)
        field=ttk.Combobox(panel,textvariable=var,values=link.allowed_rods,state='readonly') if var is rod else tk.Entry(panel,textvariable=var,show='*' if var is secret else '',bg=PANEL2,fg=TEXT,insertbackground=TEAL)
        field.pack(fill='x',padx=16,pady=3)
        if var is rod:community_rod_box=field
    check(panel,'Megosztom az új fogások összesített adatait',share).pack(anchor='w',padx=14)
    check(panel,'Használom a közös modellt és az automatikus frissítést',receive).pack(anchor='w',padx=14)
    def disconnect(*_):
        link.off()
        net_state.set('Kikapcsolva · csatlakozáshoz alkalmazd a beállításokat.')
    for item in (address,secret,rod,share,receive):item.trace_add('write',disconnect)
    rod_profile.trace_add('write',disconnect)
    def connect():
        if demo or activity!='IDLE' or gate.pending:
            net_state.set('Csak szünetben, a bemutatón kívül érhető el.');return
        try:link.configure(address.get(),secret.get(),rod.get(),coach.profile,share.get(),receive.get())
        except ValueError:link.status='Ellenőrizd a HTTPS-címet, a kulcsot és a bot típusát.'
        net_state.set(link.status)
    def forget():
        share.set(False);receive.set(False);secret.set('');disconnect()
    def rollback():
        link.rollback();net_state.set(link.status)
    buttons=frame(panel);buttons.pack(fill='x',padx=16,pady=5)
    for name,cmd in [('Alkalmazás',connect),('Kapcsolat bontása',forget),('Előző közös modell',rollback)]:
        button(buttons,name,cmd).pack(side='left')
    label(panel,'',10,TEAL,textvariable=net_state,wraplength=550).pack(anchor='w',padx=16,pady=8)
    data=card(pages['data'],'Helyi mentések');data.pack(fill='both',expand=True)
    data_status=tk.StringVar(value='A botprofil numerikus mintákat és modellsúlyokat tartalmaz.')
    label(data,'',10,SUB,textvariable=data_status,wraplength=600).pack(anchor='w',padx=14)
    def profile_copy(load=False):
        nonlocal coach
        from tkinter import filedialog
        if demo or activity!='IDLE' or gate.pending or coach.busy:return
        try:
            if getattr(coach,'writing',None):coach.writing.result()
            if load:
                f=filedialog.askopenfilename(filetypes=[('Profil','*.npz')])
                if not f:return
                import tempfile,shutil
                with tempfile.TemporaryDirectory() as d:
                    probe=Coach(d,coach.profile,persist=False);probe.path.parent.mkdir(parents=True)
                    shutil.copyfile(f,probe.path);probe.load()
                    if probe.blocked:raise ValueError(probe.error)
                    backup(coach.path);coach.path.parent.mkdir(parents=True,exist_ok=True);restore(coach.path,probe.path)
                    coach=Coach(learner.path.parent,coach.profile);coach.async_save=True;refresh_neural()
            else:
                f=filedialog.asksaveasfilename(defaultextension='.npz')
                if not f:return
                coach.save();coach.writing.result();restore(Path(f),coach.path)
            data_status.set('Profilművelet kész.')
        except Exception as e:data_status.set(str(e))
    for title,fn in [('Profil mentése',profile_copy),('Profil visszatöltése',lambda:profile_copy(True)),('Kutatási előzmények törlése',clear_history)]:
        button(data,title,fn).pack(anchor='w',padx=14,pady=4)
    def diagnostic():
        from tkinter import filedialog
        f=filedialog.asksaveasfilename(defaultextension='.json')
        if f:
            try:
                write_json(Path(f),dict(version=VERSION,counts=learner.summary(),samples=coach.real_total,training=coach.trainings,trace=trace.export()))
                data_status.set('Diagnosztika mentve: az utolsó 90 mp képi mérőszámai. Nincs kép vagy fiókadat.')
            except OSError as e:data_status.set('Nem sikerült a mentés: '+str(e))
    button(data,'Névtelen diagnosztika mentése (JSON)',diagnostic).pack(anchor='w',padx=14)
    label(data,'Az utolsó 90 mp felismerési adatai. Csak helyi, kézi mentés; nincs képernyőkép vagy fiókadat.',9,SUB,wraplength=620).pack(anchor='w',padx=14,pady=(4,8))
    # Settings page
    settings=pages['settings'];sbox=card(settings,'Játékvezérlés');controls=frame(sbox);controls.pack(fill='x',padx=18,pady=(0,10));check(controls,'Automatikus horgászat (egér + SHAKE Enter)',enabled).pack(anchor='w',pady=3);check(controls,'Automatikus billentyűvezérlés (WASD és ugrás)',keys_enabled).pack(anchor='w',pady=3);check(controls,'Automatikus bedobás (F8 mód)',autocast).pack(anchor='w',pady=3);sr=frame(controls);sr.pack(fill='x',pady=(5,2));label(sr,'SHAKE mód:',10,SUB).pack(side='left');ttk.Combobox(sr,textvariable=shake_method,values=['UI Navigation (Enter)','Egér (régi mód)'],state='readonly',width=23).pack(side='left',padx=8);label(controls,'Roblox Settings: UI Navigation Toggle = On. Enter csak kék körvonalnál.',9,TEAL,wraplength=650,justify='left').pack(anchor='w',pady=(0,4));rr=frame(controls);rr.pack(fill='x',pady=12);label(rr,'Monitor:',10,SUB).pack(side='left');ttk.Combobox(rr,textvariable=monitor_var,values=['Auto']+list(map(str,range(1,len(monitors)))),width=6,state='readonly').pack(side='left',padx=8);label(rr,'Bedobás (mp):',10,SUB).pack(side='left',padx=(14,4));ttk.Spinbox(rr,from_=.15,to=3.,increment=.05,textvariable=duration,width=7).pack(side='left');wr=frame(controls);wr.pack(fill='x',pady=(0,6));label(wr,'Roblox ablak:',10,SUB).pack(side='left');window_box=ttk.Combobox(wr,textvariable=window_var,values=['Automatikus Roblox-keresés'],state='readonly',width=38);window_box.pack(side='left',fill='x',expand=True,padx=8);button(wr,'Frissítés',lambda:refresh_windows()).pack(side='right');label(controls,'',10,TEAL,textvariable=window_status,wraplength=650,justify='left').pack(anchor='w',pady=(2,6));label(controls,'A Roblox legyen maximalizálva, 16:9 képarányban. Az Auto monitor a Roblox ablakához igazodik. Először teszteld a felismerést egérmozgás nélkül.',10,WARN,wraplength=650,justify='left').pack(anchor='w',pady=(3,10))
    ai=card(settings,'Helyi AI (opcionális)');label(ai,'Ollama modell neve',10,SUB).pack(anchor='w',padx=18);tk.Entry(ai,textvariable=ollama_model,bg=PANEL2,fg=TEXT,insertbackground=TEAL,relief='flat',font=('Segoe UI',11)).pack(fill='x',padx=18,pady=8,ipady=8);label(ai,'Csak a helyi gépen futó Ollama szolgáltatást használja. Az offline értelmezéshez nem kell modell vagy internet.',10,SUB,wraplength=620,justify='left').pack(anchor='w',padx=18,pady=(0,16))
    appearance=card(settings,'Megjelenés és háttér');appearance.pack(fill='x',pady=(0,8))
    check(appearance,'Animált háttér',animation).pack(anchor='w',padx=14)
    check(appearance,'START után háttérbe',hide_after_start).pack(anchor='w',padx=14)
    check(appearance,'Az X gomb háttérbe helyezi az appot',hide_on_close).pack(anchor='w',padx=14,pady=(0,10))
    if demo:label(settings,'Bemutató mód: nincs játékvezérlés.',10,WARN,BG).pack(anchor='w',pady=3)
    update_card=card(settings,'Program- és botadat-frissítések');update_card.pack(fill='x',pady=8)
    check(update_card,'Új programverzió automatikus keresése',update_auto).pack(anchor='w',padx=14)
    auto_check=check(update_card,'Automatikus letöltés, telepítés és újraindítás szünetben',update_install);auto_check.pack(anchor='w',padx=14)
    if not update_target:auto_check.configure(state='disabled')
    label(update_card,'Külön engedélyezhető. 15 mp nyugalmi állapot, mentés, ellenőrzés, újraindítás.' if update_target else 'Automatikus telepítés csak a szabványos, írható Windows vagy Mac telepítésben érhető el.',9,SUB,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=(0,5))
    check(update_card,'Wiki botadatbázis napi frissítése',catalog_auto).pack(anchor='w',padx=14)
    label(update_card,'',10,TEAL,textvariable=update_notice,wraplength=650,justify='left').pack(anchor='w',padx=18,pady=4)
    label(update_card,'Csak a nyilvános GitHub- és wiki-oldalakat kérjük le; a keresés nem küldi el a tanulási mintákat. Béta kiadást is jelez. A csomag SHA-256 ellenőrzésű. Alapból kézi telepítés; a külön engedélyezett automatikus telepítés leállítja és újraindítja a programot. A kiadások nincsenek kereskedelmi kiadói aláírással ellátva.',9,SUB,wraplength=650,justify='left').pack(anchor='w',padx=18)
    ub=frame(update_card);ub.pack(anchor='w',padx=14,pady=6)
    check_update_button=button(ub,'Frissítés keresése',lambda:start_update('check'));check_update_button.pack(side='left')
    download_button=button(ub,'Telepítő letöltése',lambda:start_update('download'));download_button.pack(side='left',padx=6);download_button.configure(state='disabled')
    folder_button=button(ub,'Letöltések mappája',lambda:open_update_folder());folder_button.pack(side='left',padx=6);folder_button.configure(state='disabled')
    advanced=tk.BooleanVar(value=False)
    adv_toggle=check(settings,'Haladó beállítások megjelenítése',advanced);adv_toggle.configure(bg=BG,activebackground=BG);adv_toggle.pack(anchor='w',pady=6)
    tools_card=card(settings,'További eszközök')
    for title,dest in [('Fogások','learning'),('Taktikakereső','research'),('Adatkezelés / közösség','data'),('Napló','logs')]:
        button(tools_card,title,lambda dest=dest:show(dest)).pack(anchor='w',padx=18,pady=3)
    button(tools_card,'Felismerési próba (vezérlés nélkül)',lambda:calibrate()).pack(anchor='w',padx=18,pady=(3,12))
    def toggle_advanced(*_):
        for item in (sbox,ai,tools_card):
            if advanced.get():item.pack(fill='x',pady=6)
            else:item.pack_forget()
    advanced.trace_add('write',toggle_advanced)
    # Logs page
    lbox=card(pages['logs'],'Események');lbox.pack(fill='both',expand=True);log_view=tk.Text(lbox,bg=PANEL2,fg=TEXT,relief='flat',state='disabled',wrap='word',font=('Consolas',10),padx=10,pady=10);log_view.pack(fill='both',expand=True,padx=18,pady=(4,16))
    from pathlib import Path
    diagnostic_path=learner.path.parent/'session.log'
    if not demo:
        try:
            diagnostic_path.parent.mkdir(parents=True,exist_ok=True)
            if diagnostic_path.exists() and diagnostic_path.stat().st_size>1_000_000:
                diagnostic_path.replace(diagnostic_path.with_suffix('.previous.log'))
        except OSError:pass
    log_filter=tk.StringVar()
    tk.Entry(lbox,textvariable=log_filter).pack(fill='x')
    from collections import deque
    recent_logs=deque(maxlen=400)
    def filter_logs(*_):
        log_view.configure(state='normal');log_view.delete('1.0','end')
        for line in recent_logs:
            if log_filter.get().casefold() in line.casefold():log_view.insert('end',line)
        log_view.configure(state='disabled')
    log_filter.trace_add('write',filter_logs)
    def log(message):
        line=time.strftime('%H:%M:%S')+'  '+message+'\n';recent_logs.append(line)
        if not demo:
            try:
                if diagnostic_path.exists() and diagnostic_path.stat().st_size>1000000:diagnostic_path.replace(diagnostic_path.with_suffix('.previous.log'))
                with diagnostic_path.open('a',encoding='utf-8') as f:f.write(time.strftime('%Y-%m-%d %H:%M:%S')+'  '+message+'\n')
            except OSError:pass
        if log_filter.get().casefold() not in line.casefold():return
        log_view.configure(state='normal');log_view.delete('1.0','2.0') if int(log_view.index('end-1c').split('.')[0])>400 else None;log_view.insert('end',time.strftime('%H:%M:%S')+'  '+message+'\n');log_view.see('end');log_view.configure(state='disabled')
    plan_cancel=threading.Event();planning=False;binding=None;event_ids=[]
    prepared=();armed=False;runner=None;io=None;control=None;activity='IDLE';previous={0x75:False,0x76:False,0x77:False,0x78:False,0x79:False,0x7A:False};last_display=0;last_detect='';plan_generation=0;results=queue.Queue();closing=False;gate=StartGate();pending_generation=-1;pending_io=None;window_choices={};detected_windows=[];AUTO_WINDOW="Automatikus Roblox-keresés"
    last_ai_refresh=-1e9;tray_deadline=None;hidden_to_tray=False;current_report=None;history_choices={}
    def research_go(auto=False):
        if research_service.busy:return
        try:
            model_name=ollama_model.get().strip() if research_ai.get() else None
            if research_service.start(research_topic.get(),research_query.get(),model_name):
                research_status.set('Keresés folyamatban…');search_button.configure(state='disabled');log('Taktikakeresés indult: '+research_topic.get())
            elif not auto:research_status.set('Várj legalább 10 másodpercet két keresés között.')
        except Exception as e:research_status.set(str(e))
    def refresh_history():
        nonlocal history_choices
        reports=list(reversed(research_service.history.reports));history_choices={}
        for i,r in enumerate(reports):history_choices[f'{i+1}. {r.at}  |  {r.topic}']=r
        histbox.configure(values=list(history_choices))
    def render_report(report):
        nonlocal current_report
        current_report=report;source_list.delete(0,'end')
        summary_view.configure(state='normal');summary_view.delete('1.0','end')
        label_text='Helyi Ollama összefoglaló (ellenőrizendő):\n' if report.ai else ''
        summary_view.insert('1.0',label_text+report.summary);summary_view.configure(state='disabled')
        from urllib.parse import urlparse
        for i,src in enumerate(report.sources):
            source_list.insert('end',f"[{i+1}] {src['title']}  ·  {urlparse(src['url']).hostname}")
        if report.sources:
            research_status.set(f'{len(report.sources)} forrás · {report.at}'+(' · részleges keresés' if report.notes else ''))
            source_list.selection_set(0);select_source()
        else:research_status.set('Nincs találat – ellenőrizd az internetkapcsolatot.');select_source()
        if report.notes:
            summary_view.configure(state='normal');summary_view.insert('end','\n\nKutatás megjegyzései: '+' '.join(report.notes));summary_view.configure(state='disabled')
        if research_service.history.error:
            summary_view.configure(state='normal');summary_view.insert('end','\n'+research_service.history.error);summary_view.configure(state='disabled')
    def show_history():
        r=history_choices.get(research_history.get())
        if r:render_report(r)
    def select_source():
        ids=source_list.curselection()
        if current_report and ids and ids[0]<len(current_report.sources):
            src=current_report.sources[ids[0]];research_source.set(src.get('snippet','') or src.get('url',''));open_source_button.configure(state='normal')
        else:research_source.set('Válassz egy találatot.');open_source_button.configure(state='disabled')
    def open_source():
        import webbrowser
        ids=source_list.curselection()
        if current_report and ids and ids[0]<len(current_report.sources):
            url=public_url(current_report.sources[ids[0]]['url'])
            if url:webbrowser.open_new_tab(url)
    def open_search():
        import webbrowser
        try:webbrowser.open_new_tab(browser_query(research_topic.get(),research_query.get()))
        except Exception as e:research_status.set(str(e))
    def hide_window():
        nonlocal tray_deadline,hidden_to_tray
        if closing:return
        if tray.ready:
            root.withdraw();hidden_to_tray=True;tray_deadline=None
            log('Fisch AI az értesítési területen. F9 továbbra is leállítja a horgászatot.')
        elif tray.start():
            if tray_deadline is None:tray_deadline=time.monotonic()+3.
        else:
            root.iconify();hidden_to_tray=False
    def restore_window(page=None):
        nonlocal hidden_to_tray,tray_deadline
        tray_deadline=None;hidden_to_tray=False
        # Restoring the app may take focus from Roblox. Stop input first.
        if activity!='IDLE' or gate.pending:stop('Az alkalmazás megnyitva; a játékvezérlés megállt.')
        root.deiconify();root.lift()
        if page:show(page)
    def poll_tray(now):
        nonlocal tray_deadline,hidden_to_tray
        for event in tray.poll():
            if event=='ready' and tray_deadline is not None:hide_window()
            elif event in ('failed','ended'):
                if hidden_to_tray or tray_deadline is not None:
                    tray_deadline=None;hidden_to_tray=False;root.deiconify();root.iconify()
                    log('Értesítési ikon nem elérhető; az alkalmazás a tálcára minimalizálva.')
            elif event=='restore':restore_window()
            elif event=='research':restore_window('research')
            elif event=='stop':stop('Tálca: játékvezérlés leállítva.')
            elif event=='search':research_go()
            elif event=='exit':close();return True
        if tray_deadline is not None and now>=tray_deadline:
            tray_deadline=None;hidden_to_tray=False;root.iconify()
            log('Értesítési ikonra várakozás lejárt; a tálca továbbra is elérhető.')
        return False
    def window_close():
        if hide_on_close.get():hide_window()
        else:close()
    def refresh_neural():
        coach.async_save=True;st=coach.stats();ai_real.set(str(st['real']));ai_human.set(str(st['human']));ai_training.set(str(st['training']))
        ready=' · Rásegítés kész' if st['ready'] else ' · Biztonságos alapvezérlés'
        ai_status.set(st['profile']+'  |  '+st['status']+ready)
        val='' if st['loss'] is None else f" · Validációs veszteség: {st['loss']:.3f}"
        ai_detail.set(f"Még legalább {max(0,160-sum(r[-2]>.5 for r in coach.rows))} valós minta szükséges. Feltétel legalább 3 fogás és mindkét egérállapot. Utánzásra alkalmas: {st['demo']} · Replay: {st['stored']} · Visszautasított/visszaállított: {st['rejected']}"+val)
        observe_info.set(f"Kézi eredmény: {st['human_catches']} siker · {st['human_losses']} veszteség  |  Automatikus: {st['auto_catches']} siker · {st['auto_losses']} veszteség")
        avail='PyTorch környezet telepítve' if gpu_trainer(coach.root) else 'PyTorch nincs telepítve; CPU működik'
        ai_backend.set(st['device']+' · '+avail+(' · '+coach.error if coach.error else ''))
        train_button.configure(state='disabled' if coach.busy else 'normal')
        simulation_button.configure(state='disabled' if coach.busy or activity!='IDLE' else 'normal')
        profile_button.configure(state='disabled' if coach.busy or activity!='IDLE' or gate.pending else 'normal')
        profile_entry.configure(state='disabled' if coach.busy or activity!='IDLE' or gate.pending else 'normal')
    def switch_profile():
        nonlocal coach
        if activity!='IDLE' or gate.pending or coach.busy:return
        name=rod_profile.get().strip()[:70] or 'Alapértelmezett'
        if name.casefold()==coach.profile.casefold():return
        coach.save()
        if getattr(coach,'writing',None):coach.writing.result()
        coach=Coach(learner.path.parent,name,persist=not demo,prefer_gpu=gpu_enabled.get())
        rod_profile.set(coach.profile);active_profile.set(coach.profile)
        match=next((v for v in link.allowed_rods if rod_catalog.key(v)==rod_catalog.key(coach.profile)),None)
        if match:rod.set(match)
        if not demo:
            try:profile_file.parent.mkdir(parents=True,exist_ok=True);profile_file.write_text(coach.profile,encoding='utf-8')
            except OSError as e:log('Profilmentés: '+str(e))
        log('Neurális profil: '+coach.profile);refresh_neural()
    def profile_ready():
        desired=rod_profile.get().strip()[:70] or 'Alapértelmezett'
        if desired.casefold()!=coach.profile.casefold():switch_profile()
        if desired.casefold()!=coach.profile.casefold():
            description.set('A botprofil még nem tölthető be. Várd meg a tanítást, majd próbáld újra.')
            return False
        return True
    def force_training():
        if not coach.request_training(force=True):coach.status='Több jó minőségű minta szükséges (vagy már fut a tanítás).'
        refresh_neural()
    def simulate_training():
        if activity!='IDLE' or coach.busy:return
        n=coach.add_simulation();coach.request_training(force=True);refresh_neural();log(f'Szimulációs gyakorlás: {n} mesterséges minta. A rásegítéshez valós ellenőrzés szükséges.')
    def reset_neural():
        nonlocal coach
        from tkinter import messagebox
        if activity!='IDLE' or gate.pending or coach.busy:return
        if not messagebox.askyesno('Neurális modell visszaállítása','Új modell és üres replay indul ehhez a botprofilhoz? A régiről biztonsági másolat marad.'):return
        try:
            if getattr(coach,'writing',None):coach.writing.result()
            if coach.persist and coach.path.exists():coach.path.replace(coach.path.with_name(coach.path.stem+'.backup-'+str(time.time_ns())+'.npz'))
            coach=Coach(learner.path.parent,coach.profile,persist=not demo,prefer_gpu=gpu_enabled.get())
            refresh_neural();log('Neurális profil visszaállítva.')
        except OSError as e:log('A modell nem lett visszaállítva: '+str(e))
    def refresh_learning():
        summary=learner.summary();learn_total.set(str(summary['total']));learn_success.set(str(summary['success']));learn_loss.set(str(summary['loss']));learn_unknown.set(str(summary['uncertain']))
        learn_list.delete(0,'end');event_ids.clear()
        for e in reversed(learner.state['recent'][-25:]):
            event_ids.append(e['id']);learn_list.insert('end',f"{e.get('profile','')} {e['at']} {OUTCOME_LABELS[e['outcome']]} · {e['context']} · {e['policy']} · sávban: {e['metrics'].get('inside_ratio',0):.0%}")
        last=learner.state['recent'][-1] if learner.state['recent'] else None
        if last:
            learn_detail.set(f"Legutóbbi: {OUTCOME_LABELS[last['outcome']]} · Haladás: {last['metrics'].get('progress_max',0):.0%} · Mérési minőség: {last['metrics'].get('tracking_ratio',0):.0%}");policy_text.set(f"Következő javasolt stratégia: {learner.select(last['context']).name}")
        else:learn_detail.set('Még nincs tanulási tapasztalat.');policy_text.set('Kezdeti stratégia: Kiegyensúlyozott')
        learn_path.set(learner.error or ('Bemutató mód: a tanulás nincs eltárolva.' if demo else 'Mentési hely: '+str(learner.path)))
    def learning_event(event):
        log('Tanulás: '+OUTCOME_LABELS[event['outcome']]+' / '+event['policy']);refresh_learning()
        if learner.error:log(learner.error)
    def confirm_outcome(outcome):
        if activity!='IDLE':learn_detail.set('Előbb fejezd be vagy állítsd le a horgászatot.');return
        if demo:learn_detail.set('Bemutató módban nincs valós tapasztalat.');return
        try:
            ids=learn_list.curselection()
            if not ids:raise ValueError('Jelölj ki egy eseményt.')
            learner.enabled=bool(learning_enabled.get());event=learner.correct(event_ids[ids[0]],outcome,coach)
            log('Kézi visszajelzés: '+OUTCOME_LABELS[event['outcome']]);refresh_learning();learn_list.selection_set(ids[0]);refresh_neural()
        except Exception as e:learn_detail.set(str(e))
    def reset_learning():
        from tkinter import messagebox
        if activity!='IDLE':learn_detail.set('Előbb állítsd le a futást.');return
        if messagebox.askyesno('Tanulás alaphelyzetbe','Törlöd a felület aktív tanulási előzményeit? A korábbi fájl biztonsági másolatként megmarad.'):
            try:learner.reset();refresh_learning();log('Tanulás visszaállítva.')
            except Exception as e:learn_detail.set(str(e))
    def make_controller(io,hold,auto=True):
        learner.enabled=bool(learning_enabled.get()) and not demo and io.enabled
        return Controller(io,hold,auto,learner if io.enabled and not demo else None,retry_losses.get(),learning_event,on_status=log,coach=coach if learner.enabled else None,shake_method="nav" if shake_method.get()=="UI Navigation (Enter)" else "mouse")
    class DemoIO:
        def __init__(self,*_):self.held=set();self.enabled=False
        def focused(self,check_monitor=True):return True
        def activate(self):return True
        def focus_reason(self):return "Bemutató mód."
        target=None
        def key_down(self,k):self.held.add(k)
        def key_up(self,k):self.held.discard(k)
        def release_all(self):self.held.clear()
        def release(self):pass
        def press(self):pass
        def move(self,*_):pass
        def click(self,*_):pass
        def tap_navigation_toggle(self):return False
        def tap_enter(self):return False
    def refresh_windows(quiet=False):
        nonlocal window_choices,detected_windows
        if demo:
            window_status.set('Bemutató mód: nincs valós játékablak.');return []
        try:
            detected_windows=resolver.enumerate();verified=[w for w in detected_windows if is_player(w)]
            previous_choice=window_var.get();window_choices={w.display:w.hwnd for w in verified}
            window_box.configure(values=[AUTO_WINDOW]+list(window_choices))
            if previous_choice!=AUTO_WINDOW and previous_choice not in window_choices:window_var.set(AUTO_WINDOW)
            if verified:
                current=choose_window(verified,resolver.foreground(),window_choices.get(window_var.get()))
                window_status.set(f'Roblox megtalálva: {current.title or current.exe} · {len(verified)} ablak')
                if not quiet:log('Roblox-keresés: '+', '.join(w.display for w in verified))
            else:
                window_status.set('Nem található ellenőrzött Roblox-ablak. Indítsd el a játékot, majd frissíts.')
                if not quiet:
                    log('Roblox-keresés: nincs ellenőrzött kliens.')
                    running=sorted({name for name in resolver.process_names.values() if 'roblox' in basename(name) or basename(name)=='windows10universal.exe'})
                    if running:log('A rendszerben látható Roblox-folyamatok: '+', '.join(running))
                    for w in detected_windows:log(f'Nem elfogadott ablak: {w.title or "névtelen"} · {basename(w.exe) or "ismeretlen folyamat"} · {w.cls or "ismeretlen osztály"}')
            return detected_windows
        except Exception as e:
            window_status.set('Ablakkeresési hiba: '+str(e));log('Ablakkeresési hiba: '+str(e));return []
    def create_io(preferred=None,for_countdown=False,observe=False):
        hold=float(duration.get())
        if not .15<=hold<=3:raise ValueError('Bedobás 0,15–3 mp között lehet.')
        if demo:return DemoIO(),hold
        if mac:resolver.permissions(not observe and (enabled.get() or keys_enabled.get()),True)
        selection=window_var.get();selected=preferred.hwnd if preferred is not None else window_choices.get(selection)
        candidates=refresh_windows(quiet=False)
        if selection!=AUTO_WINDOW and selected is None:raise ValueError('A kijelölt ablak már nem elérhető. Frissíts a Beállításokban.')
        target=choose_window(candidates,resolver.foreground(),selected)
        if not target:
            if selected is not None:raise ValueError('A kiválasztott Roblox-ablak bezárult. Kattints a Roblox keresése gombra.')
            raise ValueError('Nem található ellenőrzött Roblox kliens. Lépj be a játékba, majd kattints a Roblox keresése gombra. A Naplóban látható a felismerés eredménye.')
        if preferred is not None and target.pid!=preferred.pid:raise ValueError('A Roblox ablak időközben megváltozott. Indítsd újra a keresést.')
        auto=choose_monitor(target.rect,monitors)
        configured=monitor_var.get()
        if configured=='Auto':idx=auto if auto is not None else (1 if for_countdown else None)
        else:idx=int(configured)
        if idx is None or idx<1 or idx>=len(monitors):raise ValueError('Nem azonosítható a Roblox monitora. Maximalizáld a játékot és próbáld újra Auto monitorral.')
        if not for_countdown and auto is not None and configured!='Auto' and idx!=auto:raise ValueError(f'A Roblox a(z) {auto}. monitoron van. Állítsd a monitort Auto-ra vagy {auto}-ra.')
        window_status.set(f'Roblox: {target.title or target.exe} · {idx}. monitor ({"Auto" if configured=="Auto" else "kézi"})')
        log(f'Célablak: {target.display}; monitor {idx}; folyamat PID {target.pid}')
        return WindowsInput(monitors[idx],False if observe else enabled.get(),False if observe else keys_enabled.get(),resolver,target),hold
    def stop(message='Szünet.'):
        nonlocal activity,armed,pending_io,plan_generation,prepared
        old=activity;activity='IDLE';armed=False;pending_io=None;plan_generation+=1;prepared=()
        watch.generation+=1;watch.block=not demo;gate.cancel()
        camera.set(None)
        coach.generation+=1;plan_cancel.set()
        errors=shutdown(io,gate,control if old in ('OBSERVE','FISH') else None,coach.save if old!='IDLE' else None)
        watch.io=None;research_service.cancel();research_auto.set(False);search_button.configure(state='normal')
        live_mode.set('Szünet')
        if old=='PROMPT' and runner and runner.active:
            try:runner.cancel(message)
            except Exception:errors.append('terv')
        if errors:message+=' Mentési vagy takarítási hiba: '+', '.join(errors)
        detect.set('–');confidence.set('–');cycles.set('0');status.set('Szünet');description.set(message);plan_state.set(message);prog['value']=0;update_start_buttons();log(message)
    def clear_plan():
        nonlocal prepared,armed,plan_generation,pending_io
        if gate.kind=='prompt':gate.cancel();pending_io=None;status.set('Szünet');description.set('Prompt törölve.');update_start_buttons()
        plan_generation+=1;prepared=();armed=False;plan_view.delete(0,'end');plan_state.set('Adj meg egy utasítást.');prompt.delete('1.0','end');update_start_buttons()
    def invalidate_prompt(_event=None):
        nonlocal prepared,armed,plan_generation,pending_io
        if prompt.edit_modified():
            if gate.kind=='prompt':gate.cancel();pending_io=None;status.set('Szünet');description.set('A prompt módosult.');update_start_buttons()
            prompt.edit_modified(False);prepared=();armed=False;plan_generation+=1;plan_view.delete(0,'end');plan_state.set('Utasítás módosítva — készíts új tervet.');update_start_buttons()
    prompt.edit_modified(False);prompt.bind('<<Modified>>',invalidate_prompt)
    def prepare_plan():
        nonlocal prepared,armed,plan_generation,planning,plan_cancel
        if planning:plan_state.set('Már fut tervezés.');return
        if gate.pending or activity!='IDLE':plan_state.set('Előbb állítsd le az aktív vagy függő indítást.');return
        plan_generation+=1;token=plan_generation;prepared=();armed=False;plan_view.delete(0,'end');update_start_buttons();q=prompt.get('1.0','end').strip()
        if not q:plan_state.set('Írj be egy utasítást.');return
        if len(q)>1500:plan_state.set('Az utasítás maximum 1500 karakter lehet.');return
        if engine.get()=='offline':
            try:render_plan(parse_prompt(q))
            except Exception as e:plan_state.set(str(e));log('Prompt elutasítva: '+str(e))
        else:
            planning=True;plan_cancel=threading.Event();cancel=plan_cancel
            name=ollama_model.get().strip();plan_state.set('A helyi AI tervet készít…')
            def worker():
                try:results.put((token,ollama_plan(q,name,cancel),None))
                except Exception as e:results.put((token,None,e))
            threading.Thread(target=worker,daemon=True).start()
    def approval(target):
        return (prepared,window_var.get(),monitor_var.get(),enabled.get(),keys_enabled.get(),shake_method.get(),duration.get(),getattr(target,'hwnd',0),getattr(target,'pid',0))
    def render_plan(plan):
        nonlocal prepared,armed,binding
        prepared=plan;armed=False;plan_view.delete(0,'end');update_start_buttons()
        for i,a in enumerate(plan,1):plan_view.insert('end',f'  {i}.  {a.label()}')
        try:target=create_io(for_countdown=True)[0].target
        except Exception as e:plan_state.set(str(e));prepared=();return
        binding=approval(target)
        plan_view.insert('end',f'Cél: Roblox {binding[-2]} / PID {binding[-1]} · Egér és SHAKE: {enabled.get()} · Mozgás: {keys_enabled.get()}')
        plan_view.insert('end','Legfeljebb 60 mp mozgás és várakozás, halanként 120 mp.')
        plan_state.set('Ellenőrizd a lépéseket, majd hagyd jóvá.');log(f'{len(plan)} promptlépés elkészült.')
    def arm():
        nonlocal armed
        if gate.pending:plan_state.set('Már van függő indítás. Előbb állítsd le.');return
        if not prepared:plan_state.set('Előbb készíts egy tervet.');return
        if activity!='IDLE':plan_state.set('Előbb állítsd le az aktív futást.');return
        if not demo and any(a.kind in ('move','jump') for a in prepared) and not keys_enabled.get():plan_state.set('Engedélyezd a billentyűvezérlést a Beállítások fülön.');return
        if not demo and any(a.kind=='fish' for a in prepared) and not enabled.get():plan_state.set('Engedélyezd az egérvezérlést a Beállítások fülön.');return
        try:preview_target=create_io(for_countdown=True)[0].target
        except Exception as e:plan_state.set(str(e));return
        if approval(preview_target)!=binding:plan_state.set('Megváltozott a cél vagy az engedély. Készíts új tervet.');return
        armed=True;plan_state.set('Jóváhagyva. Kattints a START gombra vagy használd az F7-et.');log('Terv jóváhagyva.');update_start_buttons()
    def approval_changed(*_):
        nonlocal armed,pending_io
        if gate.kind=='prompt':gate.cancel();pending_io=None
        if armed:armed=False;plan_state.set('A beállítás megváltozott. Ellenőrizd újra a tervet.');update_start_buttons()
    for setting in (window_var,monitor_var,enabled,keys_enabled,shake_method,duration):setting.trace_add('write',approval_changed)
    def new_trace(mode):
        # Only a standardized public catalog name, never a custom profile name.
        name=next((v for v in rod_catalog.choices(catalog) if rod_catalog.key(v)==rod_catalog.key(coach.profile)),None)
        trace.begin(mode,name)
    def start_prompt(target=None):
        nonlocal activity,io,runner,armed,pending_io
        if activity=='PROMPT':stop('Prompt megszakítva.');return
        if activity!='IDLE' or not armed:return
        gate.cancel();pending_io=None;update_start_buttons()
        if not demo and (any(a.kind in ('move','jump') for a in prepared) and not keys_enabled.get() or any(a.kind=='fish' for a in prepared) and not enabled.get()):stop('Vezérlési engedély hiányzik.');return
        version=watch.generation
        io,hold=create_io(preferred=target)
        watch.io=io
        if not demo and (watch.block or version!=watch.generation):stop("Indítás megszakítva.");return
        if not io.focused():watch.io=None;status.set('Szünet');description.set(io.focus_reason());return
        if approval(io.target)!=binding:stop('Megváltozott a cél vagy a terv. Új jóváhagyás szükséges.');return
        armed=False;runner=PromptRunner(io,lambda:make_controller(io,hold,True),log);activity='PROMPT';new_trace(activity);runner.start(prepared,time.monotonic());status.set('Prompt fut');description.set('A jóváhagyott lépések végrehajtása.');plan_state.set('Prompt fut...');update_start_buttons();hide_window() if hide_after_start.get() and not demo else None
    def start_fishing(target=None):
        nonlocal activity,io,control,armed,pending_io
        gate.cancel();pending_io=None;update_start_buttons()
        if activity!='IDLE':stop('F8 — szünet.');return
        if not profile_ready():return
        version=watch.generation
        io,hold=create_io(preferred=target)
        watch.io=io
        if not demo and (watch.block or version!=watch.generation):stop("Indítás megszakítva.");return
        if not io.focused():watch.io=None;status.set('Szünet');description.set(io.focus_reason());return
        armed=False;control=make_controller(io,hold,autocast.get());activity='FISH';new_trace(activity);status.set('Horgászat' if enabled.get() and not demo else 'Felismerési teszt');description.set('Figyeli a SHAKE és REEL állapotokat.');log('Horgászati mód elindítva.');update_start_buttons();hide_window() if hide_after_start.get() and not demo else None
    def start_observing(target=None):
        nonlocal activity,io,control,armed,pending_io
        if activity=='OBSERVE':stop('F6 — megfigyelés vége.');return
        if activity!='IDLE':return
        gate.cancel();pending_io=None
        if not profile_ready():return
        if demo:status.set('Bemutató mód');description.set('Megfigyeléshez valódi Roblox ablak kell.');update_start_buttons();return
        version=watch.generation
        io,hold=create_io(preferred=target,observe=True)
        watch.io=io
        if not demo and (watch.block or version!=watch.generation):stop("Indítás megszakítva.");return
        if not io.focused():watch.io=None;status.set('Szünet');description.set(io.focus_reason());update_start_buttons();return
        learner.enabled=learning_enabled.get();armed=False;control=Controller(io,hold,auto_cast=False,learner=learner,on_status=log,coach=coach,observe_only=True);activity='OBSERVE';new_trace(activity)
        status.set('Tanulok tőled');description.set('Horgássz kézzel. A program nem küld egér- vagy billentyűparancsokat. F9: leállítás.')
        log('Megfigyelés indult: '+coach.profile+'; kizárólag képi adatok és bal egérgomb.');update_start_buttons();refresh_neural();hide_window() if hide_after_start.get() and not demo else None
    def update_start_buttons():
        free=activity=='IDLE' and not gate.pending
        start_button.configure(state='normal' if free else 'disabled')
        observe_button.configure(state='normal' if free else 'disabled');teach_button.configure(state='normal' if free else 'disabled')
        prompt_start_button.configure(state='normal' if free and armed else 'disabled')
    def request_start(kind):
        nonlocal pending_io,pending_generation
        pending_generation=watch.generation if not gate.pending else pending_generation
        if activity!='IDLE' or gate.pending or (not demo and watch.block):return
        if kind=='prompt' and not armed:plan_state.set('Előbb készíts és hagyj jóvá egy tervet.');return
        if kind in ('fish','observe') and not profile_ready():return
        try:pending_io,_=create_io(for_countdown=True,observe=kind=='observe')
        except Exception as e:stop(str(e));return
        if gate.arm(kind,time.monotonic()):
            status.set('Indítás 5 mp múlva');description.set('A program megpróbálja előtérbe hozni a Robloxot. F9 vagy STOP megszakítja.');log('START: időzített indítás.');update_start_buttons();root.update_idletasks()
            try:activated=pending_io.activate()
            except Exception as e:activated=False;log('Fókuszváltási hiba: '+str(e))
            if not activated:description.set('A Roblox megtalálva. Ha nem került előtérbe, válts át rá az alkalmazásváltóval.');log('Automatikus fókuszváltás nem sikerült; kézi átváltás szükséges.')
            if kind=='prompt':plan_state.set('Indításra vár. Válts át a Robloxra.')
    def poll_start(now):
        nonlocal pending_io
        if not gate.pending:return
        if pending_generation!=watch.generation:stop("Indítás megszakítva.");return
        if not demo and pending_io and not resolver.still_same(pending_io.target):stop('A kiválasztott Roblox-ablak bezárult.');return
        focused=bool(pending_io and pending_io.focused(check_monitor=False)) if now>=gate.earliest else False
        result=gate.poll(now,focused)
        if result.state=='COUNTDOWN':status.set(f'Indítás {result.seconds} mp múlva')
        elif result.state=='WAIT_FOCUS':status.set('Várakozás a Robloxra');description.set(f'Válts át a Roblox ablakba ({result.seconds} mp maradt).')
        elif result.state=='TIMEOUT':stop('Nem aktiváltad időben a Roblox ablakot. Nyomd meg újra a START gombot.')
        elif result.state=='READY':
            target=pending_io.target if pending_io else None;pending_io=None
            if result.kind=='prompt':
                if armed:start_prompt(target)
                else:stop('A prompt már nincs jóváhagyva.')
            elif result.kind=='observe':start_observing(target)
            else:start_fishing(target)
    last_result_scan=-1e9
    def vision():
        nonlocal last_result_scan
        if demo:
            from vision import Detection,Reel
            t=time.monotonic();io.stamp=t;io.sampled_action=None;return Detection('REEL',reel=Reel(250,360,310,295,(t%6)/6,.9),confidence=.9)
        c=control if activity in ('FISH','OBSERVE') else runner.controller
        io.recover_frames=bool(activity=='FISH' and c and c.phase=='REEL' and io.enabled)
        camera.set(io,bool(c and c.phase=='REEL'),activity=='OBSERVE')
        packet=camera.take()
        if packet is None:
            now=time.monotonic()
            if io.stamp is None:io.stamp=now
            elif io.recover_frames and now-io.stamp>.35 and not getattr(io,'frame_gap_active',False):
                c._control_gap(now);io.frame_gap_active=True;log('REEL: képkésés, a lenyomást elengedtem; friss képre várok.')
            return None
        if isinstance(packet,Exception):raise packet
        stamp,view,d,action=packet
        if io.view()!=view or not io.focused():raise ValueError('Megváltozott ablak vagy fókusz.')
        if time.monotonic()-stamp>.35:
            if io.recover_frames:
                if not getattr(io,'frame_gap_active',False):
                    c._control_gap(time.monotonic());io.frame_gap_active=True;log('REEL: képkésés, a lenyomást elengedtem; friss képre várok.')
                return None
            raise ValueError('Elavult kép.')
        if getattr(io,'frame_gap_active',False):
            io.frame_gap_active=False;log('REEL: friss kép érkezett; a követés folytatódik.')
        io.stamp=stamp;io.frame=view;io.sampled_action=action
        trace.add(stamp,d,c.phase if c else 'READY')
        return d
    def demo_handler(event):
        if event.keysym=='F6':start_observing()
        elif event.keysym=='F7':start_prompt()
        elif event.keysym=='F8':start_fishing()
        elif event.keysym=='F9':stop('Vészleállítás.')
    if demo:
        for k in ('F6','F7','F8','F9'):root.bind('<'+k+'>',demo_handler)
    def preferences():
        return dict(animation=animation.get(),hide=hide_after_start.get(),x=hide_on_close.get(),update_auto=update_auto.get(),catalog_auto=catalog_auto.get(),update_install=update_install.get(),last_auto_attempt=last_auto_attempt)

    def auto_setting_changed(*_):
        nonlocal last_auto_attempt,auto_deadline,staged,downloaded,release
        if update_install.get():
            last_auto_attempt='';auto_deadline=0.;update_auto.set(True);update_next['check']=0.
        elif staged:
            import shutil
            threading.Thread(target=shutil.rmtree,args=(staged.parent,),kwargs={'ignore_errors':True},daemon=True).start();staged=None
        auto_idle.ready(time.monotonic(),False)
        if not demo:
            try:write_json(prefs,preferences())
            except OSError as e:log('Frissítési beállítás mentése: '+str(e))
    update_install.trace_add('write',auto_setting_changed)

    def start_update(kind):
        nonlocal release,downloaded
        if demo:
            update_notice.set('Bemutató mód · nincs hálózati kérés.');return
        if kind in update_busy:return
        if kind in ('check','download') and ('stage' in update_busy or staged):
            update_notice.set('Frissítés előkészítve; az ütemezett telepítés a kapcsolóval megszakítható.');return
        if kind=='download' and (not release or activity!='IDLE' or gate.pending):
            update_notice.set('A letöltést szünetben indítsd, elérhető kiadás esetén.');return
        if kind=='check' and 'download' in update_busy or kind=='download' and 'check' in update_busy:return
        update_busy.add(kind)
        if kind in ('check','catalog'):
            update_next[kind]=time.monotonic()+(updater.CHECK_INTERVAL if kind=='check' else 86400)
        if kind=='catalog':catalog_status.set('Wiki-adatok ellenőrzése…')
        elif kind=='check':update_notice.set('GitHub-kiadások ellenőrzése…')
        else:
            update_cancel.clear();downloaded=None;folder_button.configure(state='disabled')
            update_notice.set('Ellenőrzött telepítő letöltése…')
            download_button.configure(state='disabled')
        selected_release=release
        automatic=bool(update_install.get() and update_auto.get() and update_target)
        def job():
            try:
                if kind=='catalog':value=rod_catalog.refresh(catalog_cache)
                elif kind=='check':value=updater.check(automatic=automatic)
                else:
                    last=[-1]
                    def progress(n,total):
                        pct=int(100*n/total)
                        if pct!=last[0]:last[0]=pct;update_queue.put(('progress',pct,None))
                    value=updater.download(selected_release,updates_dir,cancel=update_cancel,progress=progress)
                update_queue.put((kind,value,None))
            except Exception as e:update_queue.put((kind,None,str(e)[:180]))
        threading.Thread(target=job,daemon=True).start()

    def open_update_folder():
        if not downloaded or not downloaded.is_file() or activity!='IDLE':return
        try:
            if sys.platform=='win32':os.startfile(str(updates_dir))
            elif sys.platform=='darwin':
                import subprocess;subprocess.Popen(['open',str(updates_dir)])
        except OSError as e:update_notice.set('Mappa megnyitása sikertelen: '+str(e))

    def idle_for_update():
        writing=getattr(coach,'writing',None)
        return (activity=='IDLE' and not gate.pending and not armed and not planning and not coach.busy
                and (not writing or writing.done()) and not research_service.busy and not link.busy and not link.pending
                and not closing and not watch.block and watch.events.empty())

    def stage_automatic():
        update_busy.add('stage');selected=release;package=downloaded
        update_notice.set('Automatikus telepítés előkészítése…')
        def job():
            try:update_queue.put(('stage',auto_update.stage_update(selected,package,learner.path.parent,update_target),None))
            except Exception as e:update_queue.put(('stage',None,str(e)[:180]))
        threading.Thread(target=job,daemon=True).start()

    def apply_automatic():
        nonlocal last_auto_attempt,staged,auto_deadline
        if not idle_for_update() or not staged or not update_install.get() or not update_auto.get():return False
        try:
            # Flush both learners and prefs before handing off. Abort rather than lose data.
            if learner.blocked or coach.blocked or not learner.save():raise IOError('A tanulási adatok mentése nem sikerült.')
            if getattr(coach,'writing',None):coach.writing.result(timeout=10)
            coach.async_save=False
            try:coach.save()
            finally:coach.async_save=True
            if coach.error:raise IOError(coach.error)
            last_auto_attempt=release.tag;write_json(prefs,preferences())
            auto_update.launch(staged)
        except Exception as e:
            log('Automatikus telepítés elmaradt: '+str(e));update_notice.set('Telepítési hiba · '+str(e)[:120]);auto_deadline=time.monotonic()+3600
            return False
        log('Automatikus telepítő elindítva: '+release.tag);close();return True

    def poll_updates(now):
        nonlocal catalog,release,downloaded,staged,auto_deadline,cleanup_next
        while True:
            try:kind,value,error=update_queue.get_nowait()
            except queue.Empty:break
            if kind=='progress':
                update_notice.set(f'Telepítő letöltése: {value}%');continue
            update_busy.discard(kind)
            if error:
                if kind=='catalog':catalog_status.set(f'Wiki nem elérhető · a {len(catalog["rods"])} helyi bot megmaradt.')
                else:update_notice.set('Frissítési hiba · '+error)
                if kind in ('download','stage'):auto_deadline=now+3600
                log('Frissítés: '+kind+' · '+error)
            elif kind=='catalog':
                catalog=value;known=rod_catalog.choices(catalog)
                link.allowed_rods=known;profile_entry.configure(values=known);community_rod_box.configure(values=known)
                catalog_status.set(f'{len(catalog["rods"])} bot · wiki-adatok: {catalog["updated"]}')
                rod_info.set(rod_catalog.describe(catalog,rod_profile.get()));log(catalog_status.get())
            elif kind=='check':
                if value!=release:
                    # A different verified release invalidates the previously prepared package.
                    if staged:
                        import shutil;shutil.rmtree(staged.parent,ignore_errors=True)
                    staged=None;downloaded=None;folder_button.configure(state='disabled');auto_idle.ready(now,False)
                release=value
                update_notice.set(f'Új kiadás: {value.tag} · {value.size//1048576} MB' if value else f'v{VERSION} · Nincs újabb megfelelő kiadás.')
                log(update_notice.get())
            elif kind=='download':
                downloaded=value;folder_button.configure(state='normal')
                update_notice.set(f'Letöltve és ellenőrizve: {value.name}. Automatikus telepítés szünetben.' if update_install.get() and update_auto.get() else f'Letöltve és ellenőrizve: {value.name}. Lépj ki, majd telepítsd a Letöltések mappájából.')
                log(update_notice.get());auto_idle.ready(now,False)
            elif kind=='stage':
                if update_install.get() and update_auto.get():
                    staged=value;auto_idle.ready(now,False);update_notice.set('Telepítés előkészítve · 15 mp szünet után újraindul.')
                else:
                    import shutil;shutil.rmtree(value.parent,ignore_errors=True)
            download_button.configure(state='normal' if release and 'download' not in update_busy else 'disabled')
        if not demo and activity=='IDLE' and not gate.pending:
            if update_auto.get() and now>=update_next['check'] and not staged and 'stage' not in update_busy:start_update('check')
            if catalog_auto.get() and now>=update_next['catalog']:start_update('catalog')
        if not demo and now>=cleanup_next:
            cleanup_next=now+600;threading.Thread(target=auto_update.cleanup_finished,args=(learner.path.parent,),daemon=True).start()
        automatic=bool(not demo and update_target and update_install.get() and update_auto.get() and release and auto_update.eligible(release) and release.tag!=last_auto_attempt and now>=auto_deadline)
        available=automatic and idle_for_update() and not update_busy
        if auto_idle.ready(now,available):
            if staged:return apply_automatic()
            if downloaded and downloaded.is_file():stage_automatic()
            else:start_update('download')
            auto_idle.ready(now,False)
        return False

    def tick():
        nonlocal last_display,last_detect,activity,last_ai_refresh,planning
        try:
            now_tick=time.monotonic()
            if poll_updates(now_tick):return
            if instance is not None and instance.poll():restore_window()
            if poll_tray(now_tick):return
            report=research_service.poll()
            if report is not None:
                refresh_history();render_report(report);search_button.configure(state='normal')
                log(f'Taktikakeresés befejeződött: {len(report.sources)} forrás.')
            if research_auto.get() and research_service.due(now_tick):research_go(auto=True)
            while True:
                try:token,plan,error=results.get_nowait()
                except queue.Empty:break
                planning=False
                if token==plan_generation:
                    if error:plan_state.set('Ollama hiba: '+str(error));log('Ollama hiba: '+str(error))
                    else:render_plan(plan)
            while not watch.events.empty():
                gen,key=watch.events.get_nowait()
                if gen!=watch.generation:continue
                if isinstance(key,str):stop(key);break
                if gate.pending or watch.block:continue
                if key==117:start_observing()
                elif key==119:start_fishing()
                elif key==118:start_prompt()
            if gate.pending and not watch.block:poll_start(time.monotonic())
            now_ai=time.monotonic();coach.assist_enabled=bool(neural_assist.get());coach.prefer_gpu=bool(gpu_enabled.get())
            if getattr(coach,'writing',None) and coach.writing.done() and coach.writing.exception():
                coach.error='A háttérmentés meghiúsult.';coach.writing=None;log(coach.error)
            if coach.poll():log('Neurális tanulás: '+coach.status+' · '+coach.last_device)
            coach.collect=collect.get()
            coach.community=link
            link.poll(coach.profile)
            if link.config and net_state.get()!=link.status:net_state.set(link.status)
            if background.get() and (activity=='OBSERVE' or (activity in ('FISH','PROMPT') and learning_enabled.get())):
                coach.request_training(now_ai)
            if now_ai-last_ai_refresh>.6:
                from research import query_for,AUTO_INTERVAL
                remaining=max(0,int(research_service.last_start+AUTO_INTERVAL-now_ai))
                outgoing.set('DuckDuckGo + Fisch Wiki · '+query_for(research_topic.get(),research_query.get())+(' · következő keresés '+str(remaining)+' mp múlva' if research_auto.get() else ' · kézi keresés'))
                live_mode.set({'IDLE':'Szünet','FISH':'Aktív vezérlés' if io and io.enabled else 'Felismerési próba','PROMPT':'Jóváhagyott terv','OBSERVE':'Megfigyelés'}[activity] if not gate.pending else status.get())
                if tray.ready and tray.icon:tray.icon.title='Fisch AI · '+live_mode.get()
                refresh_neural();last_ai_refresh=now_ai
            if activity!='IDLE':
                if not io.focused():stop(io.focus_reason());root.after(16,tick);return
                now=time.monotonic();d=None
                if activity=='FISH':
                    d=vision()
                    if d is not None and io.enabled:control.tick(d,io.stamp)
                    if control.phase=='PAUSED':stop(control.reason);root.after(16,tick);return
                    cycles.set(str(control.completed));policy_text.set('Aktuális stratégia: '+control.policy.name) if control.phase=='REEL' else None
                elif activity=='OBSERVE':
                    d=vision()
                    if d is not None:control.tick(d,io.stamp,observed_action=io.sampled_action)
                    if control.phase=='PAUSED':stop(control.reason);root.after(16,tick);return
                    cycles.set(str(control.completed))
                    if control.phase=='REEL':description.set('Kézi horgászat: tanul a mozdulataidból. Egérvezérlés kikapcsolva.')
                    else:description.set('Horgássz kézzel. A megfigyelés a következő horgászcsíkra vár.')
                else:
                    if runner.needs_vision:d=vision()
                    if demo and runner.needs_vision:
                        # Complete mock fishing step without issuing any game input.
                        if runner.controller.completed==0:runner.controller.completed=runner.action.count
                    runner.tick(now,d);cycles.set(str(runner.fish_total));
                    if not runner.needs_vision and not demo:camera.set(None);io.stamp=None;io.frame=None
                    if runner.action:description.set(f'{runner.index}/{len(runner.plan)} · {runner.action.label()}');plan_state.set(description.get());plan_view.selection_clear(0,'end');plan_view.selection_set(max(0,runner.index-1));plan_view.see(max(0,runner.index-1))
                    if not runner.active:
                        watch.io=None;activity='IDLE';status.set('Kész' if runner.phase=='DONE' else 'Szünet');plan_state.set('Prompt befejezve.' if runner.phase=='DONE' else 'Prompt megszakítva.');description.set(plan_state.get());update_start_buttons()
                if d and now-last_display>.12:
                    detect.set('SHAKE ✓' if d.kind=='SHAKE' and d.selected else ('REEL · ?' if d.reel and not d.reel.progress_valid else d.kind));confidence.set(f'{d.confidence:.0%}');prog['value']=100*d.reel.progress if d.reel and d.reel.progress_valid else 0;last_display=now
                    if activity=='FISH' and io.enabled and control is not None and control.phase!='PAUSED':description.set({'READY':'Bedobásra kész.','CAST':'Horog bedobása.','BITE':'SHAKE vagy megerősített horgászcsík keresése.','REEL':'Horgászcsík követése.','COOLDOWN':'Automatikus eredményrögzítés; következő próbálkozás előkészítése.'}.get(control.phase,control.phase))
                    if d.kind!=last_detect:log('Felismerés: '+d.kind);last_detect=d.kind
        except Exception as e:stop('Hiba: '+str(e))
        if not closing:root.after(80 if activity=='IDLE' and not gate.pending and root.state() in ('withdrawn','iconic') else 16,tick)
    def calibrate():
        if activity!='IDLE' or gate.pending:return
        enabled.set(False);keys_enabled.set(False);hide_after_start.set(False);show('dashboard');request_start('fish')
    button(data,'Kalibráció – vezérlésmentes próba',calibrate).pack(anchor='w',padx=14)
    def close():
        nonlocal closing
        link.off();update_cancel.set()
        closing=True;watch.done.set();camera.done.set();stop('Alkalmazás bezárása.');tray.close();
        if not demo:
            try:write_json(prefs,preferences())
            except OSError:pass
        if cap:cap.close()
        root.destroy()
    if not demo:
        try:
            result=json.loads((learner.path.parent/'update-result.json').read_text(encoding='utf-8'))
            if result.get('tag')==last_auto_attempt:
                update_notice.set('Frissítés telepítve: '+result['tag'] if result.get('ok') else 'Automatikus telepítés elmaradt · '+str(result.get('reason',''))[:120])
                log(update_notice.get())
        except (OSError,ValueError,TypeError):pass
        watch.start();camera.start()
        if not prefs.exists():hide_after_start.set(False);description.set('Első próba: hagyd kikapcsolva az automatikát. Nyomj START-ot, válts a Robloxra, horgássz kézzel, majd F9. A Naplóban ellenőrizd a felismerést.')

    def wrap_rows(parent):
        children=parent.winfo_children()
        if parent is not main_actions and len(children)>=3 and all(isinstance(b,tk.Button) and b.winfo_manager()=='pack' for b in children):
            for b in children:b.pack_forget()
            for i,b in enumerate(children):b.grid(row=i//2,column=i%2,padx=3,pady=3,sticky='w')
        else:
            for child in children:wrap_rows(child)
    for page in pages.values():wrap_rows(page)
    if mac:
        root.createcommand('tk::mac::Quit',close)
        if not demo:description.set('Mac · A START előtt engedélyezd a képernyőfelvételt és a bevitel figyelését. Leállítás: Fn + F9.')
    if getattr(args,'ui_test',False) or getattr(args,'tutorial_frames',None):
        assert demo and set(nav_buttons)=={'dashboard','neural','prompt','settings'}
        show('dashboard');root.update_idletasks();root.update()
        assert profile_entry.winfo_viewable() and start_button.winfo_viewable()
        rod_profile.set('Black Fairy Rod');assert profile_ready() and coach.profile=='Black Fairy Rod'
        refresh_neural();refresh_learning();update_start_buttons()
        snapshots=getattr(args,'tutorial_frames',None)
        if snapshots:
            from PIL import ImageGrab
            snapshots.mkdir(parents=True,exist_ok=True)
            root.geometry(f'{min(1080,root.winfo_screenwidth()-20)}x{min(790,root.winfo_screenheight()-40)}+8+8')
            root.attributes('-topmost',True);root.lift()
            def capture(name):
                root.update_idletasks();root.update()
                x,y=root.winfo_rootx(),root.winfo_rooty();w,h=root.winfo_width(),root.winfo_height()
                im=ImageGrab.grab(bbox=(x,y,x+w,y+h)).convert('RGB')
                # Verify the capture contains the application's actual palette, not a blank desktop.
                if len(im.getcolors(w*h) or [])<12 or sum(n for n,c in (im.getcolors(w*h) or []) if c in ((11,16,32),(17,26,43),(83,230,198)))<w*h*.15:raise RuntimeError('A bemutatóablak nem látható a képernyőképen.')
                im.save(snapshots/(name+'.png'))
            refresh_windows();animate();capture('01_start')
            enabled.set(True);request_start('fish');capture('02_countdown');stop('Bemutató: leállítva.');enabled.set(False);plan_state.set('Adj meg egy utasítást.')
        show('neural');root.update_idletasks();assert teach_button.winfo_viewable()
        if snapshots:capture('03_ai')
        ai_advanced.set(True);root.update_idletasks();assert tuning.winfo_viewable();ai_advanced.set(False)
        show('prompt');root.update_idletasks();assert prompt.winfo_viewable()
        if snapshots:capture('04_prompt')
        show('settings');root.update_idletasks();assert not sbox.winfo_viewable() and not update_install.get() and auto_check.cget('state')=='disabled'
        if snapshots:capture('05_settings')
        advanced.set(True);root.update_idletasks();assert sbox.winfo_viewable() and tools_card.winfo_viewable()
        if snapshots:
            viewport.yview_moveto(1);capture('06_advanced')
        for page in ('learning','research','data','logs'):
            show(page);root.update_idletasks();assert pages[page].winfo_viewable()
        root.destroy();return
    root.protocol('WM_DELETE_WINDOW',window_close);show('dashboard');refresh_learning();refresh_neural();refresh_history();select_source();render_report(research_service.history.reports[-1]) if research_service.history.reports else None;update_start_buttons();log(f'Fisch AI {VERSION} elindult.');log(f'{learner.repaired} korábbi, nem igazolható automatikus siker jutalma törölve; biztonsági másolat készült.') if learner.repaired else None;root.after(80,refresh_windows);root.after(50,animate);root.after(16,tick);root.mainloop()
