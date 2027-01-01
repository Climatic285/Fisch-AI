"""Standard-library WSGI adapter for an invite-only PythonAnywhere pilot.

No request addresses, headers, keys or bodies are logged by this application.
The hosting provider has its own access logs; see hosting/README.md.
"""
import json
import re
import secrets
import sqlite3
import threading
import time
from collections import deque
from pathlib import Path

from community_server import Store, read_keys, strict
from rod_catalog import load, choices

MAX_PARTICIPANTS = 20
MAX_BODY = 1024
MAX_PER_MINUTE = 20
MAX_UPLOADS_PER_DAY = 500
MAX_RECENT_ROWS = 30_000
MAX_GLOBAL_PER_MINUTE = 200

class Pilot:
    def __init__(self, store, keys, clock=time.time):
        if not 1<=len(keys)<=MAX_PARTICIPANTS:
            raise ValueError('A zárt próba legfeljebb 20 külön résztvevőt támogat.')
        self.store = store
        self.keys = dict(keys)
        self.clock = clock
        self.lock = threading.Lock()
        self.requests = {slot: deque() for slot in keys}
        self.all_requests = deque()
        with self.store.lock, self.store.db as db:
            db.execute('CREATE INDEX IF NOT EXISTS catches_rod ON catches(rod)')
            db.execute('CREATE INDEX IF NOT EXISTS catches_slot_ts ON catches(slot,ts)')

    @staticmethod
    def answer(start_response, status, body, extra=()):
        raw = json.dumps(body, separators=(',', ':'), ensure_ascii=True).encode('ascii')
        start_response(status, [
            ('Content-Type', 'application/json; charset=utf-8'),
            ('Content-Length', str(len(raw))),
            ('Cache-Control', 'no-store'),
            ('X-Content-Type-Options', 'nosniff'),
            *extra,
        ])
        return [raw]

    def auth(self, header):
        if not isinstance(header, str) or not re.fullmatch(r'Bearer [a-zA-Z0-9_-]{24,128}', header):
            return None
        found = None
        for slot, token in self.keys.items():
            if secrets.compare_digest(header, 'Bearer '+token):
                found = slot
        return found

    def allowed(self, slot, now):
        for queue in (self.requests[slot], self.all_requests):
            while queue and queue[0]<=now-60:
                queue.popleft()
        if len(self.requests[slot])>=MAX_PER_MINUTE or len(self.all_requests)>=MAX_GLOBAL_PER_MINUTE:
            return False
        self.requests[slot].append(now)
        self.all_requests.append(now)
        return True

    def within_upload_limits(self, slot, payload, now):
        # The free plan has one WSGI worker. Serialize checks and processing
        # inside this process; Store additionally applies its own SQL lock.
        if set(payload)=={'rod'}:return True
        with self.store.lock:
            db=self.store.db
            if type(payload.get('id'))==str and db.execute('SELECT 1 FROM catches WHERE id=?',(payload['id'],)).fetchone():
                return True
            if db.execute('SELECT count(*) FROM catches WHERE slot=? AND ts>?',(slot,now-86400)).fetchone()[0]>=MAX_UPLOADS_PER_DAY:
                return False
            if db.execute('SELECT count(*) FROM catches WHERE ts>=?',(now-30*86400,)).fetchone()[0]>=MAX_RECENT_ROWS:
                return False
        return True

    def __call__(self, env, start_response):
        def respond(status, body, headers=()):
            return self.answer(start_response,status,body,headers)
        # Trust the WSGI server's scheme only, not client-supplied forwarding headers.
        if env.get('wsgi.url_scheme')!='https':
            return respond('403 Forbidden', {'error':'https_required'})
        if env.get('QUERY_STRING',''):
            return respond('400 Bad Request', {'error':'query_not_allowed'})
        path=env.get('PATH_INFO')
        method=env.get('REQUEST_METHOD')
        if path=='/health' and method=='GET':
            return respond('200 OK',{'service':'Fisch AI community pilot','status':'ok'})
        if path!='/v1':
            return respond('404 Not Found', {'error':'not_found'})
        if method!='POST':
            return respond('405 Method Not Allowed',{'error':'post_required'},[('Allow','POST')])
        slot=self.auth(env.get('HTTP_AUTHORIZATION',''))
        if slot is None:
            return respond('401 Unauthorized',{'error':'unauthorized'})
        # Check headers before reading and bound work per request.
        content_type=env.get('CONTENT_TYPE','').split(';',1)[0].strip().lower()
        length=env.get('CONTENT_LENGTH','')
        if content_type!='application/json' or env.get('HTTP_TRANSFER_ENCODING') or not re.fullmatch(r'[0-9]{1,4}',length):
            return respond('400 Bad Request',{'error':'invalid_request'})
        n=int(length)
        if not 0<n<=MAX_BODY:
            return respond('413 Payload Too Large',{'error':'body_size'})
        with self.lock:
            now=int(self.clock())
            if not self.allowed(slot,now):
                return respond('429 Too Many Requests',{'error':'rate_limit'},[('Retry-After','60')])
            try:
                raw=env['wsgi.input'].read(n)
                if len(raw)!=n:raise ValueError()
                payload=strict(raw)
                if type(payload)!=dict:raise ValueError()
                if not self.within_upload_limits(slot,payload,now):
                    return respond('429 Too Many Requests',{'error':'pilot_capacity'},[('Retry-After','3600')])
                result=self.store.process(slot,payload)
            except (ValueError,TypeError,KeyError,RecursionError,UnicodeError,OverflowError):
                return respond('400 Bad Request',{'error':'invalid_payload'})
            except sqlite3.Error:
                return respond('503 Service Unavailable',{'error':'database_unavailable'},[('Retry-After','10')])
        return respond('200 OK',result)

def create_app(folder=None):
    """Use a separate private data directory; never create or expose secrets on import."""
    folder=Path(folder or Path.home()/'.fisch-community-host').expanduser()
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('Előbb hozd létre a privát szerveradatkönyvtárat és kulcsfájlt.')
    folder=folder.resolve()
    repo=Path(__file__).resolve().parents[1]
    if folder==repo or repo in folder.parents:
        raise ValueError('Az adatkönyvtár nem lehet a GitHub klónon belül.')
    keys_path=folder/'keys.json'
    database=folder/'data.sqlite3'
    if keys_path.is_symlink() or database.is_symlink() or not keys_path.is_file() or keys_path.stat().st_size>16384:
        raise ValueError('Hiányzó vagy érvénytelen privát kulcsfájl.')
    keys=read_keys(keys_path)
    if not 1<=len(keys)<=MAX_PARTICIPANTS:
        raise ValueError('A zárt próba legfeljebb 20 külön résztvevőt támogat.')
    folder.chmod(0o700)
    keys_path.chmod(0o600)
    store=Store(database,choices(load(folder/'rod_catalog.json')))
    try:
        # Keep SQLite contention below the desktop client's five-second timeout.
        store.db.execute('PRAGMA busy_timeout=2000')
        database.chmod(0o600)
        return Pilot(store,keys)
    except Exception:
        store.db.close()
        raise
