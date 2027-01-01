"""Public factual rod metadata. Untrusted wiki text is never a plan or input action."""
import re, json, math, datetime
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import build_opener, Request, ProxyHandler
from local_client import LocalOnly,strict
from storage import write_json

BASE=Path(__file__).resolve().parent
LIST='https://fisch.wiki/wiki/fishing-rods/'
BLACK='https://fisch.wiki/wiki/black-fairy-rod/'
LEGACY=('Steady Rod','Carbon Rod','Rapid Rod','Mythical Rod','Rod of the Depths','Trident Rod','No-Life Rod','Heaven’s Rod')
FIELDS={'lure speed':'lure','luck':'luck','control':'control','resilience':'resilience'}
MAX_HTML=2_000_000

def key(s):return ' '.join(s.replace('’',"'").split()).casefold()
def name_ok(s):
    return isinstance(s,str) and 1<=len(s)<=70 and s==s.strip() and all(c.isalnum() or c in " -'’().!&+_/" for c in s)
def canonical(s):
    return next((v for v in LEGACY if key(v)==key(s)),s)
def valid_path(s):return isinstance(s,str) and bool(re.fullmatch(r'/wiki/[a-z0-9][a-z0-9-]{0,100}/',s))
def number(s):
    s=s.strip().replace('−','-').replace(',','').rstrip('%').strip()
    if not re.fullmatch(r'[+-]?(?:\d+(?:\.\d+)?|\.\d+)',s):return None
    n=float(s)
    return n if math.isfinite(n) and abs(n)<=100000 else None

class Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.tables=[];self.depth=0;self.table=None;self.row=None;self.cell=None;self.link=None
    def handle_starttag(self,tag,attrs):
        if tag=='table':
            self.depth+=1
            if self.depth==1:self.table=[]
        if self.depth!=1:return
        if tag=='tr':self.row=[]
        if tag in ('td','th') and self.row is not None:self.cell={'text':[],'links':[]}
        if tag=='a' and self.cell is not None:self.link=[dict(attrs).get('href',''),[]]
    def handle_data(self,data):
        if self.depth==1 and self.cell is not None:
            self.cell['text'].append(data)
            if self.link is not None:self.link[1].append(data)
    def handle_endtag(self,tag):
        if self.depth==1:
            if tag=='a' and self.link is not None:
                if self.cell is not None:self.cell['links'].append((self.link[0],' '.join(''.join(self.link[1]).split())))
                self.link=None
            if tag in ('td','th') and self.cell is not None:
                if self.row is not None:self.row.append((' '.join(''.join(self.cell['text']).split()),self.cell['links']))
                self.cell=None;self.link=None
            if tag=='tr' and self.row is not None:
                if self.row:self.table.append(self.row)
                self.row=None
            if tag=='table':
                if self.table:self.tables.append(self.table)
                self.table=self.row=self.cell=self.link=None
        if tag=='table' and self.depth:self.depth-=1

def parse_list(html):
    p=Tables();p.feed(html);entries={}
    for table in p.tables:
        if not table or key(table[0][0][0])!='name':continue
        for col,(text,links) in enumerate(table[0][1:],1):
            # Linked names only. This avoids placeholders, headings and aliases appended to cells.
            link=next(((path,n) for path,n in links if valid_path(path) and name_ok(n)),None)
            if link is None:continue
            path,name=link;name=canonical(name)
            item=entries.setdefault(key(name),{'name':name,'path':path,'stats':{},'ability':False})
            for row in table[1:]:
                if col>=len(row):continue
                kind=key(row[0][0]).replace(' (%)','')
                if kind in FIELDS:
                    n=number(row[col][0])
                    if n is not None:item['stats'][FIELDS[kind]]=n
                elif kind=='ability':
                    v=key(row[col][0])
                    if v and v not in ('none','n/a','-','—','?'):item['ability']=True
    return entries

def parse_black(html):
    p=Tables();p.feed(html);stats={}
    for t in p.tables:
        for row in t:
            if len(row)!=2:continue
            field=FIELDS.get(key(row[0][0]))
            n=number(row[1][0])
            if field and n is not None:stats[field]=n
    if len(stats)<4:raise ValueError('A Black Fairy adatlap szerkezete megváltozott.')
    return {'name':'Black Fairy Rod','path':'/wiki/black-fairy-rod/','stats':stats,'ability':True}

def build(list_html,black_html=None,previous=None,today=None,min_entries=30):
    incoming=parse_list(list_html)
    if len(incoming)<min_entries:raise ValueError('Hiányos wiki-lista; a régi adatbázis megmarad.')
    if black_html:
        black=parse_black(black_html);incoming[key(black['name'])]=black
    merged={key(r['name']):r for r in (previous or {}).get('rods',[])}
    for k,item in incoming.items():
        prev=merged.get(k,{})
        merged[k]=dict(item,stats={**prev.get('stats',{}),**item['stats']})
    for name in LEGACY:
        merged.setdefault(key(name),{'name':name,'path':'/wiki/fishing-rods/','stats':{},'ability':False})
    records=sorted(merged.values(),key=lambda i:key(i['name']))
    return validate({'version':1,'updated':today or datetime.date.today().isoformat(),'rods':records})

def validate(d):
    if type(d)!=dict or set(d)!={'version','updated','rods'} or d['version']!=1 or not isinstance(d['updated'],str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',d['updated']):raise ValueError('Hibás katalógus.')
    if type(d['rods'])!=list or not 1<=len(d['rods'])<=2000:raise ValueError('Hibás botlista.')
    seen=set()
    for r in d['rods']:
        if type(r)!=dict or set(r)!={'name','path','stats','ability'} or not name_ok(r['name']) or key(r['name']) in seen or not valid_path(r['path']) or type(r['ability'])!=bool:raise ValueError('Hibás botadat.')
        seen.add(key(r['name']))
        if type(r['stats'])!=dict or not set(r['stats'])<=set(FIELDS.values()) or any(type(n) not in (int,float) or not math.isfinite(n) or abs(n)>100000 for n in r['stats'].values()):raise ValueError('Hibás statisztika.')
    return d

def load(cache=None):
    bundled=validate(strict((BASE/'rod_catalog.json').read_bytes()))
    if cache:
        try:
            if cache.stat().st_size>MAX_HTML:raise ValueError()
            d=validate(strict(cache.read_bytes()))
            # Old cache cannot hide a new release's packaged rods.
            merged={key(r['name']):r for r in bundled['rods']}
            for r in d['rods']:
                k=key(r['name'])
                if k not in merged or d['updated']>=bundled['updated']:merged[k]=r
            return {'version':1,'updated':max(d['updated'],bundled['updated']),'rods':sorted(merged.values(),key=lambda i:key(i['name']))}
        except (OSError,ValueError,TypeError,KeyError,RecursionError):pass
    return bundled

def choices(d):
    return LEGACY+tuple(r['name'] for r in d['rods'] if key(r['name']) not in {key(n) for n in LEGACY})

def get_html(url):
    if url not in (LIST,BLACK):raise ValueError('Ismeretlen wiki-cím.')
    opener=build_opener(ProxyHandler(),LocalOnly())
    req=Request(url,headers={'User-Agent':'Fisch-AI/1.4 rod-catalog (+https://github.com/Climatic285/Fisch-AI)','Accept':'text/html'})
    with opener.open(req,timeout=12) as res:raw=res.read(MAX_HTML+1)
    if len(raw)>MAX_HTML:raise ValueError('Túl nagy wiki-válasz.')
    return raw.decode('utf-8')

def refresh(cache,fetch=get_html):
    d=load(cache)
    html=fetch(LIST)
    try:black=fetch(BLACK);parse_black(black)
    except Exception:black=None  # preserve previous detail even if supplemental page unavailable
    new=build(html,black,d)
    write_json(cache,new)
    return new

def describe(d,name):
    item=next((r for r in d['rods'] if key(r['name'])==key(name)),None)
    if not item:return 'Egyedi botprofil · általános felismerés; nincs igazolt wiki-statisztika.'
    stats=item['stats']
    parts=[f'{label}: {stats[field]:g}{unit}' for field,label,unit in [('lure','Lure','%'),('luck','Luck','%'),('control','Control',''),('resilience','Resilience','%')] if field in stats]
    details=' · '.join(parts) or 'A wiki-listában csak a név található.'
    if key(name)==key('Black Fairy Rod'):details+=' · Soul Judgement: kézi Special Action; a REEL követése nem aktiválja automatikusan a képességet.'
    elif item['ability']:details+=' · Wiki szerint külön képesség; automatikus aktiválás nincs igazolva.'
    return details+' · forrás: Fisch Wiki (az aktuális játék eltérhet).'
