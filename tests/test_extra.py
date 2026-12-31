import csv, tempfile, unittest
from unittest.mock import Mock, MagicMock, patch
from pathlib import Path
from dashboard import can_edit
from neural import Coach, simulate, DONE, R
from learning import Learner, DEFAULT
from local_client import call, LocalOnly
from storage import backup, restore
from preflight import verify
from replay import replay
from vision import Detection

class Extra(unittest.TestCase):
    def test_selected(self):
        c=Coach('.',persist=False)
        l=Learner(persist=False)
        for uid,row in zip(('old','new'),simulate(2)):
            row[DONE]=1;row[R]=1;c.add(row,uid)
            l.record('rod',DEFAULT,'confirmed_success',{},event_id=uid,profile=c.profile)
            c.outcome('confirmed_success',False,False)
        for _ in range(2):l.correct('old','confirmed_loss',c)
        self.assertEqual((c.auto_catches,c.auto_losses),(1,1))
        self.assertEqual([r[R] for r in c.rows],[-1,1])
        self.assertEqual(l.state['recent'][1]['outcome'],'confirmed_success')
        self.assertTrue(c.retrain)
        l.correct('old',None,c)
        self.assertEqual((c.auto_catches,c.auto_losses),(2,0))
        self.assertEqual(l.state['counts']['confirmed_success'],2)
    def test_focus_gate(self):
        for i in range(8):self.assertEqual(can_edit(i&1,i&2,i&4),i==7)
    def test_restore(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'data.json';l=Learner(f);l.save();raw=f.read_bytes();copy=backup(f)
            with patch('os.replace',side_effect=OSError()):
                l.record('rod',DEFAULT,'uncertain',{})
            self.assertEqual(f.read_bytes(),raw)
            f.write_bytes(b'broken');restore(f,copy);self.assertEqual(f.read_bytes(),raw)
    def test_local(self):
        op=MagicMock()
        def request(data,clock=lambda:0):
            op.open.return_value.__enter__.return_value.read.return_value=data
            return call('generate',{'model':'x'},opener=op,clock=clock)
        good=b'{"done":true,"response":"ok"}'
        self.assertEqual(request(good),'ok')
        for bad in [b'?',b'{}',b'x'*128001,b'{"done":true,"response":1}',b'{"done":true,"done":false}']:
            with self.assertRaises(ValueError):request(bad)
        with self.assertRaises(TimeoutError):request(good,iter([0,1,31]).__next__)
        with self.assertRaises(ValueError):LocalOnly().redirect_request()
        op.open.side_effect=OSError()
        with self.assertRaises(OSError):request(good)
    def test_models(self):
        verify()
        with tempfile.TemporaryDirectory() as d,self.assertRaises(FileNotFoundError):verify(Path(d))
    def test_replay(self):
        model=Mock();model.detect.return_value=Detection()
        with tempfile.TemporaryDirectory() as d,patch('main.WindowsInput',side_effect=AssertionError):
            f=Path(d)/'out.csv'
            self.assertEqual(replay([(0,None),(.2,None)],model,f)['total'],0)
            with f.open(encoding='utf-8-sig') as file:self.assertEqual(next(csv.DictReader(file))['progress_valid'],'0')
            with self.assertRaises(ValueError):replay([(1,None),(1,None)],model,f)
    def test_tray_stop(self):
        from tray_bridge import TrayBridge
        tray=TrayBridge(supported=False);tray.emergency=Mock()
        tray.post('stop');tray.emergency.assert_called_once()
        self.assertIn('stop',list(tray.poll()))
    def test_after_cast(self):
        from main import Controller
        from test_controller import FakeIO
        io=FakeIO();c=Controller(io);c.reset(0);c.phase='CAST';c.since=0
        c.tick(Detection('SHAKE',shake=(100,100),confidence=.99),1)
        self.assertTrue(io.actions and set(io.actions)=={'release'})
