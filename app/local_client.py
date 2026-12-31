import json,re,time
from urllib.request import build_opener,ProxyHandler,HTTPRedirectHandler,Request
class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):raise ValueError('Átirányítás letiltva.')
def strict(raw):
    def unique(items):
        if len(dict(items))!=len(items):raise ValueError('Ismételt kulcs.')
        return dict(items)
    def bad(_):raise ValueError('Érvénytelen szám.')
    return json.loads(raw,object_pairs_hook=unique,parse_constant=bad)
def call(endpoint,payload,cancel=None,opener=None,clock=time.monotonic):
    if endpoint not in ('chat','generate') or not re.fullmatch(r'[\w.\-/:]{1,90}',payload['model']):raise ValueError('Érvénytelen modell.')
    end=clock()+30
    def check():
        if clock()>=end or (cancel and cancel.is_set()):raise TimeoutError('Megszakított vagy lejárt kérés.')
    check();req=Request('http://127.0.0.1:11434/api/'+endpoint,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with (opener or build_opener(ProxyHandler({}),LocalOnly())).open(req,timeout=30) as f:
        data=f.read(128001)
    check()
    if len(data)>128000:raise ValueError('Túl nagy válasz.')
    d=strict(data)
    if type(d)!=dict or d.get('done') is not True or 'error' in d or d.get('done_reason','stop')!='stop':raise ValueError('Hiányos AI-válasz.')
    v=d.get('response')
    if endpoint=='chat':
        msg=d.get('message')
        if type(msg)!=dict or msg.get('role')!='assistant' or msg.get('tool_calls'):raise ValueError('Hibás üzenet.')
        v=msg.get('content')
    if type(v)!=str or not v.strip():raise ValueError('Üres válasz.')
    return v.strip()
