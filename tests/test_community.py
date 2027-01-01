import sys,unittest,time,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from community_server import Store
from community import Link,summary,validate,RODS,SIZE
from neural import Coach,sample
import numpy as np
from unittest.mock import Mock
class Community(unittest.TestCase):
    def setUp(self):
        self.db=Store(':memory:')
        self.addCleanup(self.db.db.close)
        self.rod=RODS[0]
        self.c=Coach('.',persist=False)
        self.x=np.zeros(11);self.x[7]=1
        for i in range(18):self.c.add(sample(self.x,True,self.x,0,human=True),'one')
        self.p=summary(self.c,'one','confirmed_success',True,self.rod)
    def test_no_upload(self):
        m=Mock();l=Link(m)
        l.submit(self.c,'one','confirmed_success',True);l.poll(self.c.profile)
        m.assert_not_called()
        for result in ('uncertain','interrupted','estimated_loss'):
            self.assertIsNone(summary(self.c,'one',result,True,self.rod))
        self.assertIsNone(summary(self.c,'other','confirmed_success',True,self.rod))
    def test_privacy(self):
        self.assertEqual(set(self.p),{'win','rod','human','id','votes'})
        self.assertNotIn(self.c.profile,str(self.p))
        self.assertNotIn('one',str(self.p))
        self.assertFalse(any(summary(self.c,'one','confirmed_loss',True,self.rod)['votes']))
    def test_duplicates(self):
        for i in range(2):self.assertEqual(self.db.process('a',self.p)['total'],1)
        self.assertEqual(self.db.process('a',dict(rod=RODS[1]))['total'],0)
    def test_bad(self):
        for change in [dict(user='x'),dict(votes=[3]*SIZE),dict(human=False),dict(win=1),dict(rod='bad')]:
            with self.assertRaises(ValueError):self.db.process('a',dict(self.p,**change))
        with self.assertRaises(ValueError):validate(dict(self.db.process('a',self.p),model=[True]*SIZE))
    def test_quorum(self):
        for k in ('a','b','c'):
            for i in range(3):d=self.db.process(k,dict(self.p,id=uuid.uuid4().hex))
            self.assertEqual(any(d['model']),k=='c')
        l=Link();l.current=d['model']
        self.assertTrue(l.filter(self.x,False,True))
        l.rollback();self.assertFalse(l.filter(self.x,False,True))
    def test_only_read(self):
        m=Mock(side_effect=OSError());l=Link(m)
        l.configure('https://example.org','a'*30,self.rod,self.c.profile,False,True)
        for i in range(100):
            l.poll(self.c.profile)
            if not l.busy:break
            time.sleep(.005)
        l.submit(self.c,'one','confirmed_success',True)
        self.assertEqual(m.call_count,1);self.assertIsNone(m.call_args.args[-1])
        self.assertIsNone(l.current)
        l.poll('new');self.assertFalse(l.config)
    def test_invalid_url(self):
        for url in ['http://example.org','https://user@example.org','https://example.org/?x']:
            with self.assertRaises(ValueError):Link().configure(url,'a'*24,self.rod,'p',True,False)
    def test_loopback(self):
        import threading
        from community_server import Handler,ThreadingHTTPServer
        from community import exchange
        from urllib.error import HTTPError
        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            server.keys={'one':'a'*25};server.store=self.db
            threading.Thread(target=server.serve_forever,daemon=True).start()
            url='http://127.0.0.1:'+str(server.server_port)
            try:
                with self.assertRaises(HTTPError):exchange(url,'b'*25,self.rod,self.p)
                self.assertEqual(exchange(url,'a'*25,self.rod,self.p)['total'],1)
                self.assertEqual(exchange(url,'a'*25,self.rod,None)['wins'],1)
            finally:server.shutdown()
