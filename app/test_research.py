import unittest,tempfile,time,threading,json
from pathlib import Path
from unittest.mock import patch
from research import *
from tray_bridge import TrayBridge

SEARCH_HTML='''
<div class="result"><a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Ffisch.wiki%2Fwiki%2Ffishing%2F">Roblox <b>Fisch</b> fishing guide</a>
<a class="result__snippet">Control and <b>resilience</b> help with the reeling minigame.</a></div>
<div class="result"><a class="result__a" href="https://guide.example.com/fisch">Fisch perfect catch</a>
<div class="result__snippet">Review progress and perfect catch bonuses.</div></div>
<div class="result"><a class="result__a" href="https://bad.example.com/download">Fisch exploit script download</a></div>
<div class="result"><a class="result__a" href="javascript:alert(1)">Fisch fake</a></div>
<div class="result"><a class="result__a" href="https://unrelated.example.com">Unrelated weather</a></div>
'''
WIKI_HTML='''<html><nav><p>control spam</p></nav><script>REEL control fake</script><article><h2>Fishing mechanics</h2><p>Control and resilience help players during the reel minigame. The bar is affected by rod attributes.</p></article></html>'''

class TestResearch(unittest.TestCase):
    def test_scoped_query_and_browser_url(self):
        query=query_for(DEFAULT_TOPIC,'Rod example')
        self.assertIn('Roblox Fisch',query);self.assertIn('Rod example',query);self.assertIn('-script',query)
        self.assertIn('duckduckgo.com/?q=',browser_query(DEFAULT_TOPIC))
        with self.assertRaises(ValueError):query_for('other')
    def test_search_parser_filters_and_unwraps(self):
        hits=parse_search(SEARCH_HTML)
        self.assertEqual(len(hits),2)
        self.assertEqual(hits[0].url,'https://fisch.wiki/wiki/fishing/')
        self.assertIn('resilience',hits[0].snippet)
        self.assertNotIn('<b>',hits[0].title)
    def test_no_local_or_unsafe_web_links(self):
        for url in ('file:///c:/windows','javascript:alert(1)','http://127.0.0.1:11434','https://user:pass@evil.com','https://192.168.1.1','https://localhost','https://10.0.0.1','https://x.local','https://evil.com:9000'):
            self.assertIsNone(public_url(url),url)
        self.assertIsNone(result_url(''))
        self.assertEqual(public_url('https://fisch.wiki/wiki/fishing/#a'),'https://fisch.wiki/wiki/fishing/')
    def test_wiki_extract_ignores_script_and_nav(self):
        out=wiki_excerpt(WIKI_HTML,DEFAULT_TOPIC)
        self.assertIn('Control and resilience',out)
        self.assertNotIn('spam',out)
        self.assertNotIn('fake',out)
    def test_fetch_only_fixed_hosts_and_fallback(self):
        calls=[]
        def fake(url):
            calls.append(url)
            if 'duckduckgo' in url:raise TimeoutError()
            return WIKI_HTML
        ss,notes=collect_sources(DEFAULT_TOPIC,'test',fetch=fake)
        self.assertEqual(len(ss),2);self.assertTrue(notes)
        self.assertTrue(all(urlparse(x).hostname in HOSTS for x in calls))
        self.assertTrue(all(s.kind=='Közvetlen wiki-forrás' for s in ss))
    def test_search_result_is_not_fetched(self):
        calls=[]
        def fake(url):
            calls.append(url);return SEARCH_HTML if 'duckduckgo' in url else WIKI_HTML
        ss,notes=collect_sources(DEFAULT_TOPIC,fetch=fake)
        self.assertTrue(any('guide.example.com' in s.url for s in ss))
        self.assertFalse(any('guide.example.com' in url for url in calls))
    def test_local_summary_only_matches_actual_terms(self):
        ss=parse_search(SEARCH_HTML);s=local_summary(ss)
        self.assertIn('Control és Resilience',s);self.assertIn('[1]',s)
        self.assertNotIn('csali és',s)
        self.assertIn('Nem érkezett',local_summary([]))
    def test_offline_error_not_fabricated(self):
        def offline(url):raise OSError()
        r=research(DEFAULT_TOPIC,fetch=offline)
        self.assertEqual(r.sources,[]);self.assertTrue(r.notes);self.assertIn('Nem érkezett',r.summary)
    def test_ollama_failure_fallback(self):
        with patch('research.ollama_summary',side_effect=RuntimeError()):
            r=research(DEFAULT_TOPIC,model='qwen2.5:3b',fetch=lambda url:SEARCH_HTML if 'duckduckgo' in url else WIKI_HTML)
        self.assertFalse(r.ai);self.assertTrue(r.sources);self.assertIn('Ollama',r.notes[-1])
    def test_page_fetch_rejects_nonapproved_url_without_network(self):
        with self.assertRaises(ValueError):get_html('https://evil.example.com/')
    def test_history_roundtrip_and_no_fake_empty_record(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'history.json';h=History(p)
            r=research(DEFAULT_TOPIC,fetch=lambda url:SEARCH_HTML if 'duckduckgo' in url else WIKI_HTML)
            h.add(r);h.add(Report(DEFAULT_TOPIC,'q','now',[],'none',[]))
            self.assertEqual(len(h.reports),1)
            saved=History(p);self.assertEqual(saved.reports[0].sources,r.sources)
    def test_corrupt_history_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'h.json';p.write_text('broken')
            h=History(p);self.assertTrue(h.blocked)
            r=research(DEFAULT_TOPIC,fetch=lambda url:WIKI_HTML)
            h.add(r);self.assertEqual(p.read_text(),'broken')
    def test_async_service_single_job_rate_and_auto_interval(self):
        done=threading.Event()
        def worker(topic,detail,model):
            done.wait(2)
            return research(topic,detail,fetch=lambda url:WIKI_HTML)
        h=History('unused',persist=False);s=ResearchService(h,worker)
        self.assertTrue(s.due(0));self.assertTrue(s.start(DEFAULT_TOPIC,now=0))
        self.assertFalse(s.start(DEFAULT_TOPIC,now=20));self.assertIsNone(s.poll())
        done.set();deadline=time.monotonic()+3;r=None
        while r is None and time.monotonic()<deadline:r=s.poll();time.sleep(.005)
        self.assertIsNotNone(r);self.assertFalse(s.busy);self.assertFalse(s.start(DEFAULT_TOPIC,now=5))
        self.assertFalse(s.due(1799));self.assertTrue(s.due(1800))

class FakeTray:
    def __init__(self):self.visible=False;self.done=threading.Event();self.started=threading.Event()
    def run(self,setup):setup(self);self.started.set();self.done.wait(2)
    def stop(self):self.done.set()

class TestTray(unittest.TestCase):
    def test_hidden_not_ready_until_icon_setup_and_events(self):
        icon=FakeTray();b=TrayBridge(factory=lambda _:icon,supported=True)
        self.assertTrue(b.start());self.assertTrue(icon.started.wait(1))
        self.assertIn('ready',b.poll());self.assertTrue(b.ready);self.assertTrue(icon.visible)
        b.post('stop');b.post('restore');self.assertEqual(b.poll(),['stop','restore'])
        b.close();self.assertTrue(icon.done.is_set());self.assertFalse(b.ready)
    def test_factory_failure_never_ready(self):
        def fail(_):raise RuntimeError('no tray')
        b=TrayBridge(factory=fail,supported=True);self.assertTrue(b.start());b.thread.join(1)
        self.assertIn('failed',b.poll());self.assertFalse(b.ready)
    def test_unsupported_uses_taskbar(self):
        b=TrayBridge(supported=False);self.assertFalse(b.start());self.assertFalse(b.ready)
    def test_close_pending_does_not_leave_icon_running(self):
        released=threading.Event()
        icon=FakeTray()
        def wait(_):released.wait(1);return icon
        b=TrayBridge(factory=wait,supported=True);b.start();b.close();released.set();b.thread.join(1)
        self.assertFalse(icon.started.is_set());self.assertFalse(b.ready)

if __name__=='__main__':unittest.main()
